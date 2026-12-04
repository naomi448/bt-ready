"""Tests for the dependency audit (DEP001-DEP005) and readiness (RDY001-RDY007)."""

from bt_ready.deps import run_deps
from bt_ready.discovery import discover
from bt_ready.readiness import run_readiness
from conftest import rule_ids


def deps(make_repo, files):
    return run_deps(discover(make_repo(files)))


def ready(make_repo, files):
    return run_readiness(discover(make_repo(files)))


COMPLETE = {
    "README.md": (
        "# Subnet\n\n"
        "Compute requirements: 4 CPU cores, 16 GB RAM, GPU 8 GB VRAM.\n\n"
        "Run the miner: python neurons/miner.py --netuid 1\n\n"
        "Run the validator: python neurons/validator.py --netuid 1\n"
    ),
    "neurons/miner.py": "print('miner')\n",
    "neurons/validator.py": "print('validator')\n",
    ".env.example": "NETUID=1\n",
    "LICENSE": "MIT License\n",
}


# --- DEP001 superseded packages ---------------------------------------------
def test_dep001_positive(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor-cli==9.0.0\n"})
    assert "DEP001" in rule_ids(findings)


def test_dep001_negative(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor>=11,<12\n"})
    assert "DEP001" not in rule_ids(findings)


# --- DEP002 conflicting pins --------------------------------------------------
def test_dep002_positive(make_repo):
    findings = deps(make_repo, {
        "requirements.txt": "bittensor==10.3.0\n",
        "pyproject.toml": '[project]\nname="x"\nversion="0.1"\ndependencies=["bittensor==11.1.0"]\n',
    })
    assert "DEP002" in rule_ids(findings)


def test_dep002_negative(make_repo):
    findings = deps(make_repo, {
        "requirements.txt": "bittensor==11.1.0\n",
        "pyproject.toml": '[project]\nname="x"\nversion="0.1"\ndependencies=["bittensor==11.1.0"]\n',
    })
    assert "DEP002" not in rule_ids(findings)


# --- DEP003 pre-v11 pin, explained vs unexplained ------------------------------
def test_dep003_unexplained_is_warning(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor==10.3.0\n"})
    dep003 = [f for f in findings if f.rule_id == "DEP003"]
    assert dep003 and dep003[0].severity == "warning"


def test_dep003_explained_is_info(make_repo):
    findings = deps(make_repo, {
        "requirements.txt": "bittensor==10.3.0  # Deliberately pinned: stays on the legacy v10 SDK, do not upgrade.\n"
    })
    dep003 = [f for f in findings if f.rule_id == "DEP003"]
    assert dep003 and dep003[0].severity == "info"


def test_dep003_negative(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor>=11,<12\n"})
    assert "DEP003" not in rule_ids(findings)


# --- DEP004 python range --------------------------------------------------------
def test_dep004_positive(make_repo):
    findings = deps(make_repo, {
        "pyproject.toml": '[project]\nname="x"\nversion="0.1"\nrequires-python=">=3.8"\n'
    })
    assert "DEP004" in rule_ids(findings)


def test_dep004_negative(make_repo):
    findings = deps(make_repo, {
        "pyproject.toml": '[project]\nname="x"\nversion="0.1"\nrequires-python=">=3.10,<3.15"\n'
    })
    assert "DEP004" not in rule_ids(findings)


# --- DEP005 unpinned -------------------------------------------------------------
def test_dep005_positive(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor\n"})
    assert "DEP005" in rule_ids(findings)


def test_dep005_negative(make_repo):
    findings = deps(make_repo, {"requirements.txt": "bittensor>=11,<12\n"})
    assert "DEP005" not in rule_ids(findings)


# --- Readiness ---------------------------------------------------------------------
def test_rdy001_missing_readme(make_repo):
    findings = ready(make_repo, {"main.py": "print(1)\n"})
    assert "RDY001" in rule_ids(findings)


def test_rdy_complete_repo_is_clean(make_repo):
    findings = ready(make_repo, dict(COMPLETE))
    assert findings == []


def test_rdy002_003_missing_run_instructions(make_repo):
    files = dict(COMPLETE)
    files["README.md"] = "# Subnet\n\nCompute requirements: GPU 8 GB VRAM.\n"
    ids = rule_ids(ready(make_repo, files))
    assert "RDY002" in ids and "RDY003" in ids


def test_rdy004_missing_compute(make_repo):
    files = dict(COMPLETE)
    files["README.md"] = (
        "# Subnet\n\nRun the miner: python neurons/miner.py\n\n"
        "Run the validator: python neurons/validator.py\n"
    )
    assert "RDY004" in rule_ids(ready(make_repo, files))


def test_rdy005_missing_env_example(make_repo):
    files = dict(COMPLETE)
    del files[".env.example"]
    assert "RDY005" in rule_ids(ready(make_repo, files))


def test_rdy006_missing_entrypoint(make_repo):
    files = dict(COMPLETE)
    files["README.md"] = files["README.md"].replace(
        "neurons/validator.py", "neurons/ghost.py"
    )
    assert "RDY006" in rule_ids(ready(make_repo, files))


def test_rdy007_missing_license(make_repo):
    files = dict(COMPLETE)
    del files["LICENSE"]
    assert "RDY007" in rule_ids(ready(make_repo, files))
