"""Static guard: SSH host key checking must never be disabled in ansible.cfg.

With `host_key_checking = False` Ansible silently accepts whatever host key a
remote machine presents on first contact. Anyone able to answer for the managed
hosts (a DNS or network man-in-the-middle in front of giro.thesniderpad.com /
bedroom-pi) would then receive the become password published by
playbooks/secrets.yml and could run arbitrary commands as root on those hosts.

This is the SSH equivalent of `verify=False` for TLS: it turns off the only
check that binds a connection to the machine you meant to talk to.

Run with: uv run pytest tests/ -k host_key_checking
"""

import configparser
from pathlib import Path

import pytest

pytestmark = [pytest.mark.unit]

REPO_ROOT = Path(__file__).resolve().parent.parent
ANSIBLE_CFG = REPO_ROOT / "ansible.cfg"

# Values that mean "do not verify the remote host key".
# Covers every falsy spelling Ansible's boolean parser accepts, including the
# single-letter and float forms ("n", "f", "0.0").
UNSAFE_VALUES = {"0", "0.0", "off", "false", "f", "no", "n"}

# Values that mean "verify the remote host key". Covers every truthy spelling
# Ansible's boolean parser accepts, so safe equivalents like "yes" or "1"
# are not rejected with a misleading message.
SAFE_VALUES = {"true", "yes", "on", "1", "t", "y", "1.0"}

# Where Ansible reads the setting from: [defaults] or, with lower precedence,
# [ssh_connection]. Both are checked so a re-enabled copy anywhere is caught.
SECTIONS = ("defaults", "ssh_connection")


def _read_cfg():
    parser = configparser.ConfigParser()
    assert parser.read(ANSIBLE_CFG), f"could not read {ANSIBLE_CFG}"
    return parser


@pytest.mark.parametrize("section", SECTIONS)
def test_host_key_checking_is_not_disabled(section):
    """No section of ansible.cfg may turn host key verification off."""
    parser = _read_cfg()
    if not parser.has_section(section):
        return

    raw = parser.get(section, "host_key_checking", fallback=None)
    if raw is None:
        return

    value = raw.split("#", 1)[0].strip().lower()
    assert value not in UNSAFE_VALUES, (
        f"[{section}] host_key_checking = {raw!r} disables SSH host key "
        f"verification, which lets a man-in-the-middle impersonate the managed "
        f"hosts and capture their become password. Set it to True and populate "
        f"~/.ssh/known_hosts (ssh-keyscan -H <host> >> ~/.ssh/known_hosts)."
    )


def test_host_key_checking_is_explicitly_enabled():
    """The repo relies on host key checking, so state it rather than leaving it implicit."""
    parser = _read_cfg()
    value = (parser.get("defaults", "host_key_checking", fallback="") or "").split("#", 1)[0].strip().lower()
    assert value in SAFE_VALUES, (
        f"[defaults] host_key_checking must be explicitly enabled (e.g. 'True'); got {value!r}. "
        f"An unset value depends on the Ansible default, which a future release or "
        f"a user-level ~/.ansible.cfg could change."
    )
