"""Migration rule engine (BT001-BT012).

Every rule is derived ONLY from Bittensor's official migration
documentation: "Migrating from v9/v10" (bittensor.com/docs/migration).
Each rule records its page section in ``doc_ref``. Patterns that could not
be verified from the official docs are NOT implemented; they are listed
in docs/RULES.md under "considered, unverified, excluded".
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

from .discovery import Repo, RepoFile
from .findings import BLOCKER, MIGRATION, WARNING, Finding
from .parsers import dotted_name, iter_calls, parse_python, root_and_attr

MIGRATION_PAGE = "bittensor.com/docs/migration"


@dataclass(frozen=True)
class RuleMeta:
    rule_id: str
    severity: str
    title: str
    why: str
    replacement: str
    doc_ref: str


def _meta(rule_id, severity, title, why, replacement, section):
    return RuleMeta(
        rule_id=rule_id,
        severity=severity,
        title=title,
        why=why,
        replacement=replacement,
        doc_ref=f"{MIGRATION_PAGE} - {section}",
    )


RULES: dict[str, RuleMeta] = {
    m.rule_id: m
    for m in [
        _meta(
            "BT001", BLOCKER,
            "Removed networking stack (Axon / Dendrite / Synapse / Tensor)",
            "Bittensor v11 contains no miner/validator networking stack: "
            "bt.Axon, bt.Dendrite, bt.Synapse, bt.StreamingSynapse, "
            "bt.SubnetsAPI and bt.Tensor do not exist, so any code using "
            "them fails at import/attribute time.",
            "Serve your own HTTP stack and use bt.http_auth.sign / "
            "bt.http_auth.verify for hotkey-signed requests; publish the "
            "endpoint on chain with bt.ServeAxon.",
            "'Networking stack' section (table: Old stack -> v11)",
        ),
        _meta(
            "BT002", BLOCKER,
            "bt.AsyncSubtensor is gone",
            "AsyncSubtensor was removed in v11; the single Subtensor "
            "client is blocking when used directly and async when awaited.",
            "Use `async with bt.Subtensor() as client:` instead of "
            "bt.AsyncSubtensor(...) / get_async_subtensor(...).",
            "'The three structural changes' / client mapping table",
        ),
        _meta(
            "BT003", BLOCKER,
            "bt.logging is gone",
            "bt.logging was removed in v11; the SDK logs under the "
            "'bittensor.*' namespace via the standard library and "
            "configures no handlers, so bt.logging calls raise "
            "AttributeError.",
            "Use the standard library: "
            "logging.getLogger('bittensor').setLevel(...).",
            "'Configuration & logging' section (BT_LOGGING_* table)",
        ),
        _meta(
            "BT004", BLOCKER,
            "bt.Config / SDK argparse machinery is gone",
            "The old argparse machinery - bt.Config, bt.config, "
            "Subtensor.add_args, Wallet.add_args and SDK parsing of "
            "--subtensor.network / --wallet.name style flags - is gone "
            "entirely; the SDK reads nothing from sys.argv.",
            "Parse arguments in your own script (e.g. argparse) and pass "
            "values to the client/wallet constructors directly.",
            "'Configuration & logging' section (argparse paragraph)",
        ),
        _meta(
            "BT005", BLOCKER,
            "Legacy Subtensor read methods (~165-method API)",
            "The v10 Subtensor class and its ~165 methods are gone; "
            "reads moved to typed namespaces on the client, so calls "
            "like subtensor.get_balance(...) no longer exist.",
            "Use typed namespace reads, e.g. client.balances.get(...), "
            "client.subnets.all(), client.staking.get(...), "
            "client.neurons.all(...).",
            "'Reads' mapping tables (balances / staking / subnets / neurons)",
        ),
        _meta(
            "BT006", BLOCKER,
            "Legacy Subtensor transaction methods",
            "Every v10 transaction method was replaced by an intent "
            "dataclass executed through one plan/execute pipeline; the "
            "old methods (add_stake, set_weights, burned_register, ...) "
            "no longer exist on the client.",
            "Build an intent, e.g. bt.AddStake(...), bt.SetWeights(...), "
            "bt.BurnedRegister(...), and run client.execute(intent, wallet) "
            "(preview with client.plan(intent, wallet)).",
            "'Transactions are intents' / intent mapping table",
        ),
        _meta(
            "BT007", BLOCKER,
            "Legacy metagraph parallel arrays / sync / save / load",
            "The v10 metagraph was an object of parallel NumPy arrays "
            "(S, W, B, I, ...) with sync(), save() and load(). The v11 "
            "metagraph is a plain typed object of per-neuron records "
            "with no matrices and no persistence helpers; "
            "bt.Metagraph(...) standalone construction is also gone.",
            "Iterate per-neuron records (n.incentive, n.total_stake, "
            "n.axon); get weights via client.weights.weights(...); "
            "refetch with client.subnets.metagraph(netuid, block=...); "
            "persist mg.raw yourself if needed.",
            "'Metagraph' section (old metagraph usage -> v11 table)",
        ),
        _meta(
            "BT008", BLOCKER,
            "bt.Keypair / bt.Keyfile top-level exports and bittensor_wallet imports",
            "bt.Keypair and bt.Keyfile are no longer top-level exports, "
            "and the separate bittensor_wallet package is superseded by "
            "the unified bittensor package.",
            "Use bittensor.wallet.Wallet (keypairs come from the "
            "wallet) and bittensor.keyfiles.Keyfile where needed; "
            "remove bittensor_wallet from requirements.",
            "'Wallets' section; overview table (Wallet row)",
        ),
        _meta(
            "BT009", WARNING,
            "Legacy BT_* / BTCLI_* environment variables",
            "v11 renamed or removed the old environment variables "
            "(BT_SUBTENSOR_NETWORK, BT_WALLET_NAME, BT_LOGGING_*, "
            "BT_AXON_*, BTCLI_CONFIG_PATH, ...). The old names are "
            "silently ignored, so configuration quietly stops applying.",
            "Rename per the official table: BT_SUBTENSOR_NETWORK -> "
            "BT_NETWORK, BT_WALLET_NAME -> BT_WALLET, "
            "BTCLI_CONFIG_PATH -> BTCLI_CONFIG; drop BT_LOGGING_* / "
            "BT_AXON_* (gone).",
            "'Environment variables' mapping table",
        ),
        _meta(
            "BT010", WARNING,
            "Legacy btcli flags and moved/removed commands in docs & scripts",
            "v11 btcli renamed global flags (--wallet.name -> -w, "
            "--json-output -> --json, --no-prompt -> --yes, "
            "--mev-protection -> --mev-shield), moved some command "
            "groups (subnets start/set-identity/mechanisms -> sudo ...) "
            "and removed others (view dashboard, liquidity ...). "
            "Scripts and docs using the old spellings fail when followed.",
            "Use the v11 spellings: btcli -w NAME --json --yes; "
            "btcli sudo start / sudo set-identity; reads via "
            "btcli query <name>, mutations via btcli tx <name>.",
            "'CLI' section (flag table and command mapping table)",
        ),
        _meta(
            "BT011", BLOCKER,
            "bittensor.utils.weight_utils is gone",
            "bittensor.utils.weight_utils (process_weights_for_netuid, "
            "convert_weights_and_uids_for_emit, ...) was removed and is "
            "unnecessary in v11, so importing it fails.",
            "Pass floats or a {uid: weight} dict straight to "
            "bt.SetWeights; clipping, normalisation and u16 "
            "quantisation happen internally.",
            "'Units: Weights' section",
        ),
        _meta(
            "BT012", BLOCKER,
            "MockSubtensor / Subtensor(config=...) / Subtensor(mock=...)",
            "Subtensor(config=config) and Subtensor(..., mock=True) / "
            "MockSubtensor are gone in v11; the client takes its "
            "arguments directly.",
            "Pass arguments directly to bt.Subtensor(...); test "
            "against a local node instead of MockSubtensor.",
            "Client mapping table (Subtensor rows)",
        ),
    ]
}


def _finding(meta: RuleMeta, f: RepoFile, line: int, detail: str) -> Finding:
    return Finding(
        rule_id=meta.rule_id,
        severity=meta.severity,
        category=MIGRATION,
        path=f.relpath,
        line=line,
        message=f"{meta.title}: {detail}",
        why=meta.why,
        replacement=meta.replacement,
        doc_ref=meta.doc_ref,
    )


# ---------------------------------------------------------------------------
# Pattern sets (all verified against the migration page)
# ---------------------------------------------------------------------------

NETWORKING_NAMES = {"Axon", "Dendrite", "Synapse", "StreamingSynapse", "SubnetsAPI", "Tensor"}

LEGACY_READ_METHODS = {
    "get_balance", "get_balances", "get_existential_deposit",
    "get_stake", "get_stake_info_for_coldkey", "get_stake_info_for_coldkeys",
    "get_stake_for_coldkey_and_hotkey", "get_staking_hotkeys", "get_auto_stakes",
    "all_subnets", "get_all_subnets_info", "get_subnet_info", "subnet",
    "get_all_subnets_netuid", "get_total_subnets", "subnet_exists",
    "get_subnet_burn_cost", "get_subnet_price", "get_subnet_prices",
    "get_subnet_hyperparameters", "commit_reveal_enabled",
    "neurons", "neurons_lite", "neuron_for_uid",
    "get_uid_for_hotkey_on_subnet", "is_hotkey_registered",
    "is_hotkey_registered_on_subnet", "is_hotkey_registered_any",
    "get_netuids_for_hotkey", "get_hotkey_owner", "does_hotkey_exist",
    "get_owned_hotkeys", "get_delegates", "get_delegate_by_hotkey",
    "is_hotkey_delegate", "get_delegate_take", "get_delegated",
    "get_current_block", "get_block_info", "get_block_hash", "get_timestamp",
    "query_subtensor", "query_module", "query_map", "query_map_subtensor",
    "query_constant", "query_runtime_api", "state_call",
}

LEGACY_TX_METHODS = {
    "add_stake", "add_stake_multiple", "unstake", "unstake_all",
    "unstake_multiple", "move_stake", "swap_stake", "transfer_stake",
    "set_auto_stake", "burned_register", "register_subnet", "root_register",
    "start_call", "serve_axon", "set_weights", "commit_weights",
    "reveal_weights", "set_delegate_take", "set_children",
    "set_subnet_identity", "claim_root", "set_root_claim_type",
    "add_liquidity", "modify_liquidity", "remove_liquidity",
    "mev_submit_encrypted", "compose_call", "sign_and_send_extrinsic",
}

LEGACY_ENV_VARS = [
    "BT_SUBTENSOR_NETWORK",
    "BT_SUBTENSOR_CHAIN_ENDPOINT",
    "BT_WALLET_NAME",
    "BT_NO_PARSE_CLI_ARGS",
    "BTCLI_CONFIG_PATH",
]
LEGACY_ENV_PREFIXES = ("BT_LOGGING_", "BT_AXON_", "BT_PRIORITY_")
LEGACY_ENV_EXACT_EXTRA = {"BT_MEV_PROTECTION"}

LEGACY_CLI_TOKENS = [
    "--wallet.name", "--wallet-name", "--wallet.hotkey",
    "--subtensor.network", "--subtensor.chain_endpoint",
    "--json-output", "--json-out", "--no-prompt", "--mev-protection",
    "--proxy ",  # v9 --proxy NAME -> --proxy-for NAME (trailing space avoids --proxy-for)
]
LEGACY_CLI_COMMANDS = [
    "btcli subnets start",
    "btcli subnets set-identity",
    "btcli subnets get-identity",
    "btcli subnets set-symbol",
    "btcli subnets mechanisms",
    "btcli view dashboard",
    "btcli liquidity",
    "btcli sudo senate",
    "btcli deriv",
]

METAGRAPH_ARRAY_ATTRS = {"S", "W", "B", "I", "D", "C"}
METAGRAPH_METHODS = {"sync", "save", "load"}


# ---------------------------------------------------------------------------
# Python (AST) rules
# ---------------------------------------------------------------------------

def _bt_aliases(tree: ast.Module) -> set[str]:
    """Names bound to the bittensor package (e.g. {'bt', 'bittensor'})."""
    aliases = {"bt", "bittensor"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "bittensor" or a.name.startswith("bittensor."):
                    aliases.add(a.asname or a.name.split(".")[0])
    return aliases


def _check_python_file(f: RepoFile, text: str) -> list[Finding]:
    tree = parse_python(text)
    if tree is None:
        return []
    out: list[Finding] = []
    aliases = _bt_aliases(tree)

    # --- import-level checks -------------------------------------------------
    imported_names: list[tuple[str, int]] = []  # (dotted, line)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                imported_names.append((a.name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for a in node.names:
                imported_names.append((f"{mod}.{a.name}" if mod else a.name, node.lineno))

    for dotted, line in imported_names:
        parts = dotted.split(".")
        if parts[0] == "bittensor_wallet":
            out.append(_finding(RULES["BT008"], f, line,
                                f"import of superseded package '{dotted}'"))
        if dotted == "bittensor.utils.weight_utils" or dotted.startswith(
            "bittensor.utils.weight_utils"
        ) or (parts[-1] == "weight_utils" and "bittensor" in parts):
            out.append(_finding(RULES["BT011"], f, line,
                                f"import of '{dotted}'"))
        if parts[0] == "bittensor" and len(parts) > 1 and parts[1] == "core" and "extrinsics" in parts:
            out.append(_finding(RULES["BT006"], f, line,
                                f"import of removed module '{dotted}' "
                                "(bittensor.core.extrinsics.* functions are gone)"))

    from_bittensor: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "") == "bittensor":
            for a in node.names:
                from_bittensor.append((a.name, node.lineno))
    for name, line in sorted(from_bittensor):
        if name in NETWORKING_NAMES:
            out.append(_finding(RULES["BT001"], f, line,
                                f"'from bittensor import {name}'"))
        if name == "AsyncSubtensor":
            out.append(_finding(RULES["BT002"], f, line,
                                "'from bittensor import AsyncSubtensor'"))
        if name in {"Keypair", "Keyfile"}:
            out.append(_finding(RULES["BT008"], f, line,
                                f"'from bittensor import {name}' (no longer a top-level export)"))
        if name == "Metagraph":
            out.append(_finding(RULES["BT007"], f, line,
                                "'from bittensor import Metagraph' (metagraph is always fetched through a client)"))
        if name == "MockSubtensor":
            out.append(_finding(RULES["BT012"], f, line,
                                "'from bittensor import MockSubtensor'"))

    # --- attribute usage ------------------------------------------------------
    # variables assigned from a metagraph fetch / bt.Metagraph(...)
    mg_vars: set[str] = set()
    for node in ast.walk(tree):
        value = node.value if isinstance(node, ast.Assign) else None
        if isinstance(value, ast.Await):
            value = value.value
        if isinstance(node, ast.Assign) and isinstance(value, ast.Call):
            call = value
            _, attr = root_and_attr(call.func) if isinstance(call.func, ast.Attribute) else (None, None)
            dn = dotted_name(call.func) or ""
            if attr == "metagraph" or dn.split(".")[-1] == "Metagraph":
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        mg_vars.add(t.id)

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            root, attr = root_and_attr(node)
            dn = dotted_name(node)
            if root in aliases and attr in NETWORKING_NAMES:
                out.append(_finding(RULES["BT001"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr == "AsyncSubtensor":
                out.append(_finding(RULES["BT002"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr == "logging":
                out.append(_finding(RULES["BT003"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr in {"Config", "config"}:
                out.append(_finding(RULES["BT004"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr in {"Keypair", "Keyfile"}:
                out.append(_finding(RULES["BT008"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr == "MockSubtensor":
                out.append(_finding(RULES["BT012"], f, node.lineno, f"'{dn}'"))
            elif root in aliases and attr == "Metagraph":
                out.append(_finding(RULES["BT007"], f, node.lineno,
                                    f"'{dn}' (standalone Metagraph construction)"))
            # metagraph parallel arrays / persistence on tracked variables
            if root in mg_vars and attr in METAGRAPH_ARRAY_ATTRS:
                out.append(_finding(RULES["BT007"], f, node.lineno,
                                    f"'{root}.{attr}' (parallel array access)"))

    # --- call-level checks ----------------------------------------------------
    for call in iter_calls(tree):
        func = call.func
        if isinstance(func, ast.Attribute):
            root, attr = root_and_attr(func)
            # A method defined/called directly on `self` (e.g. a validator's
            # own set_weights) is the repo's own code, not the SDK client.
            direct_self = isinstance(func.value, ast.Name) and func.value.id == "self"
            # Raw substrate-interface access (substrate.get_block_hash(...),
            # subtensor.substrate.compose_call(...)) bypasses the SDK client
            # entirely; its method names collide with legacy SDK names but
            # are not the removed v10 API. Found via the prompting (SN1)
            # case study, Dec 2026.
            receiver = dotted_name(func.value) or ""
            raw_substrate = receiver.split(".")[-1] == "substrate"
            if attr in LEGACY_READ_METHODS and not direct_self and not raw_substrate:
                out.append(_finding(RULES["BT005"], f, call.lineno,
                                    f"call to legacy read method '{attr}(...)'"))
            if attr in LEGACY_TX_METHODS and not direct_self and not raw_substrate:
                out.append(_finding(RULES["BT006"], f, call.lineno,
                                    f"call to legacy transaction method '{attr}(...)'"))
            if root in mg_vars and attr in METAGRAPH_METHODS:
                out.append(_finding(RULES["BT007"], f, call.lineno,
                                    f"'{root}.{attr}(...)' on a metagraph object"))
            if attr == "add_args":
                out.append(_finding(RULES["BT004"], f, call.lineno,
                                    "call to 'add_args(...)' (SDK argparse plumbing)"))
            # Subtensor(config=...) / Subtensor(mock=...)
            if attr in {"Subtensor", "Wallet"}:
                for kw in call.keywords:
                    if kw.arg in {"config", "mock"}:
                        out.append(_finding(RULES["BT012"] if attr == "Subtensor" else RULES["BT004"],
                                            f, call.lineno,
                                            f"'{attr}(... {kw.arg}=...)'"))
        elif isinstance(func, ast.Name):
            if func.id == "MockSubtensor":
                out.append(_finding(RULES["BT012"], f, call.lineno, "'MockSubtensor(...)'"))
            if func.id == "get_async_subtensor":
                out.append(_finding(RULES["BT002"], f, call.lineno, "'get_async_subtensor(...)'"))

    # --- env vars in string literals -------------------------------------------
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for var in _env_vars_in(node.value):
                out.append(_finding(RULES["BT009"], f, node.lineno,
                                    f"reference to legacy environment variable '{var}'"))
    return out


def _env_vars_in(text: str) -> list[str]:
    found: list[str] = []
    for var in LEGACY_ENV_VARS:
        if var in text:
            found.append(var)
    for prefix in LEGACY_ENV_PREFIXES:
        m = re.search(re.escape(prefix) + r"[A-Z_]+", text)
        if m:
            found.append(m.group(0))
    for var in LEGACY_ENV_EXACT_EXTRA:
        if var in text:
            found.append(var)
    return found


# ---------------------------------------------------------------------------
# Text (docs & scripts) rules
# ---------------------------------------------------------------------------

def _check_text_file(f: RepoFile, text: str) -> list[Finding]:
    out: list[Finding] = []
    if f.relpath.endswith(".py"):
        return out  # python handled by AST rules (incl. env vars)
    for lineno, line in enumerate(text.splitlines(), start=1):
        matched: list[str] = []
        for token in sorted(LEGACY_CLI_TOKENS, key=len, reverse=True):
            # avoid double-reporting: '--json-out' is a prefix of '--json-output'
            if token in line and not any(token in m for m in matched):
                matched.append(token)
                out.append(_finding(RULES["BT010"], f, lineno,
                                    f"legacy btcli flag '{token.strip()}'"))
        for cmd in LEGACY_CLI_COMMANDS:
            if cmd in line:
                out.append(_finding(RULES["BT010"], f, lineno,
                                    f"legacy btcli command '{cmd}'"))
        for var in _env_vars_in(line):
            out.append(_finding(RULES["BT009"], f, lineno,
                                f"reference to legacy environment variable '{var}'"))
    return out


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_rules(repo: Repo) -> list[Finding]:
    out: list[Finding] = []
    for f in repo.python_files:
        out.extend(_check_python_file(f, f.read_text()))
    for f in repo.text_files:
        out.extend(_check_text_file(f, f.read_text()))
    # de-duplicate exact repeats (same rule/file/line/message)
    seen: set[tuple] = set()
    unique: list[Finding] = []
    for fd in out:
        key = (fd.rule_id, fd.path, fd.line, fd.message)
        if key not in seen:
            seen.add(key)
            unique.append(fd)
    return unique
