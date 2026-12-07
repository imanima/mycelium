"""The model adapter: the one place that talks to Claude. Every agent calls `ask`.

An agent passes a system prompt, one user message and the JSON shape it must fill. It gets back the
filled shape and what the call cost. Tests pass a stand-in with the same signature, so no test needs a key.
"""
from __future__ import annotations

import json
import os
import pathlib

SMALL, MEDIUM, LARGE = "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"
PRICE_PER_MTOK = {SMALL: (0.10, 0.50), MEDIUM: (2.00, 10.00), LARGE: (4.00, 20.00)}   # input, output, in dollars
ENV = pathlib.Path(__file__).resolve().parents[2] / ".env"


class ModelStopped(Exception):
    """The model did not finish its answer (it refused, or ran out of room)."""


def load_env(path: pathlib.Path = ENV) -> None:
    """Read KEY=value lines from .env into the environment, without overwriting what is already set."""
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                os.environ.setdefault(key, value.strip().strip("'\""))


def ask(model: str, system: str, user: str, schema: dict, max_tokens: int = 16000) -> tuple[dict, dict]:
    """One typed step. Returns (the filled shape, {"tokens": n, "cost_usd": x})."""
    import anthropic
    load_env()
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise SystemExit(f"No Anthropic key found. Put one line in {ENV}:\n  ANTHROPIC_API_KEY=sk-ant-...")
    response = anthropic.Anthropic().messages.create(
        model=model, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"format": {"type": "json_schema", "schema": schema}},
    )
    if response.stop_reason != "end_turn":
        raise ModelStopped(response.stop_reason)
    text = next(b.text for b in response.content if b.type == "text")
    u = response.usage
    tokens_in = u.input_tokens + (u.cache_read_input_tokens or 0) + (u.cache_creation_input_tokens or 0)
    price_in, price_out = PRICE_PER_MTOK[model]
    return json.loads(text), {"tokens": tokens_in + u.output_tokens,
                              "cost_usd": (tokens_in * price_in + u.output_tokens * price_out) / 1e6}
