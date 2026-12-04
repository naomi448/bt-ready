"""Legacy v10-style miner (fixture: intentionally outdated patterns)."""

import bittensor as bt
from bittensor import Keypair
from bittensor.utils.weight_utils import process_weights_for_netuid


class LegacyMiner:
    def __init__(self):
        self.config = bt.Config()
        bt.logging.info("starting legacy miner")
        self.wallet = bt.Wallet(name="coldkey", hotkey="miner1")
        self.subtensor = bt.Subtensor(network="finney")
        self.keypair = Keypair.create_from_mnemonic("word " * 12)
        self.axon = bt.Axon(wallet=self.wallet, port=8091)
        self.dendrite = bt.Dendrite(wallet=self.wallet)

    def run(self):
        balance = self.subtensor.get_balance(self.wallet.coldkey.ss58_address)
        print("balance:", balance)
        metagraph = self.subtensor.metagraph(netuid=1)
        stakes = metagraph.S
        metagraph.sync()
        weights = process_weights_for_netuid(
            uids=metagraph.uids, weights=metagraph.W[0], netuid=1,
            subtensor=self.subtensor, metagraph=metagraph,
        )
        self.subtensor.set_weights(
            wallet=self.wallet, netuid=1, uids=[0], weights=[1.0],
        )
        self.subtensor.serve_axon(netuid=1, axon=self.axon)


class LegacySynapse(bt.Synapse):
    query: str = ""
