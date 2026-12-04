"""Report renderers: human terminal report and machine JSON report."""

from __future__ import annotations

import json

from . import __version__
from .findings import Finding


def render_text(root: str, verdict: str, findings: list[Finding]) -> str:
    lines: list[str] = []
    lines.append(f"bt-ready {__version__} - scan of {root}")
    lines.append("=" * 60)
    if not findings:
        lines.append("No findings.")
    for f in findings:
        loc = f.path or "(repo)"
        if f.line:
            loc = f"{loc}:{f.line}"
        lines.append(f"[{f.severity.upper():7}] {f.rule_id}  {loc}")
        lines.append(f"          {f.message}")
        lines.append(f"          Why it matters: {f.why}")
        lines.append(f"          Fix: {f.replacement}")
        lines.append(f"          Reference: {f.doc_ref}")
    lines.append("-" * 60)
    blockers = sum(1 for f in findings if f.severity == "blocker")
    warnings = sum(1 for f in findings if f.severity == "warning")
    infos = sum(1 for f in findings if f.severity == "info")
    lines.append(
        f"Findings: {blockers} blocker(s), {warnings} warning(s), {infos} info"
    )
    lines.append(f"VERDICT: {verdict}")
    return "\n".join(lines) + "\n"


def render_json(root: str, verdict: str, findings: list[Finding]) -> str:
    payload = {
        "tool": "bt-ready",
        "version": __version__,
        "target": root,
        "verdict": verdict,
        "exit_code": 1 if any(f.severity == "blocker" for f in findings) else 0,
        "summary": {
            "blockers": sum(1 for f in findings if f.severity == "blocker"),
            "warnings": sum(1 for f in findings if f.severity == "warning"),
            "info": sum(1 for f in findings if f.severity == "info"),
        },
        "findings": [f.to_dict() for f in findings],
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"
