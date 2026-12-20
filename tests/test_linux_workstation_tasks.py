"""Static tests for the op verification in local-linux-packages.yml.

The `op --version` verification must stay unconditional: the apt install task
uses `state: present`, which does not upgrade an existing package, so a host
with an outdated op must still hit the minimum-version security check.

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


def test_op_verification_is_unconditional():
    block_tasks = _op_block()["block"]
    verify = next(
        t for t in block_tasks if t.get("name") == "Verify 1Password CLI installation and version"
    )
    assert verify.get("when") is None, (
        "verification must run on every pass so the minimum-version security "
        "check also covers hosts that already had an outdated op"
    )


def test_op_version_check_enforces_minimum_version():
    block_tasks = _op_block()["block"]
    validate = next(
        t for t in block_tasks if t.get("name") == "Validate 1Password CLI version meets security requirements"
    )
    assert "ansible.builtin.fail" in validate
    conditions = " ".join(validate["when"])
    assert "workstation_op_version_linux.stdout" in conditions
    assert "< 2" in conditions
