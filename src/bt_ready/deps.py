"""Dependency & pin audit (DEP001-DEP005).

Parses pyproject.toml, requirements*.txt and Dockerfiles in the target
repo. Facts are grounded in the official migration page: v11 replaces
the separate ``bittensor-cli`` (v9) and ``bittensor_wallet`` packages
with one ``bittensor`` package, supports Python 3.10-3.14, and warns
that a pin like ``bittensor<11`` / ``bittensor~=10`` silently keeps a
repo on v10.
"""

from __future__ import annotations

import re

from .discovery import Repo, RepoFile
from .findings import BLOCKER, DEPS, INFO, WARNING, Finding
from .parsers import (
    dockerfile_bittensor_refs,
    parse_pyproject,
    parse_requirements,
    split_requirement,
)

DOC_REF = "bittensor.com/docs/migration - overview table & 'Pinned requirements' note"

SUPERSEDED = {"bittensor-cli", "bittensor-wallet"}

EXPLANATION_WORDS = (
    "legacy", "pin", "pinned", "deliberate", "intentional", "v10", "v9",
    "old sdk", "do not upgrade", "not upgrade", "stays on", "keep on",
)


def _finding(rule_id, severity, f, line, message, why, replacement):
    return Finding(
        rule_id=rule_id, severity=severity, category=DEPS,
        path=f.relpath if f else "", line=line, message=message,
        why=why, replacement=replacement, doc_ref=DOC_REF,
    )


def _exact_version(spec: str) -> str | None:
    m = re.search(r"==\s*([0-9][0-9A-Za-z.\-]*)", spec)
    return m.group(1) if m else None


def _spec_excludes_v11(spec: str) -> bool:
    """True when a bittensor specifier cannot select v11+."""
    s = spec.replace(" ", "")
    if not s:
        return False
    if re.search(r"==\s*(?:[0-9]|10)\.", s) and not re.search(r"==\s*11\.", s):
        # ==10.x or ==9.x etc (any exact pin below 11)
        m = re.search(r"==\s*(\d+)\.", s)
        if m and int(m.group(1)) < 11:
            return True
    if "<11" in s or "<=10" in s:
        return True
    if "~=10" in s or "~=9" in s:
        return True
    m = re.search(r"==\s*(\d+)(?:\.|$)", s)
    if m and int(m.group(1)) < 11:
        return True
    return False


def _spec_requires_v11(spec: str) -> bool:
    s = spec.replace(" ", "")
    return ">=11" in s or "~=11" in s or bool(re.search(r"==\s*11(?:\.|$)", s))


def _has_explanation(req_comment: str, repo_texts: list[str]) -> bool:
    haystacks = [req_comment] + repo_texts
    for h in haystacks:
        low = h.lower()
        if "bittensor" in low and any(w in low for w in EXPLANATION_WORDS):
            return True
        if any(w in low for w in ("legacy pin", "pinned legacy", "deliberately pinned")):
            return True
    return False


