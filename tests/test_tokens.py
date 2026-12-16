from mcp_codebase_architect.tokens import estimate_tokens, truncate_to_token_budget


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 8) == 2


def test_truncate_to_token_budget():
    text = "line\n" * 100
    out, truncated = truncate_to_token_budget(text, max_tokens=5)
    assert truncated
    assert len(out) < len(text)