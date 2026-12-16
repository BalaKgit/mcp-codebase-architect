from pathlib import Path

from mcp_codebase_architect.gitignore import GitIgnoreWalker

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "sample_repo"


def test_gitignore_excludes_ignored_directory():
    walker = GitIgnoreWalker(FIXTURE_ROOT)
    files = walker.iter_files(suffixes=frozenset({".py"}))
    rel_paths = {p.relative_to(FIXTURE_ROOT).as_posix() for p in files}
    assert "ignored_pkg/secret.py" not in rel_paths
    assert "app/main.py" in rel_paths


def test_default_excludes_pycache():
    walker = GitIgnoreWalker(FIXTURE_ROOT)
    assert walker.is_ignored("__pycache__/foo.pyc")