def run_deps(repo: Repo) -> list[Finding]:
    out: list[Finding] = []

    # Collect every bittensor-ish requirement: (name, spec, file, line, comment)
    refs: list[tuple[str, str, RepoFile, int, str]] = []

    readme_texts: list[str] = []
    for name in ("README.md", "README.rst", "README.txt", "README"):
        rf = repo.root_file(name)
        if rf is not None:
            readme_texts.append(rf.read_text())

    for f in repo.files:
        base = f.abspath.name
        if base == "pyproject.toml":
            pp = parse_pyproject(f.read_text())
            for dep, line in pp.dependencies:
                name, spec = split_requirement(dep)
                refs.append((name, spec, f, line, ""))
            if pp.requires_python:
                out.extend(_check_python_range(pp.requires_python, f, pp.requires_python_line))
        elif base.startswith("requirements") and base.endswith(".txt"):
            for req in parse_requirements(f.read_text()):
                refs.append((req.name, req.spec, f, req.line, req.comment))
        elif base.startswith("Dockerfile"):
            for pkg, spec, line in dockerfile_bittensor_refs(f.read_text()):
                refs.append((pkg, spec, f, line, ""))

    # DEP001: superseded packages
    for name, spec, f, line, _c in refs:
        if name in SUPERSEDED:
            out.append(_finding(
                "DEP001", BLOCKER, f, line,
                f"Superseded package '{name}' is still required",
                "Bittensor v11 is one unified package: bittensor-cli "
                "(v9) and bittensor_wallet are superseded, and a stale "
                "bittensor-cli can even delete the v11 btcli script "
                "when uninstalled afterwards.",
                "Remove bittensor-cli / bittensor-wallet and require "
                "only 'bittensor>=11' (the CLI and wallet are included).",
            ))

    bt_refs = [r for r in refs if r[0] == "bittensor"]

    # DEP002: conflicting bittensor pins between files
    exacts: dict[str, list[tuple[RepoFile, int]]] = {}
    for _name, spec, f, line, _c in bt_refs:
        ev = _exact_version(spec)
        if ev:
            exacts.setdefault(ev, []).append((f, line))
    if len(exacts) > 1:
        versions = ", ".join(sorted(exacts))
        for ev, places in exacts.items():
            for f, line in places:
                out.append(_finding(
                    "DEP002", BLOCKER, f, line,
                    f"Conflicting bittensor pins across the repo (exact versions: {versions})",
                    "Different files in the same repo demand different "
                    "exact bittensor versions, so the environment that "
                    "gets built depends on which file a tool reads.",
                    "Use one consistent bittensor requirement in every "
                    "file (pyproject.toml, requirements, Dockerfile).",
                ))
    else:
        # exact pre-v11 pin in one file + a >=11 requirement in another
        pre11 = [(s, f, l) for _n, s, f, l, _c in bt_refs if _spec_excludes_v11(s)]
        v11 = [(s, f, l) for _n, s, f, l, _c in bt_refs if _spec_requires_v11(s)]
        if pre11 and v11:
            for _s, f, l in pre11:
                out.append(_finding(
                    "DEP002", BLOCKER, f, l,
                    "Conflicting bittensor requirements: this file pins "
                    "pre-v11 while another file requires v11+",
                    "Different files in the same repo disagree about "
                    "the bittensor major version.",
                    "Use one consistent bittensor requirement in every file.",
                ))

    # DEP003 / DEP005: per bittensor reference.
    # An "explanation" must live in a comment (the requirement's own inline
    # comment, or a comment line in the same file) or in the README - not
    # merely in a project name or an unrelated string in the file.
    def _comment_texts(f: RepoFile) -> list[str]:
        texts = []
        for raw in f.read_text().splitlines():
            if "#" in raw:
                texts.append(raw.split("#", 1)[1])
        return texts

    for _name, spec, f, line, comment in bt_refs:
        if _spec_excludes_v11(spec):
            if _has_explanation(comment, readme_texts + _comment_texts(f)):
                out.append(_finding(
                    "DEP003", INFO, f, line,
                    f"Deliberate pre-v11 bittensor pin ({spec}) - explanation found",
                    "The repo pins a pre-v11 bittensor and says why. "
                    "Per the migration docs, such a pin keeps working "
                    "against v10 untouched - the v11 changes simply do "
                    "not apply until the pin moves.",
                    "No action required while the pin is deliberate; "
                    "see the migration rules for what moving to v11 "
                    "will involve.",
                ))
            else:
                out.append(_finding(
                    "DEP003", WARNING, f, line,
                    f"Pre-v11 bittensor pin ({spec}) with no explanation",
                    "Per the migration docs this fails silently: "
                    "anything pinning bittensor<11 or ~=10 keeps "
                    "working against v10 untouched, so the repo may "
                    "be stuck on the old SDK without anyone noticing.",
                    "Either move the pin to bittensor>=11, or document "
                    "in the repo (comment/README) that the old pin is "
                    "deliberate and why.",
                ))
        elif not spec:
            out.append(_finding(
                "DEP005", WARNING, f, line,
                "bittensor is required without any version constraint",
                "With a breaking major release (v11), an unpinned "
                "bittensor requirement makes builds non-reproducible: "
                "the same repo can install v10-era or v11 behaviour "
                "depending on when it was built.",
                "Pin a range, e.g. 'bittensor>=11,<12'.",
            ))

    return out


def _check_python_range(spec: str, f: RepoFile, line: int) -> list[Finding]:
    out: list[Finding] = []
    flat = [(int(a), int(b)) for a, b in re.findall(r"(\d+)\.(\d+)", spec)]
    bad = False
    if flat:
        lowest = min(flat)
        highest = max(flat)
        if lowest < (3, 10):
            bad = True
        if highest > (3, 15):
            bad = True
        if ">=" in spec and lowest >= (3, 15):
            bad = True
    if bad:
        out.append(_finding(
            "DEP004", WARNING, f, line,
            f"requires-python '{spec}' is outside the range Bittensor v11 supports",
            "Bittensor v11 ships wheels for Python 3.10-3.14; "
            "declaring support outside that range promises an "
            "environment the SDK does not provide.",
            "Declare requires-python consistent with Python "
            "3.10-3.14, e.g. '>=3.10,<3.15'.",
        ))
    return out
