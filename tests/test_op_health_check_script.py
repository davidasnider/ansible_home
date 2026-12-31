"""Static tests for the embedded op-health-check script.

The health check runs on every workstation playbook execution, so its
`check_authentication` function must not pay for two `op whoami` invocations:
one bare call to test authentication plus a second --format=json call for the
account name. The JSON output alone answers both, so exactly one `op whoami`
call is expected in that function.

Run with: uv run pytest tests/test_op_health_check_script.py
"""

import subprocess
import tempfile
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = REPO_ROOT / "roles" / "workstation" / "tasks" / "1password-security.yml"


def _health_check_script():
    tasks = yaml.safe_load(TASKS_FILE.read_text())
    for t in tasks:
        content = (t.get("ansible.builtin.copy") or {}).get("content", "")
        if "check_authentication()" in content:
            return content
    raise AssertionError("op-health-check script with check_authentication not found")


def test_check_authentication_makes_a_single_whoami_call():
    script = _health_check_script()
    fn = script.split("check_authentication()", 1)[1].split("\n}\n", 1)[0]
    whoami_calls = [
        line for line in fn.splitlines()
        if "op whoami" in line and not line.strip().startswith("#")
    ]
    assert len(whoami_calls) == 1, (
        "check_authentication must call `op whoami` exactly once; the JSON output "
        f"serves both the auth check and the account name, got: {whoami_calls}"
    )
    assert "--format=json" in whoami_calls[0], (
        "the single call must use --format=json so the account name is available"
    )


def test_health_check_script_is_valid_bash():
    script = _health_check_script()
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(script)
        path = f.name
    result = subprocess.run(["bash", "-n", path], capture_output=True, text=True)
    Path(path).unlink()
    assert result.returncode == 0, f"op-health-check script failed bash -n: {result.stderr}"
