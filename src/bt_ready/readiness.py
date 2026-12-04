"""Repository readiness checks (RDY001-RDY007).

These check whether a newcomer can actually run the target repo:
run instructions, compute requirements, example config, entrypoints
that exist, and a licence. All readiness findings are warnings phrased
as a fix checklist (except a completely missing README, also a warning).
"""

from __future__ import annotations

import re

from .discovery import Repo
from .findings import READINESS, WARNING, Finding

DOC_REF = "bt-ready readiness checklist (proposal: 'Repository readiness')"

README_NAMES = ("README.md", "README.rst", "README.txt", "README")

COMPUTE_FILES = (
    "min_compute.yml", "min_compute.yaml",
    "min_compute_requirements.yml", "min_compute_requirements.yaml",
)

ENV_EXAMPLES = (
    ".env.example", ".env.sample", ".env.template", ".env.dist",
    "example.env", "config.example.yml", "config.example.yaml",
    "config.example.toml", "config.sample.yml",
)

LICENSE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING")


def _finding(rule_id, path, line, message, why, replacement):
    return Finding(
        rule_id=rule_id, severity=WARNING, category=READINESS,
        path=path, line=line, message=message, why=why,
        replacement=replacement, doc_ref=DOC_REF,
    )


def _run_instruction_for(readme: str, role: str) -> bool:
    """True when README shows how to run the given role ('miner'/'validator')."""
    low = readme.lower()
    if role not in low:
        return False
    patterns = [
        rf"python[^\n]*{role}",
        rf"{role}[^\n]*\.py",
        rf"run[^\n]*{role}",
        rf"{role}[^\n]*run",
    ]
    return any(re.search(p, low) for p in patterns)


def run_readiness(repo: Repo) -> list[Finding]:
    out: list[Finding] = []
    readme_file = repo.root_file(*README_NAMES)

    if readme_file is None:
        out.append(_finding(
            "RDY001", "", 0,
            "No README at the repository root",
            "The README is the entry point every newcomer (and the "
            "hackathon's setup instructions requirement) relies on.",
            "Add a README.md with setup and run instructions.",
        ))
        readme = ""
        readme_path = "README.md"
    else:
        readme = readme_file.read_text()
        readme_path = readme_file.relpath

    if readme_file is not None:
        if not _run_instruction_for(readme, "miner"):
            out.append(_finding(
                "RDY002", readme_path, 0,
                "README gives no miner run instructions",
                "A subnet repo that never shows how to start a miner "
                "cannot be run by a newcomer.",
                "Add the exact miner command, e.g. "
                "'python neurons/miner.py --netuid ... --wallet.name ...'.",
            ))
        if not _run_instruction_for(readme, "validator"):
            out.append(_finding(
                "RDY003", readme_path, 0,
                "README gives no validator run instructions",
                "A subnet repo that never shows how to start a "
                "validator cannot be run by a newcomer.",
                "Add the exact validator command, e.g. "
                "'python neurons/validator.py --netuid ... --wallet.name ...'.",
            ))

        # RDY006: entrypoints referenced in the README must exist
        referenced = set()
        for m in re.finditer(r"((?:neurons|scripts|src|bin)/[\w\-/]+\.py)", readme):
            referenced.add(m.group(1))
        for m in re.finditer(r"`([\w\-]+\.py)`", readme):
            referenced.add(m.group(1))
        existing_basenames = {f.abspath.name for f in repo.files}
        for ref in sorted(referenced):
            if not repo.has_file(ref) and ref not in existing_basenames:
                out.append(_finding(
                    "RDY006", readme_path, 0,
                    f"README references entrypoint '{ref}' which does not exist in the repo",
                    "Following the README literally fails at the "
                    "first command when the file it names is missing.",
                    f"Add '{ref}' to the repo, or fix the README to "
                    "name the real entrypoint.",
                ))

    # RDY004: compute requirements (file, or an explicit README section)
    has_compute_file = repo.has_file(*COMPUTE_FILES)
    readme_mentions_compute = bool(
        re.search(r"(min_compute|compute requirements|hardware requirements|minimum requirements|gpu|vram)",
                  readme, re.IGNORECASE)
    )
    if not has_compute_file and not readme_mentions_compute:
        out.append(_finding(
            "RDY004", readme_path if readme_file is not None else "", 0,
            "No compute requirements declared (no min_compute file, no hardware section in README)",
            "Miners cannot tell whether their machine can run the "
            "subnet before they start.",
            "Add a min_compute.yml (or a hardware/compute section "
            "in the README) with CPU/RAM/GPU requirements.",
        ))

    # RDY005: example env/config
    if not repo.has_file(*ENV_EXAMPLES):
        out.append(_finding(
            "RDY005", "", 0,
            "No example environment/config file (.env.example, config.example.*, ...)",
            "Without an example, newcomers must guess every "
            "environment variable and config key the code expects.",
            "Add a .env.example (or config.example) listing every "
            "variable with safe placeholder values.",
        ))

    # RDY007: licence
    if not repo.has_file(*LICENSE_NAMES):
        out.append(_finding(
            "RDY007", "", 0,
            "No LICENSE file",
            "The hackathon requires an open-source repository; "
            "without a licence the code is legally all-rights-reserved.",
            "Add a LICENSE file (e.g. MIT) at the repository root.",
        ))

    return out
