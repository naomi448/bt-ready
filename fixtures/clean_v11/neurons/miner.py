"""Modern v11-style miner (fixture: current patterns only)."""

import logging

import bittensor as bt
from bittensor.wallet import Wallet

log = logging.getLogger("bittensor")


async def main() -> None:
    wallet = Wallet(name="coldkey", hotkey="miner1")
    async with bt.Subtensor() as client:
        mg = await client.subnets.metagraph(netuid=1)
        for n in mg:
            log.info("uid=%s incentive=%s stake=%s", n.uid, n.incentive, n.total_stake)
        balance = await client.balances.get(wallet.coldkey.ss58_address)
        log.info("balance: %s", balance)
        signed = bt.http_auth.sign(
            hotkey=wallet.hotkey, body=b"hello", receiver_hotkey_ss58="5F..."
        )
        log.info("signed request ready: %s", bool(signed))
        result = await client.execute(
            bt.ServeAxon(netuid=1, ip="203.0.113.10", port=8091), wallet
        )
        if not result.success:
            log.error("serve failed: %s", result.error.code)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
