# bt-ready — rule catalogue & verdict logic

Every migration rule below is derived **only** from Bittensor's official
migration documentation, the page **"Migrating from v9/v10"**
(`bittensor.com/docs/migration`), read in full on 2026-12-04. Each rule
records the page section it comes from. Patterns that could not be
verified from the official docs are **not implemented** — they are
listed at the bottom under "Considered, unverified, excluded".

Severities: `blocker` (the code/config cannot work on v11), `warning`
(silently wrong or broken when followed), `info` (factual, no action
required).

## Migration rules (BT001–BT012)

| ID | Severity | Pattern detected | Why it breaks on v11 | Official replacement | Doc reference |
|---|---|---|---|---|---|
| BT001 | blocker | `bt.Axon`, `bt.Dendrite`, `bt.Synapse`, `bt.StreamingSynapse`, `bt.SubnetsAPI`, `bt.Tensor` (attribute use or `from bittensor import ...`) | v11 contains no miner/validator networking stack; these names do not exist | Own HTTP stack + `bt.http_auth.sign`/`verify`; publish endpoint with `bt.ServeAxon` | Migration — "Networking stack" section |
| BT002 | blocker | `bt.AsyncSubtensor`, `from bittensor import AsyncSubtensor`, `get_async_subtensor(...)` | AsyncSubtensor is gone; one client is blocking directly and async when awaited | `async with bt.Subtensor() as client:` | Migration — "The three structural changes" / client mapping table |
| BT003 | blocker | `bt.logging` | `bt.logging` removed; SDK logs under `bittensor.*` via stdlib logging | `logging.getLogger("bittensor")` | Migration — "Configuration & logging" (BT_LOGGING_* rows) |
| BT004 | blocker | `bt.Config`, `bt.config`, any `.add_args(...)` call, `Wallet(config=...)` | The SDK argparse machinery (`bt.Config`, `Subtensor.add_args`, `Wallet.add_args`, SDK parsing of CLI-style flags) is gone entirely; the SDK reads nothing from `sys.argv` | Parse args in your own script; pass values to constructors directly | Migration — "Configuration & logging" (argparse paragraph) |
| BT005 | blocker | Calls to v10 read methods (`get_balance`, `get_stake`, `all_subnets`, `neurons`, `query_subtensor`, `get_current_block`, `get_subnet_hyperparameters`, ~50 names from the official tables) on any object | The ~165-method v10 `Subtensor` API is gone; reads live on typed namespaces | `client.balances.get(...)`, `client.subnets.all()`, `client.staking.get(...)`, `client.neurons.all(...)`, generic `client.query(...)` | Migration — "Reads" mapping tables |
| BT006 | blocker | Calls to v10 transaction methods (`add_stake`, `unstake`, `set_weights`, `burned_register`, `serve_axon`, `commit_weights`, ...), imports from `bittensor.core.extrinsics` | Transactions are now intent dataclasses run through one plan/execute pipeline; the old methods do not exist | `bt.AddStake(...)`, `bt.SetWeights(...)`, `bt.BurnedRegister(...)` + `client.execute(intent, wallet)` (preview: `client.plan`) | Migration — "Transactions are intents" / intent mapping table |
| BT007 | blocker | On a variable assigned from a `*.metagraph(...)` call: parallel-array attributes `.S/.W/.B/.I/.D/.C` and `.sync()/.save()/.load()` calls; also `bt.Metagraph(...)` / `from bittensor import Metagraph` | The v11 metagraph is a plain typed object of per-neuron records — no matrices, no sync/save/load; it is always fetched through a client | Iterate records (`n.incentive`, `n.total_stake`, `n.axon`); `client.weights.weights(...)`; refetch via `client.subnets.metagraph(netuid, block=...)`; persist `mg.raw` yourself | Migration — "Metagraph" section |
| BT008 | blocker | `bt.Keypair`, `bt.Keyfile`, `from bittensor import Keypair/Keyfile`, `import bittensor_wallet` | Keypair/Keyfile are no longer top-level exports; the separate `bittensor_wallet` package is superseded | `bittensor.wallet.Wallet`; `bittensor.keyfiles.Keyfile` | Migration — "Wallets" section; overview table (Wallet row) |
| BT009 | warning | Legacy env vars in code strings / docs / scripts: `BT_SUBTENSOR_NETWORK`, `BT_SUBTENSOR_CHAIN_ENDPOINT`, `BT_WALLET_NAME`, `BT_NO_PARSE_CLI_ARGS`, `BTCLI_CONFIG_PATH`, `BT_LOGGING_*`, `BT_AXON_*`, `BT_PRIORITY_*`, `BT_MEV_PROTECTION` | Old names were renamed or removed in v11 and are silently ignored — configuration quietly stops applying | `BT_NETWORK`, `BT_WALLET`, `BTCLI_CONFIG`; drop the removed ones | Migration — "Environment variables" mapping table |
| BT010 | warning | Legacy btcli surface in docs & scripts (`.md/.sh/.txt/Dockerfile/...`): flags `--wallet.name`, `--wallet.hotkey`, `--subtensor.network`, `--json-output`, `--no-prompt`, `--mev-protection`, `--proxy `; commands `btcli subnets start`, `btcli subnets set-identity`, `btcli subnets mechanisms`, `btcli view dashboard`, `btcli liquidity`, `btcli sudo senate`, `btcli deriv` | v11 btcli renamed the flags, moved those command groups (to `sudo ...`), or removed the commands; scripts/docs using old spellings fail when followed | `-w/--wallet`, `--json`, `--yes`, `--mev-shield`, `--proxy-for`; `btcli sudo start`, `btcli query <name>`, `btcli tx <name>` | Migration — "CLI" section (flag table + command mapping table) |
| BT011 | blocker | Import of `bittensor.utils.weight_utils` (incl. `process_weights_for_netuid`, `convert_weights_and_uids_for_emit`) | The module is gone and unnecessary in v11; importing it fails | Pass floats or a `{uid: weight}` dict to `bt.SetWeights`; normalisation is internal | Migration — "Units: Weights" section |
| BT012 | blocker | `MockSubtensor` (name, attribute, or from-import), `Subtensor(config=...)`, `Subtensor(mock=...)` | `Subtensor(config=...)`, `mock=True` and `MockSubtensor` are gone; the client takes arguments directly | Pass arguments directly to `bt.Subtensor(...)`; test against a local node | Migration — client mapping table (Subtensor rows) |

