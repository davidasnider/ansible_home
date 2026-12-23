# Ansible Home Project Guidelines

## Core Rules

- **Always use Ansible**: Never manually copy files or make system changes - only use ansible commands
- **Repository info**: Owner: `davidasnider`, Repo: `ansible_home`
- **Issues & TODOs**: Use GitHub issues to track all feature requests and tasks
- **Package management**: Add packages to Ansible roles, not direct brew installs
- **Secrets**: Only pull passwords and other secrets from 1Password, and only in the single `op inject` call in `playbooks/secrets.yml` (imported first in `site.yml`). Never add `community.general.onepassword` lookups, `op read` calls or other secret fetches in roles or other playbooks; add the `op://` reference to `secrets.yml`, publish it as a localhost fact, and read it via `hostvars['localhost']`. This rule covers Ansible runs; the only exception is the existing `opload` shell function in `roles/workstation/tasks/zshrc-mac` and `zshrc-linux`, which the user runs by hand to load `~/.env`.
- **PR workflow**: Always validate changes before creating PRs, let CI/CD handle merging

## Testing Commands

### Quick Development

```bash
make test-lint          # pre-commit hooks and ansible-lint
make test               # test-lint, plus the playbook syntax check and pytest
```

### Individual Scenarios

Only the `default` Molecule scenario exists (Docker, Ubuntu 22.04), under
`roles/workstation/molecule/`. There are no molecule targets in the `Makefile`,
so run it directly:

```bash
cd roles/workstation && uv run molecule test -s default   # Docker: converge + idempotence check
```

## When to Test

- **While coding**: `make test-lint` (fast feedback)
- **Before PR**: `make test`

## Automated Testing

- **Pre-commit**: Fast formatting checks (~10s)
- **CI Pipeline**: Runs ansible-lint, pre-commit, secret scanning, a playbook syntax check and dependency review on every PR. It does not run pytest or Molecule on PRs
- **Nightly**: The Full Validation workflow runs `make test` (including pytest) on `main` and opens an issue on failure
- **Status checks**: Required before merge
- **File transfers**: Use Ansible roles/playbooks to move files from this repository to any target machine; do not copy them manually
