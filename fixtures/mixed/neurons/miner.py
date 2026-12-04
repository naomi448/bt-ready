"""Mostly-modern miner (fixture) with one legacy leftover: an old env var."""

import logging
import os

import bittensor as bt
from bittensor.wallet import Wallet

log = logging.getLogger("bittensor")

# Legacy leftover: this variable name is silently ignored by v11.
NETWORK = os.environ.get("BT_SUBTENSOR_NETWORK", "finney")


async def main() -> None:
    wallet = Wallet(name="coldkey", hotkey="miner1")
    async with bt.Subtensor() as client:
        mg = await client.subnets.metagraph(netuid=1)
        log.info("neurons: %s", len(mg.hotkeys))


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
