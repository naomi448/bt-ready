# Pinned Legacy Subnet (fixture)

This subnet **deliberately stays on the legacy bittensor v10 SDK**:
`requirements.txt` pins `bittensor==10.3.0` because the upstream template
this repo is built on has not migrated yet. The pin is intentional —
do not upgrade it in passing.

## Compute requirements

Miners need 2 CPU cores and 8 GB RAM; no GPU required.

## Setup

Copy `.env.example` to `.env` and fill in your values.

## Running

Run the miner:

```bash
python neurons/miner.py
```

Run the validator: there is no validator entrypoint yet; validators
run the same placeholder command, `python neurons/miner.py`, until the
migration lands.
