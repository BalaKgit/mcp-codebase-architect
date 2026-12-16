"""Rough token estimation for budgeting summaries (chars / 4 heuristic)."""

from __future__ import annotations


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


def truncate_to_token_budget(text: str, max_tokens: int) -> tuple[str, bool]:
    """Return text truncated to approx max_tokens; second value is whether truncated."""
    if max_tokens <= 0:
        return "", True
    budget_chars = max_tokens * 4
    if len(text) <= budget_chars:
        return text, False
    clipped = text[:budget_chars].rsplit("\n", 1)[0]
    suffix = f"\n\n… [truncated to ~{max_tokens} tokens]"
    return clipped + suffix, True