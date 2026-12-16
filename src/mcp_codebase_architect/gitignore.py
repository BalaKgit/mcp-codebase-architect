"""Respect .gitignore when scanning repositories."""

from __future__ import annotations

from pathlib import Path

import pathspec

DEFAULT_IGNORE = pathspec.PathSpec.from_lines(
    "gitignore",
    [
        ".git/",
        "__pycache__/",
        "*.pyc",
        ".venv/",
        "venv/",
        "node_modules/",
        ".mypy_cache/",
        ".pytest_cache/",
        "dist/",
        "build/",
        "*.egg-info/",
    ],
)


def read_dir_gitignore(dir_path: Path) -> pathspec.PathSpec | None:
    gi = dir_path / ".gitignore"
    if not gi.is_file():
        return None
    return pathspec.PathSpec.from_lines("gitignore", _read_ignore_lines(gi))


def _read_ignore_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


class GitIgnoreWalker:
    """Track nested .gitignore rules while walking a repository tree."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self._spec_stack: list[pathspec.PathSpec] = [DEFAULT_IGNORE]
        root_spec = read_dir_gitignore(self.root)
        if root_spec:
            self._spec_stack.append(root_spec)

    def is_ignored(self, rel_posix: str, is_dir: bool = False) -> bool:
        path_for_match = rel_posix.rstrip("/")
        if is_dir:
            path_for_match = f"{path_for_match}/"
        return any(spec.match_file(path_for_match) for spec in reversed(self._spec_stack))

    def iter_files(self, suffixes: frozenset[str] | None = None) -> list[Path]:
        """Return non-ignored files under root, optionally filtered by suffix."""
        results: list[Path] = []

        def walk(dir_path: Path, rel_parts: tuple[str, ...]) -> None:
            rel = "/".join(rel_parts) if rel_parts else ""
            if rel and self.is_ignored(rel, is_dir=True):
                return
            extra = read_dir_gitignore(dir_path)
            if extra:
                self._spec_stack.append(extra)
            try:
                for child in sorted(dir_path.iterdir()):
                    name = child.name
                    child_rel = "/".join((*rel_parts, name)) if rel_parts else name
                    if child.is_dir():
                        if self.is_ignored(child_rel, is_dir=True):
                            continue
                        walk(child, (*rel_parts, name))
                    elif child.is_file():
                        if self.is_ignored(child_rel):
                            continue
                        if suffixes and child.suffix not in suffixes:
                            continue
                        results.append(child)
            finally:
                if extra:
                    self._spec_stack.pop()

        walk(self.root, ())
        return results