# Mixed Subnet (fixture)

A subnet repository that mostly migrated to v11, with a few leftovers.

## Compute requirements

Miners need 4 CPU cores, 16 GB RAM and a GPU with 8 GB VRAM.

## Running

Run the miner:

```bash
python neurons/miner.py --netuid 1 -w coldkey -H miner1
```

Run the validator:

```bash
python neurons/validator.py --netuid 1 -w coldkey -H vali1
```

Old habits die hard — this command in our ops notes is outdated:

```bash
btcli wallet overview --wallet.name coldkey --json-output
```
