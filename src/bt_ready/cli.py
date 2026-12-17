"""bt-ready command line interface.

Usage:
    bt-ready scan <path> [--format text|json|html] [--html-out FILE]

--format html prints a single self-contained HTML report to stdout.
--html-out FILE additionally writes that HTML report to FILE (the chosen
--format report still goes to stdout), e.g. for a CI artefact.

Exit code: 1 when the scan produces any blocker finding, otherwise 0.
This is deliberate, so CI can fail a build on blockers only; warnings
(READY-WITH-FIXES / LEGACY-PINNED) do not fail the build.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .deps import run_deps
from .discovery import discover
from .findings import Finding, compute_verdict
from .readiness import run_readiness
from .report import render_html, render_json, render_text
from .rules import run_rules


def scan_repo(root: str | Path) -> tuple[list[Finding], str]:
    """Run every check group against *root* (read-only) and return
    (findings sorted deterministically, verdict)."""
    repo = discover(root)
    findings: list[Finding] = []
    findings.extend(run_rules(repo))
    findings.extend(run_deps(repo))
    findings.extend(run_readiness(repo))
    findings.sort(key=lambda f: f.sort_key())
    return findings, compute_verdict(findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bt-ready",
        description="SDK v11 readiness & migration scanner for "
        "Bittensor subnet repositories.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="Scan a subnet repository")
    scan.add_argument("path", help="Path to the repository to scan")
    scan.add_argument(
        "--format", choices=("text", "json", "html"), default="text",
        help="Report format (default: text)",
    )
    scan.add_argument(
        "--html-out", metavar="FILE", default=None,
        help="Also write the self-contained HTML report to FILE",
    )
    args = parser.parse_args(argv)

    if args.command == "scan":
        root = Path(args.path)
        if not root.is_dir():
            print(f"bt-ready: '{args.path}' is not a directory", file=sys.stderr)
            return 2
        findings, verdict = scan_repo(root)
        if args.html_out:
            Path(args.html_out).write_text(
                render_html(str(root), verdict, findings), encoding="utf-8"
            )
        if args.format == "json":
            sys.stdout.write(render_json(str(root), verdict, findings))
        elif args.format == "html":
            sys.stdout.write(render_html(str(root), verdict, findings))
        else:
            sys.stdout.write(render_text(str(root), verdict, findings))
        return 1 if any(f.severity == "blocker" for f in findings) else 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
