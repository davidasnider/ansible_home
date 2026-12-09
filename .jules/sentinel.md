## 2024-05-24 - Environment Variable Leakage
**Vulnerability:** The bootstrap.sh script exported the user's sudo password as the ANSIBLE_SUDO_PASS environment variable and did not clean it up after execution.
**Learning:** Sensitive variables left in the environment can be accessed by child processes or linger in memory longer than necessary, increasing the attack surface.
**Prevention:** Pass environment variables containing sensitive secrets (like passwords or tokens) inline to the commands that require them, rather than exporting them globally in the script. Note that this only limits the secret's scope to the shell session and that single command invocation — the command and its own child processes (e.g., Ansible modules doing an env lookup) can still read it. For stronger protection, prefer interactive prompts such as `--ask-become-pass` or a dedicated secret manager instead of passing secrets through the environment at all.

## 2024-05-27 - TOCTOU Race Condition in File Creation
**Vulnerability:** The script created the session file with default permissions and then ran `chmod 600`, exposing the file briefly.
**Learning:** This Time-Of-Check to Time-Of-Use race condition allows unauthorized users a window to read the secret before permissions are tightened.
**Prevention:** Create the file with restrictive permissions from creation time using a subshell and umask (e.g., `(umask 077 && rm -f "file" && printf '%s\n' "secret" > "file")`). Removing any pre-existing file first ensures restrictive permissions apply even if an old file with permissive mode is present. This closes the post-create chmod window by ensuring the file is never written with permissive permissions, though it is not an atomic write/update.

## 2024-08-18 - Sensitive Data Leakage in Logs
**Vulnerability:** The 1Password secure wrapper script (`op-secure`) logged the entire `op` command array (`$*`), including sensitive arguments like passwords and secret values, into a persistent log file (`~/.config/op/op-secure.log`).
**Learning:** Command-line parameters passed to wrapper scripts are often blindly logged for debugging purposes. When interacting with secret managers or authentication tools, these parameters frequently contain sensitive data that should never touch the disk in plaintext.
**Prevention:** Never log `$@` or `$*` when wrapping CLI tools that handle secrets. Always selectively log only safe parts of the command (e.g. just the subcommand, like `$1`) and omit the remaining arguments to prevent credential harvesting from log files.

## 2026-08-27 - Sudo Password Exposure via Environment Variable
**Vulnerability:** The `bootstrap.sh` script and related workflow documents exported the user's sudo password as an inline environment variable (`ANSIBLE_SUDO_PASS`) to be consumed by Ansible playbooks.
**Learning:** Passing sensitive secrets like passwords through environment variables exposes them to all child processes and makes them vulnerable to memory scraping or accidental leakage in crash reports or process listing tools (e.g., `ps e`).
**Prevention:** Instead of reading secrets and placing them in the environment, leverage the built-in, secure credential prompting mechanisms of the tools being used. For Ansible, use the `--ask-become-pass` flag to ensure passwords are interactively gathered and held securely in memory only by the process that strictly requires them.

## 2026-09-07 - Command Injection in Secret Loading
**Vulnerability:** The `opload` alias used `eval "$(cat ~/.env | op inject)"` to load environment variables, exposing the shell to command injection if a secret contained unescaped shell metacharacters.
**Learning:** Using `eval` or `source` to execute the output of secret managers directly is dangerous, because secrets might contain special characters (like semicolons or backticks) that the shell will interpret as commands.
**Prevention:** Always use a secure string parsing loop (e.g., `while IFS= read -r line`) to safely read, sanitize (strip `export ` and quotes), and export keys and values without invoking shell evaluation.

## 2026-09-08 - Command Injection in op signin Evaluation
**Vulnerability:** The `opload` function evaluated the output of `op signin` directly using `eval "$signin_output"`, exposing the shell to potential command injection.
**Learning:** Even built-in CLI commands that output shell variables can be a vector for command injection if their output is directly evaluated.
**Prevention:** Instead of using `eval`, always parse the output of such commands securely using a string parsing loop (e.g., `while IFS= read -r line`), extracting the keys and values and exporting them safely without invoking shell evaluation.

## 2026-09-08 - Predictable /tmp File Creation Vulnerability
**Vulnerability:** The `local-linux-packages.yml` playbook used `ansible.builtin.get_url` with static, predictable paths in the world-writable `/tmp` directory (`/tmp/1password.asc`, `/tmp/pulumi-install.sh`). The same pattern later appeared in `local-linux-shell.yml` using a static, predictable path (`/tmp/oh-my-posh-install.sh`).
**Learning:** Hardcoding `/tmp/filename` allows local privilege escalation or arbitrary code execution via Time-Of-Check to Time-Of-Use (TOCTOU) race conditions or malicious symlinking/pre-creation by an unprivileged local user.
**Prevention:** Always use `ansible.builtin.tempfile` to securely create temporary files or directories with unpredictable, randomized names and strict permissions before writing data or downloading files into them.

