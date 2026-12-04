"""Legacy v10-style validator helpers (fixture)."""

import asyncio

import bittensor as bt


async def main():
    subtensor = bt.AsyncSubtensor(network="finney")
    await subtensor.initialize()
    neurons = subtensor.neurons(netuid=1)
    print(len(neurons))


def make_mock():
    return bt.MockSubtensor()
