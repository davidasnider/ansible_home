"""Static guard: every get_url task in the docker role must set a timeout.

ansible.builtin.get_url has no default socket timeout: without an explicit
`timeout:` a stalled connection to download.docker.com (or any on-path
interference) hangs the Raspberry Pi provisioning run forever, with no failure
path and no retry. The docker role is not covered by
tests/test_get_url_timeouts.py, which only walks the workstation tasks.

Run with: uv run pytest tests/ -k docker_get_url
"""

from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.unit]

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCKER_TASKS_FILE = REPO_ROOT / "roles" / "docker" / "tasks" / "main.yml"


def _walk_actions(nodes):
    """Yield (task_name, action_dict) for every task in a (possibly nested) list."""
    if nodes is None:
        return
    for node in nodes:
        if not isinstance(node, dict):
            continue
        # A task is any mapping that names an Ansible action (module keyword).
        if "name" in node and any(key for key in node if key not in ("name",)):
            action = {key: value for key, value in node.items() if key not in ("name",)}
            yield node["name"], action
        # Recurse into block/always/rescue and any task lists so nested tasks count.
        for section in ("block", "always", "rescue"):
            if isinstance(node.get(section), list):
                yield from _walk_actions(node[section])


def _get_url_tasks():
    """All (task_name, get_url parameters) pairs in the docker tasks file."""
    tasks = yaml.safe_load(DOCKER_TASKS_FILE.read_text())
    found = []
    for name, action in _walk_actions(tasks):
        if "ansible.builtin.get_url" in action:
            params = dict(action["ansible.builtin.get_url"])
            found.append((name, params))
    return found


def test_docker_tasks_contain_get_url_downloads():
    """Sanity: the guard must have something to check (no silent pass on an empty set)."""
    tasks = _get_url_tasks()
    assert len(tasks) >= 1, f"expected the Docker GPG key get_url to be present, found: {tasks}"


def test_every_docker_get_url_download_has_a_bounded_timeout():
    """A get_url without `timeout:` can hang the run forever; require a positive one."""
    offenders = []
    for name, params in _get_url_tasks():
        timeout = params.get("timeout")
        if not (isinstance(timeout, int) and not isinstance(timeout, bool) and timeout > 0):
            offenders.append(f"'{name}' (timeout={timeout!r})")
    assert not offenders, "get_url tasks without a positive timeout: " + "; ".join(offenders)
