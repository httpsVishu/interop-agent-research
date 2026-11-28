"""OpenAI-compatible client with two kinds of pacing.
A minimum gap between calls, and a tokens-per-minute budget so Groq's free
tier limit is never exceeded. Retries on temporary errors."""
import os
import time

from openai import OpenAI

from . import config

_client = None
_last_call = 0.0
_window = []          # (time, tokens) for calls in the last 60 seconds
_last_prompt = 1500   # size estimate for the next request


def client():
    global _client
    if _client is None:
        key = os.getenv("LLM_API_KEY")
        if not key:
            raise SystemExit("LLM_API_KEY is missing. Put it in .env")
        _client = OpenAI(api_key=key, base_url=config.LLM_BASE_URL, timeout=120)
    return _client


def _wait_for_budget():
    """Sleep until the last 60 seconds of usage leave room for the next call."""
    while True:
        now = time.time()
        _window[:] = [(t, n) for t, n in _window if now - t < 60]
        used = sum(n for _, n in _window)
        if not _window or used + _last_prompt + 600 <= config.TPM_BUDGET:
            return
        time.sleep(max(1.0, 61 - (now - _window[0][0])))


def chat(model, messages, tools=None, retries=6):
    global _last_call, _last_prompt
    kwargs = {"model": model, "messages": messages, "temperature": config.TEMPERATURE}
    if tools:
        kwargs["tools"] = tools
    last = ""
    for attempt in range(retries):
        _wait_for_budget()
        wait = config.SECONDS_BETWEEN_CALLS - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        try:
            resp = client().chat.completions.create(**kwargs)
            if resp.usage:
                _window.append((time.time(), resp.usage.total_tokens or 0))
                _last_prompt = resp.usage.prompt_tokens or _last_prompt
            return resp
        except Exception as e:
            last = str(e)
            print("API error, retrying", last[:250].replace("\n", " "))
            if any(c in str(e) for c in ("413", "429", "500", "502", "503", "504", "timed out", "Timeout", "Connection error")):
                time.sleep(30 * (attempt + 1))
                continue
            raise
    raise RuntimeError("API kept failing. Last error " + last[:400])
