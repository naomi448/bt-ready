"""Modern v11-style validator (fixture)."""

import logging

import bittensor as bt
from bittensor.wallet import Wallet

log = logging.getLogger("bittensor")


async def main() -> None:
    wallet = Wallet(name="coldkey", hotkey="vali1")
    async with bt.Subtensor() as client:
        neurons = await client.neurons.all(1)
        log.info("neurons: %s", len(neurons))
