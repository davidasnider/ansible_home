# Ansible Home Project Guidelines

## Core Rules

- **Always use Ansible**: Never manually copy files or make system changes - only use ansible commands
- **Repository info**: Owner: `davidasnider`, Repo: `ansible_home`
- **Issues & TODOs**: Use GitHub issues to track all feature requests and tasks
- **Package management**: Add packages to Ansible roles, not direct brew installs
- **Secrets**: Only pull passwords and other secrets from 1Password, and only in the single `op inject` call in `playbooks/secrets.yml` (imported first in `site.yml`). Never add `community.general.onepassword` lookups, `op read` calls or other secret fetches in roles or other playbooks; add the `op://` reference to `secrets.yml`, publish it as a localhost fact, and read it via `hostvars['localhost']`
- **PR workflow**: Always validate changes before creating PRs, let CI/CD handle merging

## Testing Commands

### Quick Development

```bash
make test-lint          # ⚡ 15s - YAML/syntax validation
make test               # 🟡 5-10min - Full Docker testing
```

### Complete Validation

```bash
make test-all           # 🔴 10-15min - Everything + coverage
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
- **Before PR**: `make test-all` (recommended)

## Automated Testing

- **Pre-commit**: Fast formatting checks (~10s)
- **CI Pipeline**: Full matrix testing on every PR (~12min)
- **Status checks**: Required before merge
- **File transfers**: Use Ansible roles/playbooks to move files from this repository to any target machine; do not copy them manually
