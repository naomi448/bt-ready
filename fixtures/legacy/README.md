# Legacy Subnet (fixture)

An old subnet repository written against the v10 SDK and v9 CLI.

## Running

Run the miner:

```bash
python neurons/miner.py --netuid 1 --wallet.name coldkey --wallet.hotkey miner1
```

Run the validator:

```bash
python neurons/validator.py --netuid 1 --wallet.name coldkey --wallet.hotkey vali1
```

Check your wallet the old way:

```bash
btcli wallet overview --wallet.name coldkey --json-output
```
