"""Core Finding dataclass and severity/verdict constants for bt-ready."""

from __future__ import annotations

from dataclasses import asdict, dataclass

# Severity levels, most severe first.
BLOCKER = "blocker"
WARNING = "warning"
INFO = "info"

SEVERITY_ORDER = {BLOCKER: 0, WARNING: 1, INFO: 2}

# Categories
MIGRATION = "migration"
DEPS = "deps"
READINESS = "readiness"

# Verdicts
READY = "READY"
READY_WITH_FIXES = "READY-WITH-FIXES"
LEGACY_PINNED = "LEGACY-PINNED"
NOT_READY = "NOT-READY"


@dataclass(frozen=True)
class Finding:
    """One scanner finding.

    ``path`` is always relative to the scanned repository root, using
    forward slashes, so reports are deterministic across machines.
    ``line`` is 1-based; 0 means "file-level" (no specific line).
    """

    rule_id: str
    severity: str
    category: str
    path: str
    line: int
    message: str
    why: str
    replacement: str
    doc_ref: str

    def sort_key(self) -> tuple:
        return (
            SEVERITY_ORDER[self.severity],
            self.rule_id,
            self.path,
            self.line,
            self.message,
        )

    def to_dict(self) -> dict:
        return asdict(self)


def compute_verdict(findings: list[Finding]) -> str:
    """Verdict logic (also documented in docs/RULES.md).

    - NOT-READY: any blocker finding.
    - LEGACY-PINNED: a deliberate pre-v11 pin was detected (rule DEP003 at
      info severity) and there are no blockers. Takes precedence over
      READY / READY-WITH-FIXES because the pin is the headline fact.
    - READY-WITH-FIXES: any warning, no blockers, no deliberate pin.
    - READY: nothing above info severity and no deliberate pin.
    """
    if any(f.severity == BLOCKER for f in findings):
        return NOT_READY
    if any(f.rule_id == "DEP003" and f.severity == INFO for f in findings):
        return LEGACY_PINNED
    if any(f.severity == WARNING for f in findings):
        return READY_WITH_FIXES
    return READY
