"""
Comparison Across Papers
==========================
Takes the structured PaperAnalysis objects (already grounded in real text)
and asks Gemini to synthesize a cross-paper comparison and gap analysis.
This step deliberately works from the structured extractions, not raw PDF
text, so it can only compare claims that were already tied to a source in
step 1 — it cannot introduce new facts about any individual paper.
"""
from review_types import get_guidance
from llm_client import call_llm, is_configured

SYSTEM_PROMPT = """You are synthesizing a literature review comparison across multiple already-summarized
papers. Use ONLY the structured summaries provided — do not add outside knowledge about the papers,
authors, or field. Every claim you make must be traceable to one of the provided summaries; reference
papers by the citation label given. If you note a trend or gap, name which papers support it."""


def synthesize_comparison(analyses: list[dict], review_type: str = "") -> str:
    """analyses: list of dicts each like {"citation": ..., "data": {...PaperAnalysis fields...}}"""
    if not is_configured():
        from config import LLM_PROVIDER
        key_name = "GEMINI_API_KEY" if LLM_PROVIDER == "gemini" else "DEEPSEEK_API_KEY"
        return f"{key_name} not set — comparison skipped."

    bundle_lines = []
    for a in analyses:
        d = a["data"]
        bundle_lines.append(
            f"[{a['citation']}] {d.get('title','?')} ({d.get('year','?')})\n"
            f"  Problem: {d.get('research_problem','')}\n"
            f"  Method: {d.get('methodology','')}\n"
            f"  Dataset: {d.get('dataset','')}\n"
            f"  Models: {d.get('models_or_algorithms','')}\n"
            f"  Key result: {d.get('key_result','')}\n"
            f"  Limitations: {d.get('limitations_or_gaps','')}\n"
        )
    bundle = "\n".join(bundle_lines)

    prompt = f"""Here are structured summaries of {len(analyses)} papers:

{bundle}

Write a literature review synthesis with these sections (plain text, use clear headers, no markdown
bold/asterisks):

1. Overview of the research landscape covered by these papers (3-5 sentences)
2. Common methodologies and models used across papers, noting which papers use which [cite by label]
3. Comparison of reported results where comparable (be explicit that metrics/datasets differ and
   direct comparison may not be valid where that's the case)
4. Identified research gaps — synthesized ONLY from the limitations/gaps stated across papers, not
   invented gaps
5. Suggested future research directions, grounded in what the papers themselves proposed or in gaps
   you identified in step 4

Keep it analytical, not a re-listing of each paper one by one."""

    guidance = get_guidance(review_type, "compare_guidance")
    system_prompt = SYSTEM_PROMPT + (f"\n\nREVIEW-TYPE CONTEXT:\n{guidance}" if guidance else "")

    return call_llm(prompt, max_tokens=4000, json_mode=False, system_prompt=system_prompt)
