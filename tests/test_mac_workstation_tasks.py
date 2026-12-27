"""Static tests for the gh verification guard in roles/workstation/tasks/local-mac.yml.

The bulk `community.general.homebrew` task already guarantees gh is present, so
the post-install `gh --version` verification only adds value right after a fresh
install. A cheap pre-install `which gh` check lets idempotent runs skip the
redundant verification subshell (same pattern as the Linux workstation tasks).

Run with: uv run pytest tests/test_mac_workstation_tasks.py
"""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = REPO_ROOT / "roles" / "workstation" / "tasks" / "local-mac.yml"


def _tasks():
    return yaml.safe_load(TASKS_FILE.read_text())


def test_gh_precheck_runs_before_homebrew_install():
    names = [t.get("name") for t in _tasks()]
    pre_idx = names.index("Check if gh is already installed")
    install_idx = names.index("Update Homebrew and install packages")
    assert pre_idx < install_idx, (
        "the `which gh` pre-check must run before the bulk homebrew install, "
        "otherwise a fresh install would look already-installed and skip verification"
    )


def test_gh_verification_is_guarded_by_precheck():
    tasks = _tasks()
    verify = next(
        t for t in tasks if t.get("name") == "Verify Homebrew packages installation"
    )
    assert verify.get("when") == "workstation_gh_check_mac.rc != 0", (
        "verification must be skipped when gh was already on PATH before install"
    )


def test_nut_package_joins_bulk_homebrew_install():
    """nut must ride along in the bulk homebrew task, not a second invocation.

    Each community.general.homebrew call pays full module overhead and spawns
    brew, so the NUT client package is appended to the bulk install list when
    workstation_nut_client_enabled is true instead of running as its own task.
    """
    tasks = _tasks()
    bulk = next(
        t for t in tasks if t.get("name") == "Update Homebrew and install packages"
    )
    name_template = bulk["community.general.homebrew"]["name"]
    assert "['nut']" in name_template, (
        "the NUT client package must be added to the bulk homebrew install list; "
        "a separate second community.general.homebrew task would pay full module "
        "overhead on every run where the NUT client is enabled"
    )
    # Pin the gating: nut must only appear inside a conditional keyed on
    # workstation_nut_client_enabled, not unconditionally in the base list.
    assert "['nut'] if workstation_nut_client_enabled" in name_template, (
        "the nut package must be gated on workstation_nut_client_enabled so it "
        "is only installed when the NUT client is enabled"
    )
    # Pin that no standalone homebrew task installs nut: the bulk task above
    # must be the only community.general.homebrew task mentioning nut.
    assert not any(
        t is not bulk
        and "nut" in str(t.get("community.general.homebrew", {}).get("name", ""))
        for t in tasks
    ), "nut must not have its own homebrew task"
