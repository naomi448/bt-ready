"""Repository discovery: walk a target repo read-only and classify its files.

Pure standard library, deterministic ordering, never writes to the target.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
}

# Extensions treated as "text" for string-based rules (docs & scripts).
TEXT_EXTENSIONS = {
    ".md",
    ".rst",
    ".txt",
    ".sh",
    ".bash",
    ".zsh",
    ".toml",
    ".yml",
    ".yaml",
    ".cfg",
    ".ini",
    ".env",
}

TEXT_BASENAMES = {
    "Dockerfile",
    "Makefile",
    ".env",
    ".env.example",
    ".env.sample",
    ".env.template",
}


@dataclass
class RepoFile:
    abspath: Path
    relpath: str  # posix-style, relative to root

    def read_text(self) -> str:
        try:
            return self.abspath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""


@dataclass
class Repo:
    root: Path
    files: list[RepoFile] = field(default_factory=list)

    @property
    def python_files(self) -> list[RepoFile]:
        return [f for f in self.files if f.relpath.endswith(".py")]

    @property
    def text_files(self) -> list[RepoFile]:
        out = []
        for f in self.files:
            name = f.abspath.name
            if (
                Path(f.relpath).suffix in TEXT_EXTENSIONS
                or name in TEXT_BASENAMES
                or name.startswith(".env")
                or name.startswith("requirements")
                or name.startswith("Dockerfile")
            ):
                out.append(f)
        return out

    def has_file(self, *names: str) -> bool:
        lowered = {f.relpath.lower() for f in self.files}
        basenames = {Path(f.relpath).name.lower() for f in self.files}
        return any(n.lower() in lowered or n.lower() in basenames for n in names)

    def root_file(self, *names: str) -> RepoFile | None:
        for f in self.files:
            if "/" not in f.relpath and f.relpath.lower() in {n.lower() for n in names}:
                return f
        return None


def discover(root: str | Path) -> Repo:
    root = Path(root).resolve()
    found: list[RepoFile] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            abspath = Path(dirpath) / name
            relpath = abspath.relative_to(root).as_posix()
            found.append(RepoFile(abspath=abspath, relpath=relpath))
    found.sort(key=lambda f: f.relpath)
    return Repo(root=root, files=found)
