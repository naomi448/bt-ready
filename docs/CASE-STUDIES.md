# Case studies — bt-ready on real subnet repositories

Scanned 17 December 2026 with bt-ready 0.2.0, read-only, shallow clones.
Counts are **occurrences**, not distinct problems: a removed API used on
900 lines (typically `bt.logging`) produces 900 findings. That is
deliberate — every line is listed with its fix — but read the counts as
"lines to touch", not "separate bugs".

| Repository | Commit scanned | Verdict | Blockers | Warnings |
|---|---|---|---|---|
| [opentensor/bittensor-subnet-template](https://github.com/opentensor/bittensor-subnet-template) | `539b77c` (2026-07-10) | NOT-READY | 188 | 131 |
| [opentensor/prompting](https://github.com/opentensor/prompting) (Subnet 1) | `1ca51f6` (2026-12-11) | NOT-READY | 10 | 12 |
| [bitmind-ai/bitmind-subnet](https://github.com/bitmind-ai/bitmind-subnet) (Subnet 34) | `5fd9672` (2026-09-28) | NOT-READY | 1005 | 48 |

None of the three scans READY. That is the honest result, and it matches
the premise of the tool: real, actively-used subnet code still targets the
pre-v11 SDK surface, mostly through deliberate `bittensor==10.4.0` pins.

## 1. opentensor/bittensor-subnet-template — NOT-READY

The archived official template. Its own README says it does not work with
current releases; bt-ready shows exactly where. Findings include the
`docs/` tutorials and `tests/`, not only `neurons/`.

- `BT001 template/protocol.py:43` — `bt.Synapse`, removed networking stack
- `BT001 template/base/neuron.py:112` — `bt.Synapse` in the base neuron
- `BT004 template/utils/config.py:255` — SDK argparse machinery (`add_args`)
- `BT003` ×146 — `bt.logging` throughout; `BT010` ×130 — legacy btcli
  spellings in docs and scripts

## 2. opentensor/prompting (Subnet 1) — NOT-READY, but close

A modern, actively maintained repo (commit six days before the scan) that
pins `bittensor==10.4.0` in two `pyproject.toml` files (DEP003 warnings,
no in-repo explanation found). Only 10 blockers, all concentrated:

- `BT008 src/validator/src/validator/validator.py:7` — `bt.Keypair`
  top-level export (7 occurrences of BT008 in total)
- `DEP001 shared/common/pyproject.toml:16` — superseded `bittensor-wallet`
  package still required
- `BT006 src/validator/src/validator/validator.py:313` — legacy
  `set_weights(...)` transaction method
- `BT007 src/validator/src/validator/validator.py:40` — standalone
  `bt.Metagraph` construction

This scan also found a bt-ready false positive, now fixed: raw
substrate-interface calls (`substrate.get_block_hash(...)`,
`subtensor.substrate.compose_call(...)`) share names with removed v10 SDK
methods but bypass the SDK client. BT005/BT006 now skip receivers ending
in `.substrate`, with a regression test. Before the fix this repo reported
12 blockers; after, 10.

## 3. bitmind-ai/bitmind-subnet (Subnet 34) — NOT-READY

A large production subnet pinned to `bittensor==10.4.0` plus the
superseded `bittensor-cli==9.22.0` (DEP001, `pyproject.toml:17`). The
blocker count is dominated by `bt.logging` (BT003 ×924) — a mechanical,
search-and-replace class of fix, but every occurrence is a line that
breaks on v11.

- `BT001 neurons/base.py:94` — `bt.Axon.add_args(parser)`
- `BT004 neurons/base.py:124` — `Wallet(config=...)`
- `DEP005 Dockerfile` — `bittensor` required with no version constraint,
  disagreeing with the `==10.4.0` pin in `pyproject.toml`
- `RDY002`/`RDY003` — README gives no miner/validator run instructions

## Reproduce

```bash
git clone --depth 1 https://github.com/opentensor/bittensor-subnet-template
git clone --depth 1 https://github.com/opentensor/prompting
git clone --depth 1 https://github.com/bitmind-ai/bitmind-subnet

bt-ready scan ./bittensor-subnet-template          # NOT-READY, exit 1
bt-ready scan ./prompting --format json            # machine report
bt-ready scan ./bitmind-subnet --html-out report.html
```

Results will drift as these repositories change; the commits above are
the exact states scanned.
