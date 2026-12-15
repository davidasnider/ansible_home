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
