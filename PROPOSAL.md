# bt-ready — Checkpoint #1 Project Proposal

2026 Bittensor Global Hackathon — HackQuest
Track 2: Developer Tools & Infrastructure

## Project name
**bt-ready** — the SDK v11 readiness & migration scanner for Bittensor subnet repositories

## One-line description
Point bt-ready at any subnet repository and, in one offline command, learn whether that code can actually run on today's Bittensor — and exactly which lines to fix if it cannot.

## Problem statement
Bittensor v11 is a breaking release: one unified package replaces the separate v10 SDK and v9 CLI, legacy classes and patterns are removed or renamed, the metagraph changed shape, and CLI syntax changed. In the field this means:
- The official legacy subnet template is archived and states it does not work with current releases, yet it is still the starting point many newcomers clone first.
- Real subnet repositories still pin older SDK versions — some deliberately, many unknowingly — and pins often disagree between a repo's own files.
- The errors newcomers hit (missing imports, vanished attributes, unknown CLI commands) name no cause and no replacement, so diagnosis is hours of trial and error.
- AI coding assistants, which this hackathon actively encourages, were trained mostly on legacy-SDK patterns and routinely generate code against APIs that no longer exist.

Today no single command answers the first question every developer asks of a cloned subnet repo: *can this code run on current Bittensor, and if not, what exactly must change?*

## Proposed solution
bt-ready is an open-source Python CLI that statically scans a subnet repository — read-only, offline by default, no wallet, no TAO, no node, and it never modifies the target code.

```
bt-ready scan ./some-subnet-repo            # human report in the terminal
bt-ready scan ./some-subnet-repo --format json   # machine report for CI / AI agents
bt-ready scan ./some-subnet-repo --format html   # shareable static report
```

Three check groups:
1. **v11 migration rules.** AST and configuration analysis flags legacy v9/v10 patterns: removed networking and helper APIs, legacy metagraph access styles, legacy Subtensor usage, and legacy btcli commands in READMEs, scripts and Dockerfiles. Every finding gives file:line, why the pattern breaks on v11, and its official replacement. The rule catalogue is derived from — and cited against — Bittensor's official migration documentation, and verified against the installed SDK surface during the build. No rule is invented.
2. **Dependency & pin audit.** Parses pyproject.toml, requirements files and Dockerfiles for superseded packages, conflicting pins between files, unexplained pre-v11 pins, and unsupported Python ranges. Deliberate legacy pins and accidental ones are both reported factually, never silently passed.
3. **Repository readiness.** Checks the things that decide whether a newcomer can run the repo at all: miner/validator run instructions, declared compute requirements, example configuration, entrypoints that actually exist, and a licence. Findings are phrased as a fix checklist, not a bare score.

Output is a plain-language verdict — READY / READY-WITH-FIXES / LEGACY-PINNED / NOT-READY — with findings ordered by severity (blocker / warning / info), a JSON report, and an exit code so CI can fail on blockers. A ready-made GitHub Action template is included.

A bundled fixture corpus (small sample repos: legacy, clean-v11, mixed, and deliberately-legacy) doubles as the test suite and as a fully offline demo: judges can run everything with no network, wallet, or TAO.

## Target subnets
bt-ready is subnet-agnostic: its subject is any subnet's *repository*, not a single netuid. Validation during the hackathon:
- the bundled fixture corpus (four patterns above);
- read-only scans of real public subnet repositories, reported in aggregate in the documentation;
- one end-to-end case study: a real legacy repo is scanned, every finding is manually checked against the official migration guide, and per-rule accuracy is published.

## Technical approach & initial architecture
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
Design principles: the engine is pure and deterministic (same input, same output); every rule ships with a positive and a negative test; target code is never executed; the network is never required; bt-ready does not require the Bittensor SDK to be installed in order to scan — it reads code, it does not run it.

## Bittensor integration plan
Integration is at the SDK level, which is what Track 2 evaluates: the rule catalogue is grounded in the official v11 migration documentation and verified against the installed SDK's own read/intent surface during development; the scanner understands Bittensor-specific artefacts (subnet repo layout, neuron entrypoints, compute-requirement files, btcli usage in docs and scripts, SDK pins in project configuration).

## Team roles
Solo builder (Yan / listy): product direction, adoption testing (clean-machine install tests), final review, demo recording. Development is AI-assisted, which the hackathon explicitly encourages — the event page itself provides official AI coding prompts.

## Value proposition
- **Subnet developers** save hours of upgrade and first-run trial and error.
- **Subnet maintainers** get one command — and a CI check — to prove their repo is v11-ready for new contributors.
- **The ecosystem** gets a machine-checkable brake on stale example code, including AI-generated code: the JSON report is designed to be consumed by CI and by AI coding agents before code ever runs.

## Implementation plan
- **By Dec 14, 2026 — Checkpoint #1:** this proposal.
- **Dec 15–28:** core scanner — discovery, parsers, rule engine; first ~10 migration rules verified against official docs; fixture corpus v1; terminal + JSON renderers; per-rule tests.
- **Dec 29 – Jan 5, 2027 — Checkpoint #2 (working prototype):** dependency audit + readiness checker, HTML renderer, GitHub Action template, README + quickstart, first real-repo case study.
- **Jan 6–11:** hardening — extra rules from case-study findings, clean-install adoption test, full documentation, written pitch.
- **By Jan 12, 2027 (internal target Jan 11) — Final submission:** silent demo video (2–5 minutes, captioned) + complete submission package.

## Why this is not another gallery tool
The current Track 2 field clusters around live-chain work — monitoring/analytics dashboards, Yuma simulation and scoring harnesses, and weight-copying forensics — plus one per-UID earnings explainer (Yuma Replay). Nobody in the gallery scans the subnet *codebase itself*. bt-ready is the only entry aimed at the moment before anything runs: clone, scan, fix, then run.
