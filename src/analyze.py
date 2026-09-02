"""
LLM Review Agent
==================
Sends the EXTRACTED TEXT of a paper (never the title alone, never a guess)
to the configured LLM (Gemini or DeepSeek, see config.LLM_PROVIDER) and asks
for a structured, grounded analysis. The prompt is the main anti-fabrication
control: it explicitly tells the model to write "Not reported in the paper"
for anything absent, forbids inventing numbers, and requires it to work only
from the provided text.

For long papers (> MAX_CHARS_PER_LLM_CALL) we do a simple map-reduce:
summarize chunks first, then synthesize the structured extraction from
the chunk summaries.
"""
import json
import hashlib
import os
from dataclasses import dataclass, asdict, field
from typing import Optional

from config import MODEL, CACHE_DIR, MAX_CHARS_PER_LLM_CALL
from review_types import get_guidance
from llm_client import call_llm, is_configured

SYSTEM_PROMPT = """You are a meticulous research assistant performing literature review extraction.

STRICT RULES:
1. Base every statement ONLY on the paper text provided below. Never use outside knowledge about
   the topic, the authors, or "typical" results in this field to fill gaps.
2. If a field (e.g. dataset, accuracy, sample size) is not stated in the text, output exactly
   "Not reported in the paper" for that field. Do not estimate or infer a plausible-sounding value.
3. Numbers (accuracy, F1, sample sizes, dates) must be copied/derived directly from the text.
   If multiple values appear (e.g. accuracy per model), report the best-performing one AND note
   that others exist.
4. Quote sparingly (a phrase at most) — mostly paraphrase in your own words.
5. Output valid JSON only, matching the schema given. No markdown fences, no commentary.
"""

SCHEMA_INSTRUCTIONS = """Return a JSON object with exactly these keys:
{
  "title": "...",
  "authors": "...",
  "year": "...",
  "venue": "...",
  "research_problem": "1-3 sentences",
  "methodology": "2-4 sentences describing approach/design",
  "dataset": "name(s) and size if stated, else 'Not reported in the paper'",
  "models_or_algorithms": "key models/algorithms used",
  "evaluation_metrics": "metrics used, e.g. accuracy, F1, RMSE",
  "key_result": "the headline quantitative result, e.g. 'Accuracy: 94.2%', else 'Not reported in the paper'",
  "strengths": ["short bullet", "short bullet"],
  "weaknesses": ["short bullet", "short bullet"],
  "limitations_or_gaps": "author-stated limitations or a gap you can factually observe from the text",
  "future_work": "author-stated future directions, else 'Not reported in the paper'",
  "summary": "4-6 sentence plain-language summary of the whole paper"
}
"""


@dataclass
class PaperAnalysis:
    source_citation: str
    extraction_method: str
    word_count: int
    data: dict = field(default_factory=dict)
    error: Optional[str] = None


def _cache_key(text: str, review_type: str = "") -> str:
    # MODEL (which encodes the active provider too) is part of the key so
    # switching models/providers can't return another combo's stale result.
    h = hashlib.sha1((MODEL + "::" + review_type + "::" + text).encode()).hexdigest()[:16]
    return os.path.join(CACHE_DIR, f"analysis_{h}.json")


def _chunk_text(text: str, size: int) -> list[str]:
    return [text[i:i + size] for i in range(0, len(text), size)]


def _map_reduce_summarize(text: str) -> str:
    """For very long papers: summarize chunks, then hand the concatenated
    chunk summaries to the final extraction step instead of raw text."""
    chunks = _chunk_text(text, MAX_CHARS_PER_LLM_CALL)
    chunk_summaries = []
    for i, chunk in enumerate(chunks):
        prompt = (f"This is part {i+1} of {len(chunks)} of a research paper's full text. "
                  f"Extract only factual content: any stated problem, method, dataset, results, "
                  f"numbers, limitations. Do not summarize style or filler. Plain text, no JSON.\n\n"
                  f"--- TEXT ---\n{chunk}")
        chunk_summaries.append(call_llm(prompt, max_tokens=3000, system_prompt=SYSTEM_PROMPT))
    return "\n\n".join(chunk_summaries)


def analyze_paper(extracted_text: str, source_citation: str, extraction_method: str,
                   word_count: int, review_type: str = "", use_cache: bool = True) -> PaperAnalysis:
    if not is_configured():
        from config import LLM_PROVIDER
        key_name = "GEMINI_API_KEY" if LLM_PROVIDER == "gemini" else "DEEPSEEK_API_KEY"
        return PaperAnalysis(source_citation, extraction_method, word_count,
                              error=f"{key_name} is not set (LLM_PROVIDER={LLM_PROVIDER}).")

    cache_file = _cache_key(extracted_text, review_type)
    if use_cache and os.path.exists(cache_file):
        with open(cache_file) as f:
            d = json.load(f)
        if not d.get("error"):
            return PaperAnalysis(**d)
        # A cached error (e.g. from an older run with a bad model name) is never
        # trusted — fall through and actually retry the API call instead.

    result = PaperAnalysis(source_citation, extraction_method, word_count)
    prompt = None
    used_map_reduce = False

    try:
        working_text = extracted_text
        used_map_reduce = len(working_text) > MAX_CHARS_PER_LLM_CALL
        if used_map_reduce:
            working_text = _map_reduce_summarize(working_text)

        guidance = get_guidance(review_type, "analyze_guidance")
        system_prompt = SYSTEM_PROMPT + (f"\n\nREVIEW-TYPE CONTEXT:\n{guidance}" if guidance else "")

        prompt = (f"{SCHEMA_INSTRUCTIONS}\n\n--- PAPER TEXT (source: {source_citation}) ---\n"
                  f"{working_text}")
        raw = call_llm(prompt, max_tokens=6000, json_mode=True, system_prompt=system_prompt)
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            raw = raw[4:] if raw.lower().startswith("json") else raw
        result.data = json.loads(raw)
    except json.JSONDecodeError as e:
        prompt_len = len(prompt) if prompt is not None else "n/a"
        result.error = (f"Model did not return valid JSON: {e} "
                         f"[diagnostic: prompt was {prompt_len} chars, "
                         f"map-reduce used: {used_map_reduce}, original text {word_count} words]")
    except Exception as e:
        prompt_len = len(prompt) if prompt is not None else "n/a"
        result.error = (f"LLM API error: {e} "
                         f"[diagnostic: prompt was {prompt_len} chars, "
                         f"map-reduce used: {used_map_reduce}, original text {word_count} words]")

    if result.error:
        # Never cache a failure — a transient API error, a bad model name, a
        # rate limit, etc. should always be retried on the next run rather
        # than permanently "poisoning" this paper's result.
        return result

    with open(cache_file, "w") as f:
        json.dump(asdict(result), f)

    return result
