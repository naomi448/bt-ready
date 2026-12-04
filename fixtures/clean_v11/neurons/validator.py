"""Modern v11-style validator (fixture: current patterns only)."""

import logging

import bittensor as bt
from bittensor.wallet import Wallet

log = logging.getLogger("bittensor")


async def main() -> None:
    wallet = Wallet(name="coldkey", hotkey="vali1")
    async with bt.Subtensor() as client:
        weights = await client.weights.weights(netuid=1, mechid=0)
        log.info("weight entries: %s", len(weights))
        plan = await client.plan(bt.SetWeights(netuid=1, weights={0: 1.0}), wallet)
        log.info("planned fee: %s", plan.fee)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
