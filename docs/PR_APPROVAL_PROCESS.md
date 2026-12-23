# Pull Request Approval Process

## Overview
Changes reach the main branch through Pull Requests, which must pass the automated checks below and receive one approving review.

## 🛡️ Branch Protection Rules (Managed by Pulumi)

The `main` branch is protected with the following requirements configured in `infrastructure/__main__.py`:

### Required Status Checks
All of the following automated checks must pass before a PR can be approved:

- **Ansible Linting** - `ansible-lint` across all roles
- **Pre-commit Checks** - All pre-commit hooks
- **Secret Scanning** - `detect-secrets` against the committed baseline
- **Ansible Syntax Check** - `ansible-playbook --syntax-check` on `site.yml`
- **Dependency Review** - Review of dependency changes
- **PR Gatekeeper** - Looks for the `ready-to-merge` label

CI does not run pytest or Molecule on PRs. Run `make test` locally before opening a PR. A nightly
workflow also runs `make test` on `main`.

### Review Requirements
- **Required Approving Reviews**: 1 approving review minimum
- **Dismiss Stale Reviews**: `true` - Reviews are dismissed when new commits are pushed
- **Require Code Owner Reviews**: `false` - Any repository collaborator can approve
- **Conversation Resolution**: All PR conversations must be resolved before merge

### Additional Protections
- **'ready-to-merge' Label**: The PR Gatekeeper check only warns when the label is missing. When the repository owner or Dependabot adds the label, the `Auto Merge` workflow approves the PR and turns on squash auto-merge straight away. GitHub then merges it once every required check passes. A push by the owner or Dependabot while the label is set does the same. Removing the label turns auto-merge off, but does not withdraw the approval.
- **Require Signed Commits**: `true` - All commits must be signed
- **Require Linear History**: `true` - No merge commits, only squash/rebase
- **Allow Force Pushes**: `false` - Force pushes to main branch are blocked
- **Allow Deletions**: `false` - Main branch cannot be deleted

## 🔄 PR Workflow

### 1. Create Feature Branch
```bash
git checkout -b feature/your-feature-name
# Make your changes
git commit -S -m "Your signed commit message"
git push origin feature/your-feature-name
```

### 2. Open Pull Request
When you open a PR to `main`, the following happens automatically:

1. **GitHub Actions Triggered**: The `CI & Quality Checks` workflow starts
2. **Checks Run in Parallel**: Each required status check listed above runs as its own job

### 3. Status Check Monitoring
Monitor the PR status checks in the GitHub UI, or from the command line:

```bash
gh pr checks
```

### 4. Test Results
The PR can only merge when every required check has passed.

### 5. Manual Review & Approval
Once all automated tests pass:

1. **Reviewer Assignment**: Request review from repository collaborators
2. **Code Review**: Reviewer examines changes for:
   - Code quality and best practices
   - Security implications
   - Documentation completeness
   - Architectural soundness

3. **Approval**: Reviewer approves the PR if satisfied
4. **Conversation Resolution**: All PR discussions must be resolved

### 6. Merge Process
After approval and all checks passing:

1. **Merge Button Enabled**: GitHub enables the merge button
2. **Merge Method**: Choose from:
   - **Squash and Merge** (recommended) - Clean commit history
   - **Rebase and Merge** - Preserve individual commits

3. **Automatic Cleanup**: Branch is automatically deleted after merge

## 🚫 What Prevents PR Approval

### Automated Blocks
- Any failing status check
- Unsigned commits (if signed commits required)
- Unresolved security alerts

### Manual Blocks
- No approving reviews
- Unresolved conversations
- Reviewer requests changes

## 🛠️ Managing Branch Protection

Branch protection rules are managed as code in `infrastructure/__main__.py`:

```python
# Branch protection for main branch
branch_protection = github.BranchProtection(
    "main-protection",
    repository_id=repo.node_id,
    pattern="main",
    required_status_checks=github.BranchProtectionRequiredStatusCheckArgs(
        strict=True,
        contexts=[
            "Ansible Linting",
            "Pre-commit Checks",
            "Secret Scanning",
            "Ansible Syntax Check",
            "Dependency Review",
            "PR Gatekeeper",
        ],
    ),
    # ... other settings
)
```

### Updating Protection Rules
To modify branch protection:

1. Edit `infrastructure/__main__.py`
2. Run `pulumi up` to apply changes
3. Verify new rules in GitHub repository settings

## 📊 Testing Infrastructure

### Local Testing
Run tests locally before pushing:

```bash
# Run linting, the playbook syntax check and pytest
make test

# Run the Molecule scenario (needs Docker)
cd roles/workstation
uv run molecule test -s default
```

See [TESTING.md](TESTING.md) for details.

## 🔍 Troubleshooting Failed Checks

### Linting Failures
```bash
# Fix linting issues locally
uv run ansible-lint roles/
```

### Molecule Test Failures
```bash
# Debug specific test scenario
cd roles/workstation
uv run molecule test -s default --debug
```
