"""Static tests for the raspberry_pi role's authorized_keys task.

The task must pass all SSH keys to `ansible.posix.authorized_key` in a single
invocation (newline-separated, which the module supports natively) instead of
looping one module call per key: each looped invocation is a full Python module
run on the Pi over SSH, so N keys meant N round trips per run.

Run with: uv run pytest tests/test_raspberry_pi_role.py
"""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = REPO_ROOT / "roles" / "raspberry_pi" / "tasks" / "main.yml"


def _authorized_key_task():
    for task in yaml.safe_load(TASKS_FILE.read_text()):
        if "ansible.posix.authorized_key" in task:
            return task
    raise AssertionError("no ansible.posix.authorized_key task found")


def test_authorized_keys_task_does_not_loop_per_key():
    task = _authorized_key_task()
    assert "loop" not in task, (
        "keep a single authorized_key invocation; the module accepts multiple "
        "newline-separated keys in one `key` value, so looping costs one extra "
        "module run on the Pi per key"
    )


def test_authorized_keys_task_passes_all_keys_in_one_value():
    task = _authorized_key_task()
    key_value = task["ansible.posix.authorized_key"]["key"]
    assert "raspberry_pi_authorized_keys" in key_value
    assert "join" in key_value, (
        "the key value must join the whole list so every key is installed in "
        "this single task"
    )
