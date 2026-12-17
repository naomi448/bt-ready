# bt-ready

**The SDK v11 readiness & migration scanner for Bittensor subnet repositories.**

Point bt-ready at any subnet repository and, in one offline command, learn whether that code can actually run on today's Bittensor — and exactly which lines to fix if it cannot.

> Built for **Track 2: Developer Tools & Infrastructure** at the 2026 Bittensor Global Hackathon (HackQuest). See [PROPOSAL.md](PROPOSAL.md) for the Checkpoint #1 project proposal.

## The problem

Bittensor v11 is a breaking release: one unified package replaces the separate v10 SDK and v9 CLI, legacy classes and patterns are removed or renamed, the metagraph changed shape, and CLI syntax changed. In the field this means:

- The official legacy subnet template is archived and states it does not work with current releases, yet it is still the starting point many newcomers clone first.
- Real subnet repositories still pin older SDK versions — some deliberately, many unknowingly — and pins often disagree between a repo's own files.
- The errors newcomers hit (missing imports, vanished attributes, unknown CLI commands) name no cause and no replacement, so diagnosis is hours of trial and error.
- AI coding assistants were trained mostly on legacy-SDK patterns and routinely generate code against APIs that no longer exist.

Today no single command answers the first question every developer asks of a cloned subnet repo: *can this code run on current Bittensor, and if not, what exactly must change?*

## What bt-ready does

bt-ready is an open-source Python CLI that statically scans a subnet repository — read-only, offline by default, no wallet, no TAO, no node, and it never modifies the target code.

It runs three groups of checks:

1. **v11 migration rules.** AST and configuration analysis flags legacy v9/v10 patterns: removed networking and helper APIs, legacy metagraph access styles, legacy Subtensor usage, and legacy btcli commands in READMEs, scripts and Dockerfiles. Every finding gives file:line, why the pattern breaks on v11, and its official replacement. The rule catalogue is derived from — and cited against — Bittensor's official migration documentation, and verified against the installed SDK surface during the build. No rule is invented.
2. **Dependency & pin audit.** Parses `pyproject.toml`, requirements files and Dockerfiles for superseded packages, conflicting pins between files, unexplained pre-v11 pins, and unsupported Python ranges. Deliberate legacy pins and accidental ones are both reported factually, never silently passed.
3. **Repository readiness.** Checks the things that decide whether a newcomer can run the repo at all: miner/validator run instructions, declared compute requirements, example configuration, entrypoints that actually exist, and a licence. Findings are phrased as a fix checklist, not a bare score.

Findings are ordered by severity (blocker / warning / info), and the scan ends in a plain-language verdict:

| Verdict | Meaning |
|---|---|
| `READY` | No blockers and no warnings — the repo is consistent with current Bittensor. |
| `READY-WITH-FIXES` | No blockers, but warnings should be fixed first. |
| `LEGACY-PINNED` | The repo **deliberately** pins a pre-v11 SDK (an explanation for the pin is present in the repo) and has no blockers. |
| `NOT-READY` | One or more blockers would prevent the code from running on current Bittensor. |

**Exit code: 1 if any blocker finding exists, otherwise 0** — so CI fails
on blockers only; READY, READY-WITH-FIXES and LEGACY-PINNED all exit 0.
The full rule catalogue and verdict logic live in
[docs/RULES.md](docs/RULES.md). Real-repository results — the archived
official template, Subnet 1 (prompting) and Subnet 34 (bitmind) — are in
[docs/CASE-STUDIES.md](docs/CASE-STUDIES.md).

## Usage

```bash
bt-ready scan ./some-subnet-repo                 # human report in the terminal
bt-ready scan ./some-subnet-repo --format json   # machine report for CI / AI agents
bt-ready scan ./some-subnet-repo --format html > report.html   # self-contained HTML
bt-ready scan ./some-subnet-repo --html-out report.html         # terminal + HTML file
```

The HTML report is a single self-contained file (inline CSS, no
JavaScript, no external assets) with the verdict, summary counts and
findings grouped by severity — safe to attach to an issue or keep as a
CI artefact.

## Use it in CI (GitHub Action)

bt-ready ships a composite GitHub Action. Add this to
`.github/workflows/bt-ready.yml` in your subnet repo (ready-to-copy
version: [docs/github-action.yml](docs/github-action.yml)):

```yaml
name: bt-ready
on: [push, pull_request]
jobs:
  bt-ready:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: naomi448/bt-ready@main
        with:
          path: .
          html-report: bt-ready-report.html
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: bt-ready-report
          path: bt-ready-report.html
```

The job fails when blocker findings exist (exit code 1); warnings pass.
Inputs: `path` (default `.`), `format` (`text`/`json`/`html`, default
`text`), `html-report` (optional HTML file path), `python-version`
(default `3.12`).

Install for development (pure standard library — no runtime
dependencies, Python ≥ 3.10):

```bash
pip install -e .
python -m pytest        # run the test suite
bt-ready scan fixtures/legacy     # demo: NOT-READY, exit code 1
bt-ready scan fixtures/clean_v11  # demo: READY, exit code 0
```

bt-ready is subnet-agnostic: its subject is any subnet's *repository*, not a single netuid. It does not require the Bittensor SDK to be installed in order to scan — it reads code, it does not run it.

A bundled fixture corpus (small sample repos: legacy, clean-v11, mixed, and deliberately-legacy) doubles as the test suite and as a fully offline demo: the whole flow can be run with no network, wallet, or TAO.

## Architecture

```
target repo ─► discovery (Python files, config, docs, Docker)
            ─► parsers (AST for .py; structured parsers for config)
            ─► pure rule engine (each rule = one small deterministic function;
            │    finding = {rule_id, severity, file, line, explanation,
            │    replacement, doc_reference})
            ─► dependency auditor + readiness checker
            ─► renderers (terminal / JSON / static HTML)
            ─► CLI with CI exit codes + GitHub Action template
```

Design principles: the engine is pure and deterministic (same input, same output); every rule ships with a positive and a negative test; target code is never executed; the network is never required.

## Roadmap

| When | Milestone |
|---|---|
| By Dec 14, 2026 | **Checkpoint #1** — project proposal ([PROPOSAL.md](PROPOSAL.md)) |
| Dec 15–28, 2026 | Core scanner: discovery, parsers, rule engine; first ~10 migration rules verified against official docs; fixture corpus v1; terminal + JSON renderers; per-rule tests |
| By Jan 5, 2027 | **Checkpoint #2** — working prototype: dependency audit + readiness checker, HTML renderer, GitHub Action template, README + quickstart, real-repo case studies (**done early, Dec 17, 2026 — v0.2.0**) |
| Jan 6–11, 2027 | Hardening: extra rules from case-study findings, clean-install adoption test, full documentation, written pitch |
| By Jan 12, 2027 | **Final submission** — demo video + complete submission package |

## Hackathon context

bt-ready is an entry to the **2026 Bittensor Global Hackathon** on HackQuest, **Track 2: Developer Tools & Infrastructure**. Integration is at the SDK level: the rule catalogue is grounded in the official v11 migration documentation and verified against the installed SDK's own read/intent surface during development, and the scanner understands Bittensor-specific artefacts (subnet repo layout, neuron entrypoints, compute-requirement files, btcli usage in docs and scripts, SDK pins in project configuration).

## Licence

MIT — see [LICENSE](LICENSE).