Notes on precision:

- BT005/BT006 match method calls by name on any receiver **except**
  direct `self.` calls, so a validator's own `self.set_weights()`
  method is not mistaken for the SDK client.
- BT007 only fires on variables actually assigned from a
  `metagraph(...)` call (awaited or not), so single-letter attributes
  on unrelated objects are not flagged.

## Dependency audit (DEP001–DEP005)

Doc basis: migration page overview table (package rows) and the
"Pinned requirements" note; Python range from the same page
("Python 3.10–3.14").

| ID | Severity | Check |
|---|---|---|
| DEP001 | blocker | Superseded packages `bittensor-cli` / `bittensor-wallet` still required in pyproject.toml / requirements*.txt / Dockerfile |
| DEP002 | blocker | Conflicting bittensor pins between files (two different exact versions, or an exact pre-v11 pin in one file and a v11+ requirement in another) |
| DEP003 | warning → info | Pre-v11 bittensor pin (`==10.x`, `<11`, `~=10`, ...). **Info** ("deliberate") when an explanation is present: the requirement's inline comment, a comment in the same file, or the README stating the pin is deliberate/legacy. Otherwise **warning** (the migration docs warn this fails silently) |
| DEP004 | warning | `requires-python` outside the Python 3.10–3.14 range v11 supports |
| DEP005 | warning | `bittensor` required with no version constraint at all |

## Readiness checks (RDY001–RDY007)

All warnings, phrased as a fix checklist:

| ID | Check |
|---|---|
| RDY001 | No README at the repository root |
| RDY002 | README gives no miner run instructions |
| RDY003 | README gives no validator run instructions |
| RDY004 | No compute requirements (no `min_compute*.yml` file and no hardware/compute mention in the README) |
| RDY005 | No example env/config file (`.env.example`, `config.example.*`, ...) |
| RDY006 | README references an entrypoint (`neurons/...py`, `scripts/...py`, ...) that does not exist in the repo |
| RDY007 | No LICENSE file |

## Verdict logic

```
if any blocker finding:                       NOT-READY
elif a deliberate pre-v11 pin was detected
     (DEP003 at info severity):               LEGACY-PINNED
elif any warning finding:                     READY-WITH-FIXES
else:                                         READY
```

Exit code: **1 if any blocker finding exists, otherwise 0** — so CI
fails on blockers only; READY, READY-WITH-FIXES and LEGACY-PINNED all
exit 0.

## Considered, unverified, excluded

The following patterns were considered but **not implemented**, because
the official migration documentation (as read on 2026-12-04) does not
state them plainly enough to scan for honestly:

1. **`bt.Wallet(...)` as a top-level export.** The migration page shows
   v10 code using `bt.Wallet(...)` and v11 code using
   `from bittensor.wallet import Wallet`, and states that
   `bt.Wallet(config=...)` and `Wallet.add_args` are gone (covered by
   BT004/BT012) — but it never states the plain `bt.Wallet` export
   itself was removed. Excluded as a standalone rule.
2. **`Balance` semantics** (`.tao` on an alpha balance raising,
   cross-unit arithmetic raising `UnitMismatchError`). Real v11
   changes, but which values are alpha-denominated cannot be determined
   by static scanning. Excluded.
3. **`get_proxy_filter` → `get_proxy_filters`** and other raw runtime
   API renames. Runtime-API surface, not statically attributable to the
   SDK in repo code. Excluded.
4. **`ExtrinsicResponse` attribute renames** (`.extrinsic_fee`,
   `.extrinsic_receipt`). Attribute names are too generic to attribute
   to an extrinsic result object statically. Excluded.
5. **Removed chain features called via raw extrinsics** (liquidity,
   senate, derivs). Only their CLI spellings are scanned (BT010);
   raw-call detection is not reliable statically. Excluded beyond BT010.

## Known limitations (from real-repo case studies, 2026-12-17)

See [CASE-STUDIES.md](CASE-STUDIES.md). Two honest caveats:

1. **Counts are occurrences.** A removed API used on 900 lines produces
   900 findings (bitmind-subnet: BT003 `bt.logging` ×924). Every line is
   listed with its fix, but read counts as "lines to touch".
2. **BT005/BT006 match method names**, so a non-SDK object with a
   same-named method can be flagged. Two receiver classes are exempt:
   direct `self.` calls (the repo's own methods) and raw
   substrate-interface access (`substrate.…`, `subtensor.substrate.…`),
   which bypasses the SDK client — the latter exemption was added after
   the prompting (SN1) scan flagged `substrate.get_block_hash(...)` and
   `subtensor.substrate.compose_call(...)`.
