# Testing Documentation

This document describes how the ansible_home project is tested.

## Overview

The testing suite includes:
- **pre-commit** and **ansible-lint** for formatting, secret scanning and code quality
- **Playbook syntax checks** with `ansible-playbook --syntax-check`
- **pytest** for the Python scripts, the Pulumi code and static checks on the playbooks and roles
- **Molecule** for running a small converge and idempotence check in a container

On PRs, CI runs the linting, secret scanning and syntax checks. It does not run pytest or Molecule, so
run those locally. A nightly workflow runs `make test`, including pytest, on `main`.

## Test Scenarios

Molecule has one scenario, `default`, for the `workstation` role:
- **Platform**: Ubuntu 22.04 in Docker
- **Focus**: Creates basic directories, Git settings and the allowed signers file, then checks that a
  second run changes nothing. It does not apply the `workstation` role itself.

There is no automated macOS test.

## Running Tests

### Prerequisites
```bash
# Install dependencies
make dev-setup
```

### Quick Testing
```bash
# Run linting, the playbook syntax check and pytest
make test
```

### Molecule Scenarios
The only scenario is `default`, and it lives under the role it tests. Molecule has no
`make` targets, so run it from the role directory:
```bash
cd roles/workstation
uv run molecule test -s default
```

### Manual Molecule Commands
Run these from `roles/workstation` as well:
```bash
# Create test environment
uv run molecule create -s default

# Run playbook
uv run molecule converge -s default

# Check that a second run changes nothing
uv run molecule idempotence -s default

# Destroy test environment
uv run molecule destroy -s default
```

### Coverage Testing
Coverage is configured in `pyproject.toml` (`[tool.coverage.run]`, source `roles/`), but no coverage
plugin is installed and the Makefile has no coverage target, so no HTML report is produced:
```bash
# Run the pytest suite (what `make test-pytest` does)
uv run pytest tests/

# Remove stale coverage and test artifacts
make clean-test
```

## Test Structure

```
roles/workstation/molecule/
└── default/                 # The only scenario
    ├── molecule.yml        # Molecule configuration
    ├── converge.yml        # Test playbook
    └── prepare.yml         # Environment preparation
tests/                       # pytest suite
```

## Test Categories

The pytest suite in `tests/` covers:
- **Python scripts**: `scripts/check_updates.py` and `scripts/report_scheduled_result.py`
- **Pulumi code**: Checks resource attributes such as the Repository and BranchProtection settings with
  `pulumi.runtime.Mocks`, without deploying anything
- **Playbooks and roles**: Static checks on the YAML, such as `get_url` timeouts, SSH host key checking
  and how secrets are fetched

## CI/CD Integration

### GitHub Actions Workflows

The `.github/workflows/ci.yml` workflow:
1. **Lint Stage**: Runs ansible-lint and pre-commit on all roles and files.
2. **Security**: Runs secret scanning via `detect-secrets`.
3. **Syntax**: Executes playbook syntax checking (`ansible-playbook --syntax-check`).
4. **Dependencies**: Automated dependency review.

Ansible Linting, Pre-commit Checks and Ansible Syntax Check install the versions in `uv.lock`, so they fail
if `pyproject.toml` changes without an updated lock file.

The `.github/workflows/auto-merge.yml` workflow approves a PR and turns on auto-merge when it has the
`ready-to-merge` label. See [PR_APPROVAL_PROCESS.md](PR_APPROVAL_PROCESS.md).

The `.github/workflows/dependency-check.yml` workflow:
1. Scheduled weekly to run `scripts/check_updates.py`.
2. Validates whether `remote_homeassistant` and `home_assistant` dependencies are out of date and opens an issue if they are.

The `.github/workflows/full-validation.yml` workflow:
1. Runs `make test` every night on the head of `main`, and records the tested commit in the run summary.
2. Can be started by hand for any commit, branch or tag with the `revision` input.

The `.github/workflows/branch-cleanup.yml` workflow:
1. Runs daily and deletes branches whose latest commit was merged into `main` by a pull request. It keeps any branch an open
   pull request uses.
