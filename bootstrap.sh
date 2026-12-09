#!/bin/bash
set -eo pipefail

START_TIME=$(date +%s)
echo "🚀 Starting system bootstrap..."

if ! command -v apt >/dev/null 2>&1; then
    echo "❌ 'apt' package manager not found. bootstrap.sh is designed for Ubuntu/Debian systems." >&2
    echo "💡 For macOS, please run 'make dev-setup' instead." >&2
    exit 1
fi

echo "🔄 [1/5] Updating package index and system packages..."
sudo apt update && sudo apt upgrade -y

echo "📦 [2/5] Installing curl and uv package manager..."
sudo apt install curl -y
if command -v uv >/dev/null 2>&1; then
    echo "  ℹ️ uv is already installed ($(uv --version))"
else
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
if [ -f "$HOME/.local/bin/env" ]; then
    source "$HOME/.local/bin/env"
elif [ -f "$HOME/.cargo/env" ]; then
    source "$HOME/.cargo/env"
fi
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || { echo "❌ uv not found on PATH after install" >&2; exit 1; }

echo "⚡ [3/5] Synchronizing Python dependencies..."
uv sync

echo "🔑 [4/5] Verifying SSH host keys are known..."
# ansible.cfg enforces host_key_checking = True, so the playbook run fails if
# a target host's key is not in ~/.ssh/known_hosts. Enumerate every SSH host
# from the inventory (so newly added nodes are covered too) and check up front,
# pointing at the documentation instead of letting the first SSH connection fail.
SSH_HOSTS=$(uv run python - <<'PY'
import yaml

with open("inventory/hosts.yml") as fh:
    inventory = yaml.safe_load(fh)

# Map each host name to its effective SSH target (ansible_host when set).
# A host may appear in several groups; ansible_host wins over the bare alias.
targets = {}


def walk(group):
    for name, meta in (group.get("hosts") or {}).items():
        if isinstance(meta, dict):
            if meta.get("ansible_connection") == "local":
                continue
            targets[name] = meta.get("ansible_host", targets.get(name, name))
        else:
            targets.setdefault(name, name)
    children = group.get("children") or {}
    if isinstance(children, dict):
        for child in children.values():
            walk(child)
    elif isinstance(children, list):
        for child in children:
            walk(child)


walk(inventory.get("all") or {})
print("\n".join(sorted(set(targets.values()))))
PY
)

MISSING_HOSTS=()
while IFS= read -r host; do
    [ -n "$host" ] || continue
    if ! ssh-keygen -F "$host" >/dev/null 2>&1; then
        MISSING_HOSTS+=("$host")
    fi
done <<< "$SSH_HOSTS"
if [ ${#MISSING_HOSTS[@]} -gt 0 ]; then
    echo "❌ SSH host keys for the following hosts are missing from ~/.ssh/known_hosts: ${MISSING_HOSTS[*]}" >&2
    echo "💡 This is expected when adding a new node. See README.md →" >&2
    echo "   'Raspberry Pi Setup' (SSH host key verification note) and" >&2
    echo "   'Troubleshooting → SSH Host Key Verification Failed' for how to verify" >&2
    echo "   each fingerprint out-of-band and populate known_hosts with ssh-keyscan." >&2
    exit 1
fi

echo "🛠️ [5/5] Executing Ansible site playbook..."
uv run ansible-playbook site.yml --ask-become-pass

ELAPSED=$(($(date +%s) - START_TIME))
echo "✨ System bootstrap completed successfully in ${ELAPSED}s!"
echo "💡 Next steps:"
echo "   - Restart your shell or run 'exec zsh' to apply shell changes"
echo "   - Validate your setup by running 'make test'"
