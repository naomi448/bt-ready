"""End-to-end CLI tests: one per fixture, asserting verdict and exit code."""

import json

import pytest

from bt_ready.cli import main, scan_repo
from conftest import FIXTURES

CASES = [
    ("legacy", "NOT-READY", 1),
    ("clean_v11", "READY", 0),
    ("mixed", "READY-WITH-FIXES", 0),
    ("pinned_legacy", "LEGACY-PINNED", 0),
]


@pytest.mark.parametrize("fixture,expected_verdict,expected_exit", CASES)
def test_fixture_verdict(fixture, expected_verdict, expected_exit):
    findings, verdict = scan_repo(FIXTURES / fixture)
    assert verdict == expected_verdict
    exit_code = 1 if any(f.severity == "blocker" for f in findings) else 0
    assert exit_code == expected_exit


@pytest.mark.parametrize("fixture,expected_verdict,expected_exit", CASES)
def test_fixture_cli_exit_code(fixture, expected_verdict, expected_exit, capsys):
    rc = main(["scan", str(FIXTURES / fixture)])
    out = capsys.readouterr().out
    assert rc == expected_exit
    assert f"VERDICT: {expected_verdict}" in out


def test_json_output(capsys):
    rc = main(["scan", str(FIXTURES / "legacy"), "--format", "json"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert payload["verdict"] == "NOT-READY"
    assert payload["exit_code"] == 1
    assert payload["summary"]["blockers"] >= 10
    rule_ids = {f["rule_id"] for f in payload["findings"]}
    assert {"BT001", "BT005", "BT006", "BT007", "DEP001"} <= rule_ids


def test_scan_is_deterministic():
    f1, v1 = scan_repo(FIXTURES / "legacy")
    f2, v2 = scan_repo(FIXTURES / "legacy")
    assert v1 == v2
    assert [f.to_dict() for f in f1] == [f.to_dict() for f in f2]
