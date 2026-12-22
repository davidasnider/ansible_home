---
name: cleanup
description: Safely cleans up the local repository after a PR is merged. Switches to main, pulls latest, prunes remotes, deletes the merged branch, and syncs dependencies.
---

1. Ensures a clean git state and a merged PR before cleaning up the local feature branch and syncing `main`.

// turbo
```bash
set -euo pipefail

CURRENT_BRANCH=$(git branch --show-current)

# 1. Safety Check: Don't run on main
if [ "$CURRENT_BRANCH" = "main" ]; then
    echo "ℹ️ Already on main branch. Nothing to clean up."
    exit 0
fi

# 2. Safety Check: Ensure git tree is clean
if [ -n "$(git status --porcelain)" ]; then
    echo "❌ Error: Git tree is not clean. Please commit or stash your changes before cleaning up."
    exit 1
fi

# 3. Verify PR Status via GitHub CLI
echo "🔍 Checking PR status for branch: $CURRENT_BRANCH..."
read -r PR_STATE PR_NUMBER <<< "$(gh pr view --json state,number --jq '"\(.state) \(.number)"' 2>/dev/null || echo "UNKNOWN 0")"

if [ "$PR_STATE" != "MERGED" ]; then
    echo "⚠️ Warning: PR for '$CURRENT_BRANCH' is not merged yet (State: $PR_STATE)."
    echo "Aborting cleanup to prevent data loss."
    exit 1
fi

# 4. Safety Check: Every local commit must be part of the merged PR.
# Squash merges never put the branch's own commits on main, so compare with the
# PR's head instead. A bot may have rebased the PR, which changes commit IDs, so
# git cherry compares by content. It skips merge commits, so those must match by ID.
# Runs before switching branches so a failure changes nothing.
echo "🔍 Verifying '$CURRENT_BRANCH' has no commits missing from PR #$PR_NUMBER..."
git fetch origin "refs/pull/$PR_NUMBER/head"
PR_HEAD=$(git rev-parse FETCH_HEAD)
MISSING_COMMITS=$(git cherry "$PR_HEAD" HEAD | sed -n 's/^+ //p')
MISSING_MERGES=$(git rev-list --merges "$PR_HEAD..HEAD")
if [ -n "$MISSING_COMMITS$MISSING_MERGES" ]; then
    echo "❌ Error: Branch '$CURRENT_BRANCH' has commit(s) that are not in the merged PR:"
    # Unquoted on purpose: one argument per commit ID
    git log --no-walk --oneline $MISSING_COMMITS $MISSING_MERGES
    echo "Aborting cleanup to avoid deleting unmerged or unpushed work."
    exit 1
fi

# 5. Perform Cleanup
echo "🚀 PR is merged. Starting cleanup..."

echo "➡️ Switching to main..."
git checkout main

# Verify we successfully switched to main before pulling
if [ "$(git branch --show-current)" != "main" ]; then
    echo "❌ Error: Failed to switch to main branch."
    exit 1
fi

echo "📥 Pulling latest changes and pruning remotes..."
git pull --prune origin main

echo "🗑 Deleting local branch: $CURRENT_BRANCH..."
# -D because git cannot see that a squash-merged branch is merged; step 4 checked it.
git branch -D -- "$CURRENT_BRANCH"

echo "🔄 Syncing dependencies..."
if command -v uv >/dev/null 2>&1; then
    uv sync
else
    echo "⚠️ 'uv' not found, skipping sync."
fi

echo "✅ Successfully cleaned up repository and synced main."
```
