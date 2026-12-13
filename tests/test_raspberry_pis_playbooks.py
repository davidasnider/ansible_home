"""Static tests for playbooks/raspberry_pis.yml fact gathering.

The "Setup NUT UPS Servers" play must not gather facts: the nut_server role
never reads ansible_facts, and a full fact-gather round trip to a Raspberry Pi
over SSH is pure overhead on every run. These tests pin both halves of that
invariant so a future task that needs facts re-enables gathering deliberately.

Run with: uv run pytest tests/test_raspberry_pis_playbooks.py
"""

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK = REPO_ROOT / "playbooks" / "raspberry_pis.yml"
NUT_SERVER_ROLE = REPO_ROOT / "roles" / "nut_server"


def _plays():
    return yaml.safe_load(PLAYBOOK.read_text())


def test_nut_servers_play_does_not_gather_facts():
    play = next(p for p in _plays() if p.get("name") == "Setup NUT UPS Servers")
    assert play.get("gather_facts") is False, (
        "the nut_server role reads no ansible_facts; keep gather_facts: false "
        "to skip the fact-gather round trip to the Pi"
    )


def test_nut_server_role_reads_no_ansible_facts():
    # If this fails, the play above must set gather_facts back to true (or a
    # minimal gather_subset) before the role's tasks can resolve their facts.
    fact_re = re.compile(
        r"ansible_facts|ansible_(os_family|distribution\w*|architecture|hostname|fqdn|"
        r"default_ipv4|pkg_mgr|service_mgr|machine|kernel|date_time|env|user_id)\b"
    )
    offenders = []
    for path in sorted(p for p in NUT_SERVER_ROLE.rglob("*") if p.is_file()):
        if fact_re.search(path.read_text(errors="replace")):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert not offenders, (
        f"nut_server files reference ansible_facts but the play skips fact "
        f"gathering: {offenders}"
    )
