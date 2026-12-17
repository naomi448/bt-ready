"""Report renderers: terminal, machine JSON, and self-contained HTML."""

from __future__ import annotations

import html
import json

from . import __version__
from .findings import BLOCKER, INFO, WARNING, Finding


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


_VERDICT_CLASS = {
    "READY": "ready",
    "READY-WITH-FIXES": "fixes",
    "LEGACY-PINNED": "pinned",
    "NOT-READY": "notready",
}

_CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:2rem auto;
max-width:56rem;padding:0 1rem;color:#1a1a1a;background:#fff;line-height:1.45}
h1{font-size:1.4rem;margin-bottom:.2rem}
.meta{color:#555;font-size:.9rem;margin-bottom:1.2rem}
.verdict{border-radius:.5rem;padding:1rem 1.2rem;margin-bottom:1.2rem;
font-size:1.15rem;font-weight:700}
.verdict.ready{background:#e6f4ea;color:#137333}
.verdict.fixes{background:#fef7e0;color:#b06000}
.verdict.pinned{background:#e8f0fe;color:#174ea6}
.verdict.notready{background:#fce8e6;color:#a50e0e}
.counts{font-weight:400;font-size:.95rem}
h2{font-size:1.05rem;margin:1.6rem 0 .6rem;text-transform:capitalize}
.finding{border:1px solid #ddd;border-left:.35rem solid #999;border-radius:.35rem;
padding:.7rem 1rem;margin-bottom:.6rem}
.finding.blocker{border-left-color:#d93025}
.finding.warning{border-left-color:#f9ab00}
.finding.info{border-left-color:#1a73e8}
.head{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.9rem;
font-weight:700}
.loc{color:#555;font-weight:400}
.msg{margin:.35rem 0}
.detail{font-size:.92rem;color:#333;margin:.2rem 0}
.detail b{color:#111}
.empty{color:#137333;font-weight:600}
footer{margin-top:2rem;color:#777;font-size:.85rem}
""".strip()


def render_html(root: str, verdict: str, findings: list[Finding]) -> str:
    """Single self-contained HTML report: inline CSS, no external assets,
    no JavaScript. All target-derived text is HTML-escaped — filenames and
    messages come from the scanned (untrusted) repository."""
    esc = html.escape
    counts = {
        sev: sum(1 for f in findings if f.severity == sev)
        for sev in (BLOCKER, WARNING, INFO)
    }
    parts: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>bt-ready report — {esc(verdict)}</title>",
        f"<style>{_CSS}</style>",
        "</head>",
        "<body>",
        "<h1>bt-ready — SDK v11 readiness report</h1>",
        f'<p class="meta">bt-ready {esc(__version__)} · scan of '
        f"<code>{esc(root)}</code></p>",
        f'<div class="verdict {_VERDICT_CLASS.get(verdict, "fixes")}">'
        f"VERDICT: {esc(verdict)}"
        f'<div class="counts">{counts[BLOCKER]} blocker(s) · '
        f"{counts[WARNING]} warning(s) · {counts[INFO]} info</div></div>",
    ]
    if not findings:
        parts.append(
            '<p class="empty">No findings. This repository is consistent '
            "with Bittensor v11 as far as bt-ready can tell.</p>"
        )
    for severity in (BLOCKER, WARNING, INFO):
        group = [f for f in findings if f.severity == severity]
        if not group:
            continue
        parts.append(f"<h2>{esc(severity)}s ({len(group)})</h2>")
        for f in group:
            loc = f.path or "(repo)"
            if f.line:
                loc = f"{loc}:{f.line}"
            parts.append(f'<div class="finding {esc(severity)}">')
            parts.append(
                f'<div class="head">{esc(f.rule_id)} '
                f'<span class="loc">{esc(loc)}</span></div>'
            )
            parts.append(f'<p class="msg">{esc(f.message)}</p>')
            parts.append(
                f'<p class="detail"><b>Why it matters:</b> {esc(f.why)}</p>'
            )
            parts.append(
                f'<p class="detail"><b>Fix:</b> {esc(f.replacement)}</p>'
            )
            parts.append(
                f'<p class="detail"><b>Reference:</b> {esc(f.doc_ref)}</p>'
            )
            parts.append("</div>")
    parts.append(
        "<footer>Generated by bt-ready — offline, read-only scan. "
        "Exit code 1 iff any blocker exists.</footer>"
    )
    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts) + "\n"
