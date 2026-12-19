"""Static tests for the op verification guard in local-linux-packages.yml.

The apt install task already guarantees 1password-cli is present, so the
post-install `op --version` verification only adds value right after a fresh
install. A cheap pre-install `which op` check lets idempotent runs skip the
redundant verification subshell (same pattern as the gh/pulumi guards).

Run with: uv run pytest tests/test_linux_workstation_tasks.py
"""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = REPO_ROOT / "roles" / "workstation" / "tasks" / "local-linux-packages.yml"


def _blocks():
    for task in yaml.safe_load(TASKS_FILE.read_text()):
        yield task


def _op_block():
    return next(
        t for t in _blocks() if t.get("name") == "Download and install 1Password CLI"
    )


def test_op_precheck_runs_before_apt_install():
    block_tasks = _op_block()["block"]
    names = [t.get("name") for t in block_tasks]
    pre_idx = names.index("Check if op is already installed")
    install_idx = names.index("Install 1Password CLI and update cache")
    assert pre_idx < install_idx, (
        "the `which op` pre-check must run before the apt install task, "
        "otherwise a fresh install would look already-installed and skip verification"
    )


def test_op_verification_is_guarded_by_precheck():
    block_tasks = _op_block()["block"]
    verify = next(
        t for t in block_tasks if t.get("name") == "Verify 1Password CLI installation and version"
    )
    assert verify.get("when") == "workstation_op_check_linux.rc != 0", (
        "verification must be skipped when op was already on PATH before install"
    )


def test_op_precheck_is_safe_when_missing():
    block_tasks = _op_block()["block"]
    precheck = next(
        t for t in block_tasks if t.get("name") == "Check if op is already installed"
    )
    assert precheck["ansible.builtin.command"] == "which op"
    assert precheck.get("failed_when") is False, (
        "the pre-check must not fail the play when op is absent"
    )
    assert precheck.get("changed_when") is False, (
        "the pre-check must never report a change"
    )
