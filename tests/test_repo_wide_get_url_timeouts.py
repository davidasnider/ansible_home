"""Static guard: every ansible.builtin.get_url in the repo must set a positive timeout.

ansible.builtin.get_url has a 10-second default *socket* (idle) timeout, so this
guard makes that bound explicit on every fetch and keeps it positive. A socket
timeout is an idle window between reads, not a total-transfer cap: it bounds silent
connections but cannot bound slow trickle transfers.

tests/test_get_url_timeouts.py only scans the three workstation task files; this
guard walks every role tasks file and playbook, so a get_url added anywhere else
(e.g. roles/docker/tasks/main.yml) is covered too.

Run with: uv run pytest tests/ -k repo_wide_get_url_timeouts
"""

from pathlib import Path

import pytest
import yaml

pytestmark = [pytest.mark.unit]

REPO_ROOT = Path(__file__).resolve().parent.parent

# Every spelling of the module that Ansible accepts for get_url.
GET_URL_KEYS = ("ansible.builtin.get_url", "ansible.legacy.get_url", "get_url")


def _task_lists():
    """Yield (path, list-of-task-dicts) for every role tasks file and playbook."""
    targets = sorted((REPO_ROOT / "roles").glob("*/tasks/*.yml"))
    targets += sorted((REPO_ROOT / "roles").glob("*/handlers/*.yml"))
    targets += sorted((REPO_ROOT / "playbooks").glob("*.yml"))
    site = REPO_ROOT / "site.yml"
    if site.is_file():
        targets.append(site)
    for path in targets:
        doc = yaml.safe_load(path.read_text())
        if not isinstance(doc, list):
            continue
        for node in doc:
            if not isinstance(node, dict):
                continue
            if "hosts" in node:  # a play wraps its tasks in sections
                for key in ("pre_tasks", "tasks", "post_tasks"):
                    section = node.get(key)
                    if isinstance(section, list):
                        yield path, section
            else:  # a bare task from a tasks file
                yield path, [node]


def _iter_tasks(tasks):
    """Yield every task dict in a task list, descending into block/always/rescue."""
    for node in tasks:
        if not isinstance(node, dict):
            continue
        yield node
        for section in ("block", "always", "rescue"):
            if isinstance(node.get(section), list):
                yield from _iter_tasks(node[section])


def _all_get_urls():
    """All (path, task_name, get_url parameters) triples found across the repo."""
    found = []
    for path, tasks in _task_lists():
        for task in _iter_tasks(tasks):
            params = next(
                (task[k] for k in GET_URL_KEYS if k in task),
                None,
            )
            if params is None:
                continue
            if not isinstance(params, dict):
                # Free-form string params: force a failure (no parsed timeout key).
                params = {"__unparsed__": params}
            found.append((path, task.get("name", "<unnamed>"), params))
    return found


def test_known_get_url_downloads_are_found():
    """Sanity: the guard must see real get_url tasks (no silent pass on an empty set)."""
    found = _all_get_urls()
    assert len(found) >= 5, f"expected at least the known remote fetches, found: {found}"
    assert any("Docker official GPG key" in name for _, name, _ in found), (
        "docker role GPG key get_url not found"
    )


def test_every_get_url_has_a_positive_timeout():
    """Every get_url (any module spelling, incl. handlers) must set an explicit positive timeout."""
    offenders = []
    for path, name, params in _all_get_urls():
        timeout = params.get("timeout")
        if not (isinstance(timeout, int) and not isinstance(timeout, bool) and timeout > 0):
            offenders.append(f"{path.relative_to(REPO_ROOT)}: '{name}' (timeout={timeout!r})")
    assert not offenders, "get_url tasks without a positive timeout: " + "; ".join(offenders)
