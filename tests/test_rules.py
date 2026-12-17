"""One positive and one negative test per migration rule BT001-BT012."""

from bt_ready.discovery import discover
from bt_ready.rules import run_rules
from conftest import rule_ids


def scan(make_repo, files):
    return run_rules(discover(make_repo(files)))


def scan_py(make_repo, code):
    return scan(make_repo, {"main.py": code})


# BT001 - removed networking stack
def test_bt001_positive(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\naxon = bt.Axon(port=8091)\n")
    assert "BT001" in rule_ids(findings)


def test_bt001_negative(make_repo):
    code = (
        "import bittensor as bt\n"
        "sig = bt.http_auth.sign(hotkey=None, body=b'x', receiver_hotkey_ss58='5F')\n"
        "intent = bt.ServeAxon(netuid=1, ip='203.0.113.1', port=8091)\n"
    )
    assert "BT001" not in rule_ids(scan_py(make_repo, code))


# BT002 - AsyncSubtensor gone
def test_bt002_positive(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\ns = bt.AsyncSubtensor(network='finney')\n")
    assert "BT002" in rule_ids(findings)


def test_bt002_negative(make_repo):
    code = (
        "import bittensor as bt\n"
        "async def f():\n"
        "    async with bt.Subtensor() as client:\n"
        "        pass\n"
    )
    assert "BT002" not in rule_ids(scan_py(make_repo, code))


# BT003 - bt.logging gone
def test_bt003_positive(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\nbt.logging.info('hi')\n")
    assert "BT003" in rule_ids(findings)


def test_bt003_negative(make_repo):
    code = "import logging\nlog = logging.getLogger('bittensor')\nlog.info('hi')\n"
    assert "BT003" not in rule_ids(scan_py(make_repo, code))


# BT004 - bt.Config / argparse machinery gone
def test_bt004_positive(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\nc = bt.Config()\n")
    assert "BT004" in rule_ids(findings)


def test_bt004_negative(make_repo):
    code = (
        "import argparse\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--netuid', type=int)\n"
    )
    assert "BT004" not in rule_ids(scan_py(make_repo, code))


# BT005 - legacy read methods
def test_bt005_positive(make_repo):
    findings = scan_py(make_repo, "bal = subtensor.get_balance('5F...')\n")
    assert "BT005" in rule_ids(findings)


def test_bt005_negative(make_repo):
    code = (
        "async def f(client):\n"
        "    bal = await client.balances.get('5F...')\n"
        "    subs = await client.subnets.all()\n"
    )
    assert "BT005" not in rule_ids(scan_py(make_repo, code))


# BT006 - legacy transaction methods
def test_bt006_positive(make_repo):
    findings = scan_py(
        make_repo, "subtensor.set_weights(wallet=w, netuid=1, uids=[0], weights=[1.0])\n"
    )
    assert "BT006" in rule_ids(findings)


def test_bt006_negative(make_repo):
    code = (
        "import bittensor as bt\n"
        "async def f(client, wallet):\n"
        "    r = await client.execute(bt.SetWeights(netuid=1, weights={0: 1.0}), wallet)\n"
        "class V:\n"
        "    def set_weights(self):\n"
        "        return 1\n"
        "    def go(self):\n"
        "        return self.set_weights()\n"
    )
    assert "BT006" not in rule_ids(scan_py(make_repo, code))


# BT007 - metagraph parallel arrays / persistence
def test_bt007_positive(make_repo):
    code = (
        "mg = subtensor.metagraph(netuid=1)\n"
        "stakes = mg.S\n"
        "mg.sync()\n"
    )
    assert "BT007" in rule_ids(scan_py(make_repo, code))


def test_bt007_negative(make_repo):
    code = (
        "async def f(client):\n"
        "    mg = await client.subnets.metagraph(netuid=1)\n"
        "    stakes = [n.total_stake for n in mg]\n"
        "    keys = mg.hotkeys\n"
    )
    assert "BT007" not in rule_ids(scan_py(make_repo, code))


# BT008 - Keypair/Keyfile top-level, bittensor_wallet
def test_bt008_positive(make_repo):
    findings = scan_py(make_repo, "from bittensor import Keypair\n")
    assert "BT008" in rule_ids(findings)


def test_bt008_negative(make_repo):
    code = "from bittensor.wallet import Wallet\nw = Wallet(name='c', hotkey='h')\n"
    assert "BT008" not in rule_ids(scan_py(make_repo, code))


# BT009 - legacy env vars
def test_bt009_positive(make_repo):
    findings = scan_py(make_repo, "import os\nn = os.environ.get('BT_SUBTENSOR_NETWORK')\n")
    assert "BT009" in rule_ids(findings)


def test_bt009_negative(make_repo):
    findings = scan_py(make_repo, "import os\nn = os.environ.get('BT_NETWORK')\n")
    assert "BT009" not in rule_ids(findings)


# BT010 - legacy btcli flags/commands in docs
def test_bt010_positive(make_repo):
    findings = scan(make_repo, {"README.md": "Run: btcli wallet overview --wallet.name cold --json-output\n"})
    assert "BT010" in rule_ids(findings)


def test_bt010_negative(make_repo):
    findings = scan(make_repo, {"README.md": "Run: btcli -w cold query balance --json\n"})
    assert "BT010" not in rule_ids(findings)


# BT011 - weight_utils gone
def test_bt011_positive(make_repo):
    findings = scan_py(
        make_repo, "from bittensor.utils.weight_utils import process_weights_for_netuid\n"
    )
    assert "BT011" in rule_ids(findings)


def test_bt011_negative(make_repo):
    code = "import bittensor as bt\nintent = bt.SetWeights(netuid=1, weights={0: 0.5, 1: 0.5})\n"
    assert "BT011" not in rule_ids(scan_py(make_repo, code))


# BT012 - MockSubtensor / Subtensor(config=...)
def test_bt012_positive(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\ns = bt.MockSubtensor()\n")
    assert "BT012" in rule_ids(findings)


def test_bt012_negative(make_repo):
    findings = scan_py(make_repo, "import bittensor as bt\ns = bt.Subtensor()\n")
    assert "BT012" not in rule_ids(findings)


def test_bt005_bt006_skip_raw_substrate_receiver(make_repo):
    # Regression from the prompting (SN1) case study: raw substrate-interface
    # calls share names with removed v10 SDK methods but are not that API.
    findings = scan_py(make_repo, (
        "h = substrate.get_block_hash(10)\n"
        "c = subtensor.substrate.compose_call(call_module='Balances')\n"
        "b = subtensor.get_balance('addr')\n"
    ))
    bt005 = [f for f in findings if f.rule_id == "BT005"]
    bt006 = [f for f in findings if f.rule_id == "BT006"]
    assert bt006 == []
    assert len(bt005) == 1 and bt005[0].line == 3
