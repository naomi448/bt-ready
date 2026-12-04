# Clean v11 Subnet (fixture)

A subnet repository written against the current Bittensor v11 SDK.

## Compute requirements

See `min_compute.yml`. In short: 4 CPU cores, 16 GB RAM, and a GPU with
8 GB VRAM for miners; validators need no GPU.

## Setup

Copy `.env.example` to `.env` and fill in your values.

## Running

Run the miner:

```bash
python neurons/miner.py --netuid 1 -w coldkey -H miner1
```

Run the validator:

```bash
python neurons/validator.py --netuid 1 -w coldkey -H vali1
```

Check balances the v11 way:

```bash
btcli -w coldkey query balance --json
```
