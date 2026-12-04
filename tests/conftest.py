import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

FIXTURES = ROOT / "fixtures"

import pytest  # noqa: E402


@pytest.fixture()
def make_repo(tmp_path):
    """Write {relpath: content} files into a temp dir and return its Path."""

    def _make(files: dict[str, str]) -> Path:
        for rel, content in files.items():
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return tmp_path

    return _make


def rule_ids(findings, prefix=None):
    ids = [f.rule_id for f in findings]
    if prefix:
        ids = [i for i in ids if i.startswith(prefix)]
    return ids
