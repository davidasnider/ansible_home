# Scribe Journal

## 2026-11-21 - Fixed stale "Ansible 11.5+" in README uv section
**Learning:** `pyproject.toml` is the source of truth for version pins (here: `ansible >=13.5.0,<14.0.0`,
Python `>=3.12`). README.md states the Ansible version in two places — "Key Technologies" (line ~12,
correct as "Ansible 13+") and the uv Configuration bullet (line ~141, was stale "Ansible 11.5+", now
fixed). TODO.md line 7 ("Python 3.12+ and Ansible 13 environment upgrade", checked) corroborates the
upgrade, making good cross-evidence for version claims. The README's macOS "Python 3.11+" line matches
the Makefile's own `sys.version_info >= (3, 11)` guard in dev-setup, so it was left as-is despite
`requires-python = ">=3.12"` — only flag it if the Makefile itself is considered wrong, since docs
should describe what `make dev-setup` actually does.
## 2026-12-04 - Fixed nonexistent molecule make targets in CLAUDE.md
**Learning:** The Makefile (root) has NO molecule targets at all — only dev-setup, test,
test-all, test-lint, test-syntax, test-pytest, check-updates, cleanup, clean-test. The only
molecule scenario is `default` (docker driver, ubuntu:22.04) at
roles/workstation/molecule/default; run via `cd roles/workstation && uv run molecule test -s
default` (molecule is in the dev group). docs/TESTING.md and docs/PR_APPROVAL_PROCESS.md also
reference dead targets (`test-molecule-scenario`, `molecule-create/-converge/-verify/-destroy`,
`test-coverage`) and TESTING.md's scenario tree + pytest addopts block don't match pyproject.toml —
left as findings. AGENTS.md's "Key Files" lists top-level `molecule/` but it lives under
roles/workstation/. CLAUDE.md's "Full Docker testing"/"Everything + coverage" descriptions of
`make test`/`test-all` are also overstated (no Docker, no coverage in the Makefile).

## 2026-12-08 - Replaced dead molecule make targets in docs/TESTING.md
**Learning:** `docs/TESTING.md` still advertises four molecule scenarios (`default`, `linux`,
`idempotence`, `macos`) and a scenario tree with `tests/test_default.py`; the repo only has
`roles/workstation/molecule/default/{molecule.yml,converge.yml,prepare.yml}` plus
`Dockerfile.base`. The pytest config block in TESTING.md is also stale (real addopts are
`--strict-markers --strict-config --verbose`, no coverage/html options). Both left as findings.

## 2026-12-12 - Fixed stale top-level molecule/ entry in AGENTS.md
**Learning:** AGENTS.md "Key Files" listed a top-level `molecule/` directory; the only one is
`roles/workstation/molecule/`. Fixed. Still open (findings): docs/1PASSWORD_SECURITY.md references
nonexistent scenario test files (`roles/workstation/molecule/{macos,linux}/tests/`);
docs/PR_APPROVAL_PROCESS.md line 190 uses dead target `make test-molecule-scenario`;
docs/UTM_MACOS_SETUP.md references dead targets `molecule-test-macos-utm`/`molecule-test-macos`;
docs/TESTING.md pytest addopts block still stale.

## 2026-12-16 - Fixed stale pytest addopts block in docs/TESTING.md
**Learning:** `pyproject.toml` `[tool.pytest.ini_options]` addopts are now
`--strict-markers --strict-config --verbose`; no pytest-cov/pytest-html in the dev group, so
TESTING.md's old `--cov=...`/`--html=reports/...` block was wrong (fixed). `[tool.coverage.run]`
does exist in pyproject (source `roles`, omit tests), so the Coverage section stays, but no
HTML/XML reports are produced. Still open (findings): docs/1PASSWORD_SECURITY.md references
nonexistent molecule scenario tests; docs/PR_APPROVAL_PROCESS.md uses dead target
`make test-molecule-scenario`; docs/UTM_MACOS_SETUP.md references dead molecule targets;
README "Security & Secrets Management" still describes a `~/.env` file + `opload` workflow while
AGENTS.md mandates the single `op inject` in playbooks/secrets.yml.

## 2026-12-21 - Removed dead `make test-coverage` from docs/TESTING.md
**Learning:** The Makefile has no `test-coverage`, `htmlcov/` or coverage target at all, and
pyproject.toml's dev group has no pytest-cov/coverage dependency (only `[tool.coverage.run]`
config), so any doc telling readers to generate an HTML coverage report is wrong. TESTING.md's
"Coverage Testing" section now says so explicitly and points at `uv run pytest tests/`.
Still open (findings): docs/PR_APPROVAL_PROCESS.md lines 190-217 use dead targets
`make test-molecule-scenario SCENARIO=default` and `make test-coverage`; docs/UTM_MACOS_SETUP.md
lines 85-100 use dead targets `make molecule-test-macos-utm`, `make utm-vm-start/-status/-stop`
and `make molecule-test-macos`; TESTING.md "Test Scenarios" still lists linux/idempotence/macos
scenarios and a scenario tree with `default/tests/test_default.py` that do not exist. The README's
`~/.env` + `opload` description is actually accurate (roles/workstation/tasks/zshrc-mac and
zshrc-linux define `opload` and validate `$HOME/.env`) — do not "fix" it.

## 2026-12-25 - Fixed dead molecule test refs in docs/1PASSWORD_SECURITY.md
**Learning:** The "Test Coverage" section of docs/1PASSWORD_SECURITY.md pointed at nonexistent
`roles/workstation/molecule/{macos,linux}/tests/` files; real coverage for the tasks that include
1password-security.yml (local-mac.yml, local-linux-packages.yml) is the static tests in
tests/test_mac_workstation_tasks.py and tests/test_linux_workstation_tasks.py. docs/UTM_MACOS_SETUP.md
no longer exists (earlier journal entries reference it). The pytest suite is small (35 tests), all
static/structural. Remaining open findings: none confirmed this run.
## 2026-12-29 - Removed the phantom ~/.config/op/config from docs/1PASSWORD_SECURITY.md
**Learning:** `roles/workstation/tasks/1password-security.yml` writes only two scripts
(`~/.local/bin/op-secure`, `~/.local/bin/op-health-check`) and touches only
`~/.config/op/session`. The op-secure wrapper's tunables are `OP_TIMEOUT` (30) and
`OP_MAX_RETRIES` (3); there is no config file, so any doc mentioning `~/.config/op/config`,
`SESSION_TIMEOUT`, `ENABLE_LOGGING`, `REQUIRE_BIOMETRIC` or `AUTO_LOCK_TIMEOUT` is invented.
Also note for future runs: the README's "Sudo Password Management" section still claims
`--ask-become-pass` is how privilege escalation works, but `playbooks/secrets.yml` sets
`ansible_become_password` from the macOS admin 1Password item and `playbooks/raspberry_pis.yml`
does the same for the Pis — only Linux controllers actually need the flag. That is a bigger,
judgement-call edit than Scribe should make; left as a finding.
