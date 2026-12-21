# Testing Documentation

This document describes the comprehensive testing infrastructure for the ansible_home project using Molecule and pytest.

## Overview

The testing suite includes:
- **Molecule** for testing Ansible roles across different environments
- **Testinfra** for infrastructure testing
- **pytest** for test execution and coverage reporting
- **ansible-lint** for code quality assurance
- **CI/CD integration** with GitHub Actions

## Test Scenarios

### 1. Default Scenario (`default`)
- **Purpose**: General testing with Ubuntu and CentOS containers
- **Platforms**: Ubuntu 22.04, CentOS 8
- **Focus**: Basic functionality and cross-distribution compatibility

### 2. Linux Scenario (`linux`)
- **Purpose**: Comprehensive Linux testing across multiple distributions
- **Platforms**: Ubuntu 20.04, Ubuntu 22.04, Debian 11
- **Focus**: Linux-specific functionality and package management

### 3. Idempotence Scenario (`idempotence`)
- **Purpose**: Verify that Ansible tasks are idempotent
- **Platforms**: Ubuntu 22.04
- **Focus**: Ensuring tasks don't make unnecessary changes on repeat runs

### 4. macOS Scenario (`macos`)
- **Purpose**: Test macOS-specific functionality
- **Driver**: Delegated (requires macOS environment)
- **Focus**: Homebrew, 1Password integration, macOS-specific configurations

## Running Tests

### Prerequisites
```bash
# Install dependencies
make dev-setup
```

### Quick Testing
```bash
# Run linting and basic tests
make test

# Run all tests including coverage
make test-all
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

# Run tests
uv run molecule verify -s default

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
├── default/                 # Default test scenario
│   ├── molecule.yml        # Molecule configuration
│   ├── converge.yml        # Test playbook
│   ├── prepare.yml         # Environment preparation
│   └── tests/
│       └── test_default.py # Test cases
├── linux/                  # Linux-specific tests
├── idempotence/             # Idempotency tests
└── macos/                   # macOS-specific tests
```

## Test Categories

### Infrastructure Tests
- Directory creation and permissions
- File existence and content verification
- Service status and configuration
- Package installation verification
- Pulumi infrastructure code unit testing using `pulumi.runtime.Mocks` (`tests/test_infrastructure_pulumi.py`)


### Infrastructure as Code (Pulumi) Tests
- Validation of Pulumi infrastructure code using `pytest` and `pulumi.runtime.Mocks`
- Property tests verify resource attributes (e.g., Repository and BranchProtection settings) without performing actual deployments

### Security Tests
- SSH configuration validation
- Git security settings verification
- File permission checks
- Cryptographic key validation
- Subprocess isolation and in-process module reloading testing (e.g., verifying `GITHUB_TOKEN` requirement)

### Idempotency Tests
- Configuration stability across runs
- No unnecessary changes detection
- State consistency verification

### Platform-Specific Tests
- **Linux**: Package managers, systemd services, shell configurations
- **macOS**: Homebrew packages, 1Password integration, macOS applications

## CI/CD Integration

### GitHub Actions Workflows

The `.github/workflows/ci.yml` workflow:
1. **Lint Stage**: Runs ansible-lint and pre-commit on all roles and files.
2. **Security**: Runs secret scanning via `detect-secrets`.
3. **Syntax**: Executes playbook syntax checking (`ansible-playbook --syntax-check`).
4. **Dependencies**: Automated dependency review and optional automated approvals.

The `.github/workflows/dependency-check.yml` workflow:
1. Scheduled weekly to run `scripts/check_updates.py`.
2. Validates whether `remote_homeassistant` and `home_assistant` dependencies are out of date and alerts if they are.

### Workflow Triggers
- `ci.yml`: Push to `main` branch, pull requests to `main` branch.
- `dependency-check.yml`: Weekly schedules and `workflow_dispatch`.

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
```python
"""Test cases for specific functionality."""

import os
import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']
).get_hosts('target_group')

def test_functionality(host):
    """Test specific functionality."""
    # Test implementation
    assert condition, "Error message"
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
# Clean up containers and volumes
make clean-test
docker system prune -f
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
- Run scenarios in parallel where possible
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
