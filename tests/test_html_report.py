"""HTML renderer tests: verdict, grouping, escaping, empty findings."""

from bt_ready.cli import main, scan_repo
from bt_ready.findings import Finding
from bt_ready.report import render_html


def _finding(**over):
    base = dict(
        rule_id="BT001", severity="blocker", category="migration",
        path="neurons/miner.py", line=15,
        message="'bt.Axon' was removed in v11",
        why="The networking stack is gone.",
        replacement="Use the v11 intent API.",
        doc_ref="Migration docs, 'Networking stack'",
    )
    base.update(over)
    return Finding(**base)


def test_html_verdict_counts_and_grouping():
    findings = [
        _finding(),
        _finding(rule_id="BT009", severity="warning", line=3),
        _finding(rule_id="DEP003", severity="info", line=1),
    ]
    out = render_html("some/repo", "NOT-READY", findings)
    assert out.startswith("<!DOCTYPE html>")
    assert "VERDICT: NOT-READY" in out
    assert "1 blocker(s) · 1 warning(s) · 1 info" in out
    assert "<h2>blockers (1)</h2>" in out
    assert "<h2>warnings (1)</h2>" in out
    assert "<h2>infos (1)</h2>" in out
    assert "BT001" in out and "neurons/miner.py:15" in out
    assert "Why it matters:" in out and "Fix:" in out
    assert "Reference:" in out
    # Self-contained: inline CSS, no scripts, no external references.
    assert "<style>" in out and "<script" not in out
    assert "http://" not in out and "https://" not in out


def test_html_empty_findings():
    out = render_html("clean/repo", "READY", [])
    assert "VERDICT: READY" in out
    assert "No findings." in out
    assert "0 blocker(s) · 0 warning(s) · 0 info" in out
    assert "<h2>" not in out


def test_html_escapes_untrusted_target_text():
    evil = _finding(
        path='neurons/<script>alert(1)</script>.py',
        message='bad <img src=x onerror="alert(2)"> & "quotes"',
        why="<b>not bold</b>",
        replacement="a < b",
        doc_ref="docs & more",
    )
    out = render_html("<script>root</script>", "NOT-READY", [evil])
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in out
    assert "<img src=x" not in out
    assert "&lt;img" in out
    assert "<b>not bold</b>" not in out
    assert "&lt;b&gt;not bold&lt;/b&gt;" in out
    assert "<script>root</script>" not in out


def test_html_deterministic():
    findings = [_finding(), _finding(rule_id="BT002", line=9)]
    assert render_html("r", "NOT-READY", findings) == render_html(
        "r", "NOT-READY", findings
    )


def test_cli_format_html_and_html_out(tmp_path, capsys):
    from pathlib import Path

    legacy = Path(__file__).parent.parent / "fixtures" / "legacy"
    out_file = tmp_path / "report.html"
    code = main(["scan", str(legacy), "--format", "html",
                 "--html-out", str(out_file)])
    assert code == 1  # blockers present
    stdout = capsys.readouterr().out
    assert stdout.startswith("<!DOCTYPE html>")
    assert "VERDICT: NOT-READY" in stdout
    assert out_file.read_text(encoding="utf-8") == stdout


def test_cli_html_out_with_text_format(tmp_path, capsys):
    from pathlib import Path

    clean = Path(__file__).parent.parent / "fixtures" / "clean_v11"
    out_file = tmp_path / "report.html"
    code = main(["scan", str(clean), "--html-out", str(out_file)])
    assert code == 0
    assert "VERDICT: READY" in capsys.readouterr().out
    assert "No findings." in out_file.read_text(encoding="utf-8")


def test_scan_fixtures_html_verdicts():
    from pathlib import Path

    root = Path(__file__).parent.parent / "fixtures"
    for name, verdict in [
        ("legacy", "NOT-READY"),
        ("clean_v11", "READY"),
        ("mixed", "READY-WITH-FIXES"),
        ("pinned_legacy", "LEGACY-PINNED"),
    ]:
        findings, actual = scan_repo(root / name)
        assert actual == verdict
        assert f"VERDICT: {verdict}" in render_html(name, actual, findings)
