# AI Agent Instructions for ansible_home

This document provides guidelines and instructions for AI agents to effectively contribute to this project.

## 1. Project Overview

This is an Ansible project that sets up macOS and Linux workstations and Raspberry Pi hosts. The goal is to use Ansible to install software, manage system settings, and enforce security best practices in a consistent and reproducible way.

## 2. Core Principles

When making changes to this repository, please adhere to the following principles:

- **Ansible is Authoritative**: Never make system changes or copy files manually. All changes to the environment configuration must be done through Ansible playbooks and roles.
- **Use the Makefile**: The `Makefile` contains all necessary commands for setup, testing, and validation. Use `make` targets instead of running commands manually.
- **Dependencies are Managed**: All Python dependencies are managed with uv and are defined in `pyproject.toml`. The project requires **Python 3.12+**. Do not use `pip` directly.
- **Validate Before Committing**: Always run the relevant tests (e.g., `make test`) to ensure your changes are correct and do not break existing functionality before creating a pull request.
- **Secrets Come From 1Password, Once**: Only pull passwords and other secrets from 1Password, and only in the single `op inject` call in `playbooks/secrets.yml` (imported first in `site.yml`), so a full run needs one approval prompt. Never add `community.general.onepassword` lookups, `op read` calls or other secret fetches in roles or other playbooks. To add a secret, add its `op://` reference to `secrets.yml`, publish it as a localhost fact, and read it elsewhere via `hostvars['localhost']`. This rule covers Ansible runs; the only exception is the existing `opload` shell function in `roles/workstation/tasks/zshrc-mac` and `zshrc-linux`, which the user runs by hand to load `~/.env`.
- **Sign Your Commits**: All commits must be signed. Signing uses an SSH key held in 1Password (`gpg.format=ssh`, `commit.gpgsign=true`, set by `roles/workstation/tasks/setup-git.yml`). No pre-commit hook checks this, so an unsigned commit is not caught locally.

## 3. Environment Setup

To set up the local development environment for the first time, run the following command:

```bash
make dev-setup
```
This will install all necessary tools and project dependencies into a local `.venv` directory.

## 4. Testing & Validation

Use the following `make` targets to test and validate your changes. The `Makefile` is the single source of truth for all testing commands.

| Command                               | Description                                                                                                                              | When to Use                                      |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `make test-lint`                      | Runs all pre-commit hooks for formatting and static analysis, including `ansible-lint`.                                                  | Frequently, for fast feedback while coding.      |
| `make test`                           | Runs the main test suite, including linting and syntax checking.                                                                         | Before creating a pull request.                  |
| `make test-syntax`                    | Validates Ansible playbook syntax across all core playbooks.                                                                             | When modifying playbook structure.               |
| `make dev-setup`                      | Rebuilds the local virtual environment and synchronizes dependencies.                                                                    | When dependencies change in `pyproject.toml`.    |
| `make cleanup`                        | Automates post-merge repository cleanup (prunes branches, syncs libs).                                                                  | After a PR is merged into `main`.                |

## 5. Agent-Specific Configuration

### GitHub MCP Setup (for Claude)
To enable GitHub integration with the Claude agent, you may need to set up the GitHub MCP server:

1.  First, export your GitHub Personal Access Token:
    ```zsh
    export GITHUB_TOKEN=<your-PAT>
    ```

2.  Add the GitHub MCP server to Claude:
    ```zsh
    claude mcp add github https://api.githubcopilot.com/mcp/ \
        --header "Authorization: Bearer $GITHUB_TOKEN" \
        --transport http
    ```

## 6. Key Files & Directories

- **`Makefile`**: The entry point for all development and testing tasks.
- **`pyproject.toml`**: Defines Python project dependencies for uv.
- **`ansible.cfg`**: Main configuration file for Ansible.
- **`inventory/`**: Contains the Ansible inventory files.
- **`playbooks/`**: Contains the main Ansible playbooks.
- **`roles/`**: Contains all Ansible roles, where the main configuration tasks are defined.
- **`roles/workstation/molecule/`**: Contains the Molecule testing configuration (currently only for the `workstation` role).
