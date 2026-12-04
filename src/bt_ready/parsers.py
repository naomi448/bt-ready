"""Parsers for Python source, requirements files, pyproject.toml and Dockerfiles.

Pure standard library. Python files are parsed with ``ast`` and never
executed. ``tomllib`` is used when available (Python 3.11+); a small
regex fallback extracts dependency strings on 3.10.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------

def parse_python(text: str) -> ast.Module | None:
    """Return the AST for *text*, or None if it does not parse."""
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


def iter_calls(tree: ast.AST):
    """Yield every ast.Call node in the tree."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            yield node


def dotted_name(node: ast.AST) -> str | None:
    """Return 'a.b.c' for an Attribute/Name chain, else None."""
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return None


def root_and_attr(node: ast.AST) -> tuple[str | None, str | None]:
    """For an Attribute node return (root name, final attribute)."""
    if not isinstance(node, ast.Attribute):
        return None, None
    cur: ast.AST = node
    while isinstance(cur, ast.Attribute):
        cur = cur.value
    root = cur.id if isinstance(cur, ast.Name) else None
    return root, node.attr


# ---------------------------------------------------------------------------
# requirements*.txt
# ---------------------------------------------------------------------------

_REQ_LINE = re.compile(
    r"^\s*([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*(.*)$"
)


@dataclass
class Requirement:
    name: str  # normalised: lowercase, underscores -> dashes
    spec: str  # version specifier text, "" when unpinned
    line: int
    comment: str  # inline comment on the same line, "" when absent
    raw: str


def parse_requirements(text: str) -> list[Requirement]:
    out: list[Requirement] = []
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        comment = ""
        if "#" in raw_line:
            comment = raw_line.split("#", 1)[1].strip()
        code = raw_line.split("#", 1)[0].strip()
        m = _REQ_LINE.match(code)
        if not m:
            continue
        name = m.group(1).lower().replace("_", "-")
        spec = m.group(2).strip()
        out.append(
            Requirement(name=name, spec=spec, line=lineno, comment=comment, raw=code)
        )
    return out


# ---------------------------------------------------------------------------
# pyproject.toml
# ---------------------------------------------------------------------------

@dataclass
class PyProject:
    dependencies: list[tuple[str, int]] = field(default_factory=list)  # (req, line)
    requires_python: str | None = None
    requires_python_line: int = 0
    raw_text: str = ""


_REQ_STRING = re.compile(r'"([^"]+)"|\'([^\']+)\'')


def _line_of(text: str, needle: str, start: int = 0) -> int:
    idx = text.find(needle, start)
    if idx < 0:
        return 0
    return text.count("\n", 0, idx) + 1


def parse_pyproject(text: str) -> PyProject:
    pp = PyProject(raw_text=text)
    data = None
    try:
        import tomllib

        data = tomllib.loads(text)
    except Exception:
        data = None

    if data is not None:
        project = data.get("project", {}) or {}
        deps = project.get("dependencies", []) or []
        for dep in deps:
            if isinstance(dep, str):
                pp.dependencies.append((dep, _line_of(text, dep)))
        rp = project.get("requires-python")
        if isinstance(rp, str):
            pp.requires_python = rp
            pp.requires_python_line = _line_of(text, rp)
        # optional-dependencies count too
        opt = project.get("optional-dependencies", {}) or {}
        for group in opt.values():
            if isinstance(group, list):
                for dep in group:
                    if isinstance(dep, str):
                        pp.dependencies.append((dep, _line_of(text, dep)))
        return pp

    # Fallback (no tomllib): pull quoted strings out of dependency arrays.
    for m in re.finditer(r"dependencies\s*=\s*\[(.*?)\]", text, re.S):
        body = m.group(1)
        for sm in _REQ_STRING.finditer(body):
            dep = sm.group(1) or sm.group(2)
            if dep:
                pp.dependencies.append((dep, _line_of(text, dep)))
    m = re.search(r'requires-python\s*=\s*"([^"]+)"', text)
    if m:
        pp.requires_python = m.group(1)
        pp.requires_python_line = _line_of(text, m.group(1))
    return pp


def split_requirement(dep: str) -> tuple[str, str]:
    """Split 'bittensor>=11,<12' -> ('bittensor', '>=11,<12')."""
    m = re.match(r"^\s*([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*(.*)$", dep.strip())
    if not m:
        return dep.strip().lower(), ""
    return m.group(1).lower().replace("_", "-"), m.group(2).strip()


# ---------------------------------------------------------------------------
# Dockerfile
# ---------------------------------------------------------------------------

_DOCKER_PKG = re.compile(
    r"(bittensor[\w\-]*)([<>=!~][^\s\"'\\]+)?", re.IGNORECASE
)


def dockerfile_bittensor_refs(text: str) -> list[tuple[str, str, int]]:
    """Return (package, spec, line) for bittensor-ish installs in a Dockerfile."""
    out: list[tuple[str, str, int]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if "install" not in line and "bittensor" not in line.lower():
            continue
        for m in _DOCKER_PKG.finditer(line):
            pkg = m.group(1).lower().replace("_", "-")
            spec = m.group(2) or ""
            out.append((pkg, spec, lineno))
    return out