2. Only lists them when started by hand, unless `dry_run` is unticked.

All three scheduled workflows report through `scripts/report_scheduled_result.py`. It keeps one open issue per
failing workflow, and closes it when a run passes on the current head of `main`.

### Workflow Triggers
- `ci.yml`: Pull requests to `main` run every check when they are opened, reopened or pushed to. Adding a
  label does not run them again, and a new push cancels the run for the previous commit. Pushes to `main` run only the secret scan and the syntax
  check, because the PR already passed the rest.
- `auto-merge.yml`: Opening, reopening, pushing to or labelling a pull request to `main`.
- `full-validation.yml`: Nightly, `workflow_dispatch`, and pull requests that change the workflow itself.
- `dependency-check.yml`: Weekly schedules and `workflow_dispatch`.
- `branch-cleanup.yml`: Daily schedules and `workflow_dispatch`.

### CI Switches

These repository variables undo a CI change without a code change. None of them is set by default.

| Variable | Effect |
| --- | --- |
| `CI_FULL_ON_PUSH=true` | Pushes to `main` run linting and pre-commit again |
| `CI_NIGHTLY_VALIDATION=false` | Skips the nightly full validation |
| `CI_REPORT_ISSUES=false` | Stops scheduled failures from opening issues |

## Test Configuration

### pytest Configuration (`pyproject.toml`)
```toml
[tool.pytest.ini_options]
testpaths = ["roles/workstation/molecule", "tests"]
addopts = [
    "--strict-markers",
    "--strict-config",
    "--verbose"
]
```

### Coverage Configuration
- **Source**: `roles/` directory
- **Exclude**: Test files, cache directories
- **Reports**: Terminal output (no HTML/XML coverage plugins are installed)

## Writing New Tests

### Test File Structure
Put new tests in `tests/`:
```python
"""Tests for a specific piece of functionality."""


def test_functionality():
    """Describe the behavior being checked."""
    result = 1 + 1
    assert result == 2, "Explain what went wrong"
```

### Test Guidelines
1. **Descriptive Names**: Use clear, descriptive test function names
2. **Single Responsibility**: Each test should verify one specific aspect
3. **Error Messages**: Provide meaningful assertion messages
4. **Platform Awareness**: Consider platform differences in tests
5. **Idempotency**: Ensure tests can run multiple times safely
6. **Environment Isolation**: Use idiomatic `pytest` fixtures like `tmp_path` and `monkeypatch.delenv` for strict environment isolation in subprocess execution, rather than manual `tempfile` handling or `runpy`. For testing module-level load-time logic in-process, use `sys.modules` manipulation to force clean module reloads.

## Troubleshooting

### Common Issues

#### Docker Permission Issues
```bash
# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker
```

#### Molecule Container Issues
```bash
# Remove the scenario's containers
cd roles/workstation
uv run molecule destroy -s default
```

#### Test Failures
```bash
# Run specific test with verbose output
cd roles/workstation
uv run molecule test -s default --debug
```

### Debugging Tests
```bash
# Connect to test container for debugging
docker exec -it <container_name> /bin/bash

# View container logs
docker logs <container_name>
```

## Performance Considerations

### Test Optimization
- Use `pre_build_image: true` for faster container startup
- Cache Python dependencies in CI/CD
- Use smaller base images when appropriate

### Resource Requirements
- **Memory**: Minimum 2GB for Docker containers
- **Disk**: ~5GB for container images and test artifacts
- **CPU**: Tests benefit from multi-core systems

## Future Enhancements

### Planned Improvements
1. **Performance Testing**: Add benchmarking for slow operations
2. **Security Scanning**: Integrate security vulnerability scans
3. **Multi-Architecture**: Test on ARM64 and AMD64 platforms
4. **Network Testing**: Verify network configurations and connectivity
5. **Backup/Recovery**: Test backup and restore procedures

### Integration Opportunities
- **Kubernetes**: Test deployments in K8s environments
- **Cloud Platforms**: Test on AWS, Azure, GCP instances
- **Monitoring**: Integration with monitoring and alerting systems