## 2026-10-11 - Secure Default Service Binding
**Vulnerability:** Services listening on wildcard addresses (`0.0.0.0` or `::`) or wide network interfaces expose internal/unauthenticated services to potential attackers.
**Learning:** Defaulting to wide network interfaces introduces an unnecessarily large attack surface, especially for services like UPS telemetry servers.
**Prevention:** Default service bindings to `127.0.0.1` (localhost). Require explicit, per-host opt-in configuration to widen the binding address.

## 2026-10-11 - Fail Early on Weak Passwords
**Vulnerability:** Services defaulting to weak or standard passwords, or failing open, provide an easy target for attackers.
**Learning:** Default weak passwords can easily be forgotten and left in place, opening up services to compromise.
**Prevention:** Remove weak default passwords and enforce strict requirements (e.g., fail early if the password is under 12 characters, or if no password resolves) to enforce secure credentials.

## 2026-10-18 - GitHub Actions Dependency Pinning
**Vulnerability:** GitHub Action workflows referencing actions by floating tags (e.g., `v1`) or branches (e.g., `main`) can execute unexpected code if those refs are overwritten or compromised.
**Learning:** Pinning actions to a specific commit SHA prevents unexpected code execution from compromised upstream repositories.
**Prevention:** Pin all GitHub Action workflow actions to exact commit SHAs.

## 2026-10-18 - Predictable /tmp File Creation Vulnerability during OpenCode Installation
**Vulnerability:** The `local-mac.yml` playbook used `ansible.builtin.get_url` with static, predictable paths in the world-writable `/tmp` directory (`/tmp/opencode-install.sh`).
**Learning:** Hardcoding `/tmp/filename` allows local privilege escalation or arbitrary code execution via Time-Of-Check to Time-Of-Use (TOCTOU) race conditions or malicious symlinking/pre-creation by an unprivileged local user.
**Prevention:** Always use `ansible.builtin.tempfile` to securely create temporary files or directories with unpredictable, randomized names and strict permissions before writing data or downloading files into them.

## 2026-10-19 - Pre-Validate SSH Daemon Configuration
**Vulnerability:** Editing the `sshd_config` file and restarting the SSH daemon without prior validation can lead to malformed configurations or unsupported directives, causing the SSH daemon to fail to start and potentially locking out administrators from headless machines.
**Learning:** Validating the configuration locally (e.g., using `sshd -t`) before applying it ensures that syntax errors or unsupported settings prevent the application of a broken configuration.
**Prevention:** Use the `validate` parameter in modules like `ansible.builtin.lineinfile` (e.g., `validate: /usr/sbin/sshd -t -f %s`) to verify configurations before they are permanently written.

## 2026-10-19 - Verify Effective SSH Daemon Configuration
**Vulnerability:** Hardening settings written directly to `sshd_config` can be silently overridden by drop-in configuration files (e.g., `cloud-init` in `/etc/ssh/sshd_config.d/*.conf`) because `sshd` uses a first-match-wins strategy.
**Learning:** Checking the raw file or syntax alone does not reflect the final runtime configuration, leaving intended security controls silently ineffective.
**Prevention:** Always verify the effective configuration reported by the daemon (e.g., using `sshd -T`) and assert that critical security directives are enforced in the final resolved state.

## 2026-10-26 - Principle of Least Privilege for Temporary Installer Scripts
**Vulnerability:** Temporary installer scripts downloaded into temporary directories during Ansible provisioning used `0755` permissions, making them readable and executable by any unprivileged user on the host.
**Learning:** Even when temporary directories have randomized names, setting overly permissive `0755` permissions on downloaded scripts allows other local users on shared/multi-user systems to read script contents or execute them.
**Prevention:** Always enforce the principle of least privilege by restricting temporary script permissions to `0700` (owner read/write/execute only).

