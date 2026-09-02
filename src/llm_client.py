"""
LLM Client
============
Single entry point (`call_llm`) for every model call in the pipeline,
routing to either Google Gemini or DeepSeek depending on `config.LLM_PROVIDER`.
analyze.py and compare.py should import from here rather than talking to
either SDK directly, so retry/error-handling logic lives in exactly one place.

Both providers get the same treatment:
  - Automatic retry with backoff on transient errors (429/500/503/504)
  - A same-request fallback on a 400 that might be caused by an optional
    parameter (e.g. Gemini's thinking_config) rather than the content itself
  - A consistent `RuntimeError` if the API key for the active provider isn't set
"""
import time

from config import (
    LLM_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL, DEEPSEEK_API_KEY,
    DEEPSEEK_MODEL, DEEPSEEK_BASE_URL, ACTIVE_API_KEY,
)

RETRYABLE_STATUS_CODES = {429, 500, 503, 504}
MAX_RETRIES = 4
RETRY_BASE_DELAY_SECONDS = 3

# --- Lazy client construction: only import/build the SDK actually in use ---
_gemini_client = None
_deepseek_client = None


def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        from google import genai
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    return _gemini_client


def _get_deepseek_client():
    global _deepseek_client
    if _deepseek_client is None:
        from openai import OpenAI
        _deepseek_client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _deepseek_client


def is_configured() -> bool:
    return bool(ACTIVE_API_KEY)


# --- Gemini call path ---------------------------------------------------
def _call_gemini(user_content: str, max_tokens: int, json_mode: bool, system_prompt: str) -> str:
    from google.genai import types as genai_types
    from google.genai import errors as genai_errors

    client = _get_gemini_client()

    def build_config(with_thinking_disabled: bool):
        kwargs = dict(system_instruction=system_prompt, max_output_tokens=max_tokens, temperature=0.2)
        if json_mode:
            kwargs["response_mime_type"] = "application/json"
        if with_thinking_disabled:
            # Structured extraction doesn't need extended reasoning, and on
            # "thinking" models that budget is drawn from max_output_tokens —
            # leaving it on can silently eat most of the budget and truncate
            # the actual answer partway through.
            kwargs["thinking_config"] = genai_types.ThinkingConfig(thinking_budget=0)
        return genai_types.GenerateContentConfig(**kwargs)

    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            config = build_config(with_thinking_disabled=True)
            resp = client.models.generate_content(model=GEMINI_MODEL, contents=user_content, config=config)
            return resp.text or ""
        except genai_errors.APIError as e:
            code = getattr(e, "code", None)
            last_error = e

            if code == 400:
                # thinking_budget=0 is occasionally rejected as invalid for a
                # given model/input combination even though the SDK accepts
                # it client-side. Retry once immediately without it.
                try:
                    config = build_config(with_thinking_disabled=False)
                    resp = client.models.generate_content(model=GEMINI_MODEL, contents=user_content, config=config)
                    return resp.text or ""
                except genai_errors.APIError as e2:
                    raise e2

            if code in RETRYABLE_STATUS_CODES and attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_BASE_DELAY_SECONDS * (2 ** attempt))
                continue
            raise
    raise last_error


# --- DeepSeek call path ---------------------------------------------------
def _call_deepseek(user_content: str, max_tokens: int, json_mode: bool, system_prompt: str) -> str:
    from openai import APIStatusError

    client = _get_deepseek_client()

    kwargs = dict(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        max_tokens=max_tokens,
        temperature=0.2,
    )
    if json_mode:
        # DeepSeek's JSON mode (OpenAI-compatible) requires the word "json"
        # to appear somewhere in the prompt — our SCHEMA_INSTRUCTIONS already
        # says "Return a JSON object", so this is satisfied by construction.
        kwargs["response_format"] = {"type": "json_object"}

    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content or ""
        except APIStatusError as e:
            last_error = e
            if e.status_code in RETRYABLE_STATUS_CODES and attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_BASE_DELAY_SECONDS * (2 ** attempt))
                continue
            raise
    raise last_error


# --- Public entry point ---------------------------------------------------
def call_llm(user_content: str, max_tokens: int = 6000, json_mode: bool = False,
             system_prompt: str = "") -> str:
    if not is_configured():
        raise RuntimeError(
            f"{'GEMINI_API_KEY' if LLM_PROVIDER == 'gemini' else 'DEEPSEEK_API_KEY'} is not set "
            f"(LLM_PROVIDER={LLM_PROVIDER})."
        )
    if LLM_PROVIDER == "deepseek":
        return _call_deepseek(user_content, max_tokens, json_mode, system_prompt)
    return _call_gemini(user_content, max_tokens, json_mode, system_prompt)