## 2026-11-09 - Guaranteed Temporary Directory Cleanup for Installer Scripts
**Vulnerability:** The Hermes Agent installer in `local-mac.yml` downloaded an external installation script into a temporary directory without wrapping execution in a `block`/`always` structure, leaving temporary directories and script files orphaned on disk if download, execution, or verification failed.
**Learning:** Ansible tasks executed sequentially abort playbook execution on failure before subsequent cleanup tasks run. Temporary files and installer scripts left behind can accumulate, expose sensitive script remnants, or become attack surfaces on multi-user systems.
**Prevention:** In Ansible playbooks and tasks where temporary directories are created using `ansible.builtin.tempfile`, wrap operations in a `block` with an `always` section to guarantee removal of the temporary directory (`state: absent`) regardless of success or failure.
## 2026-11-16 - Missing HTTP timeout in dependency update checker
**Vulnerability:** scripts/check_updates.py called urllib.request.urlopen() on api.github.com with no timeout. Python's default is the socket global default (None), so one stalled connection would hang the dependency-check CI job and `make check-updates` forever with no finite failure path.
**Learning:** After many sentinel runs hardened the Ansible playbooks (tempfiles, 0700, no_log, sshd validation), the small Python helpers (scripts/, infrastructure/) were the last place with a classic weakness. Unlike some HTTP clients, urllib.request.urlopen has no built-in default timeout — omitting `timeout=` means unlimited wait.
**Prevention:** Always pass an explicit `timeout=` to urllib.request.urlopen / requests calls in scripts. To lock this in without any network access, patch `urllib.request.urlopen` with unittest.mock and assert on the timeout kwarg (see tests/test_check_updates.py).
## 2026-11-22 - Unbounded get_url downloads in workstation provisioning
**Vulnerability:** Several `ansible.builtin.get_url` tasks (OpenCode, Pulumi and 1Password GPG key downloads in local-linux-packages.yml; oh-my-posh in local-linux-shell.yml) had no `timeout:`, so a stalled connection to any of those hosts would hang the whole playbook run forever with no failure path (get_url has no default socket timeout).
**Learning:** Module-level `timeout:` parameters in Ansible (get_url, unarchive/remote_src downloads) default to None — unlike the Python HTTP clients, there is no built-in bound. When one remote fetch gets a timeout (e.g. the Hermes installer in local-mac.yml), sibling downloads added later often do not; check every fetch task, not just the newest one.
**Prevention:** Always set an explicit `timeout:` (seconds) on every get_url/unarchive remote fetch in task files. A static pytest that walks the tasks YAML and asserts a positive timeout on every get_url (tests/test_get_url_timeouts.py) locks this in without network access. Remaining same-class instances: roles/docker/tasks/main.yml (Docker GPG key get_url) and roles/home_assistant_remote/tasks/main.yml (unarchive of the integration zip).
## 2026-11-29 - Docker GPG key get_url had no explicit timeout
**Vulnerability:** roles/docker/tasks/main.yml downloaded https://download.docker.com/linux/debian/gpg via get_url without an explicit `timeout:`, so the 10-second built-in socket idle timeout applied implicitly. It survived #283 because the static guard (tests/test_get_url_timeouts.py) only scanned three workstation task files. (Socket timeouts bound silence between reads; they do not cap total transfer time.)
**Learning:** Repo-wide guards must enumerate dynamically (glob roles/*/tasks + playbooks), not hard-code the files they check — new roles added later (docker, home_assistant_remote) slip past a hard-coded list. A repo-wide get_url guard now lives in tests/test_repo_wide_get_url_timeouts.py.
**Prevention:** Any new get_url fetch gets an explicit positive `timeout:` plus a Sentinel comment (tests/test_repo_wide_get_url_timeouts.py enforces this repo-wide). Note: ansible.builtin.unarchive (core 2.20) has no `timeout:` parameter; its remote_src fetches inherit the 10s idle timeout of module_utils.urls.fetch_file, so roles/home_assistant_remote's zip download is already bounded (no follow-up needed).

## 2026-12-08 - SSH host key verification disabled repo-wide
**Vulnerability:** ansible.cfg set `host_key_checking = False`, so Ansible accepted whatever host key giro/bedroom-pi presented on first contact. A DNS/network MITM in front of those DDNS hostnames would receive the become password published by playbooks/secrets.yml and could run commands as root.
**Learning:** The playbook hardening (no_log, tempfile, sshd -T validation, ufw) all assumes the SSH channel itself is authentic. Config files are as much a target as task files — every previous Sentinel run looked only at roles/, playbooks/ and scripts/.
**Prevention:** Treat `host_key_checking = False` as the SSH equivalent of `verify=False`: never set it. tests/test_host_key_checking.py now parses ansible.cfg (both [defaults] and [ssh_connection]) and fails on any disabling value, plus requires the setting to be explicitly True.
