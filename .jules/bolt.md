## 2024-05-24 - Ansible Execution Overhead
**Learning:** Consolidating multiple similar Ansible module calls (like `community.general.git_config`) into a single task with a `loop` reduces task execution overhead (setup, plugin loading, and connection management).
**Action:** Always look for sequential calls to the same module and group them using `loop`.

## 2026-08-23 - Consolidate apt update and install
**Learning:** In Ansible, `ansible.builtin.apt` can update the cache (`update_cache: true`) and install a package (`name`) in a single task, eliminating the overhead of running two separate tasks and establishing two separate connections. Note that combining `update_cache: true` with a package install does not require `cache_valid_time` if the cache was just updated with a new repository via `apt_repository`.
**Action:** Always combine `update_cache` and package installation in a single `apt` module task when updating the cache right before an install.

## 2026-08-23 - Prevent Redundant APT Cache Updates After Adding Repos
**Learning:** Adding a repository and then subsequently running an `apt` module task with `update_cache: true` works, but causes unconditional cache updates on every playbook run if `cache_valid_time` isn't used. However, applying `cache_valid_time` right after adding a repository without updating the cache *first* can cause the new package not to be found. The correct pattern is to add `update_cache: true` directly to the `ansible.builtin.apt_repository` task so the cache is updated immediately *only* when the repo is first added or changed. Then, the subsequent `ansible.builtin.apt` task can safely use both `update_cache: true` and `cache_valid_time: 86400` to prevent redundant updates on future runs.
**Action:** When adding a repository and installing its packages, use `update_cache: true` in `apt_repository`, and then use both `update_cache: true` and `cache_valid_time: 86400` in the subsequent `apt` installation task.

## 2026-09-05 - Ansible performance shell script commands
**Learning:** For some Ansible shell command task loops, executing a single `ansible.builtin.shell` command that runs multiple successive scripts in a YAML `|` (literal block scalar) multiline block eliminates the Ansible loop task startup, parse, and setup overhead for each iteration. Using a shell `for` loop inside that block keeps the shell usage clearly required (satisfying the `command-instead-of-shell` lint rule) while keeping the item list easy to extend.
**Action:** When a loop involves running a sequence of identical fast scripts with varying arguments, consider moving the loop into a single `shell` command using a YAML `|` (literal block scalar) block — with a shell `for` loop when iterating over items — instead of a task `loop`.

## 2024-11-20 - Ansible User Facts
**Learning:** Shell commands like `whoami` have an implicit task execution overhead. The built-in `ansible_facts['user_id']` contains the current running user ID and can be used in its place to skip running a separate command.
**Action:** Use `ansible_facts['user_id']` instead of creating new tasks that run `whoami`.

## 2024-05-18 - [Ansible: Native Shell Task Idempotency]
**Learning:** Checking for file existence with a separate `ansible.builtin.stat` task before running a shell command that creates it adds unnecessary overhead (connection setup, module execution, task parsing) and violates the principle of letting Ansible handle idempotency natively.
**Action:** Remove redundant `ansible.builtin.stat` + `when` condition combinations and rely exclusively on the `creates` argument within `ansible.builtin.shell` or `ansible.builtin.command` to skip execution if the target file or directory already exists.

## 2026-09-09 - dpkg --print-architecture reports the userspace ABI, not the kernel arch
**Learning:** `dpkg --print-architecture` reports the Debian **userspace/ABI** (e.g. `amd64`, `i386`, `armhf`, `arm64`), while `ansible_facts['architecture']` reports the **kernel/machine** architecture from `uname -m` (e.g. `x86_64`, `i686`, `armv7l`, `aarch64`). On mixed-ABI hosts — e.g. a Raspberry Pi with a 64-bit kernel and 32-bit Debian userland — they diverge: the fact is `aarch64` while dpkg reports `armhf`. There is no built-in Ansible fact that exposes the Debian userspace ABI, so mapping `ansible_facts['architecture']` for APT repository arch selectors/URLs can select the wrong architecture (e.g. `arm64` instead of `armhf`) and make the repository unavailable.
**Action:** Keep a `dpkg --print-architecture` task (with `changed_when: false`) as the source of truth for Debian architecture selectors in APT repository lines; do not substitute `ansible_facts['architecture']`.

## 2026-09-22 - Copy Task Optimization
**Learning:** Checking for file existence with a separate `ansible.builtin.stat` task before conditionally running `ansible.builtin.copy` creates unnecessary overhead. The `ansible.builtin.copy` module supports the `force: false` parameter, which natively skips file creation if the file already exists, eliminating the need for the preceding `stat` check.
**Action:** Use `force: false` in `ansible.builtin.copy` tasks instead of a separate `ansible.builtin.stat` task + `when` condition to improve performance.

## 2026-10-05 - Raspberry Pi APT Cache Validation
**Learning:** Adding `cache_valid_time: 86400` to an `apt` task skips a cache update when the APT cache was already refreshed within that window. Note, however, that since Ansible 2.4, explicitly setting `cache_valid_time` implicitly sets `update_cache=yes`, so on install-only tasks (like the Raspberry Pi baseline package install) it adds a stale-only refresh rather than removing one — redundancy avoidance in `roles/raspberry_pi/tasks/main.yml` was already provided by the preceding cache-updating task.
**Action:** Do not add `cache_valid_time` to install-only tasks as a speed optimization — it enables a stale cache refresh rather than removing work. Keep the single preceding `apt` task with both `update_cache: true` and `cache_valid_time: 86400` as the mechanism that avoids redundant cache updates, which is especially valuable on slower devices like Raspberry Pis.

## 2026-10-11 - Idempotent Service Reloads
**Learning:** Reloading a service unconditionally during configuration converges wastes time and restarts processes needlessly. Tracking changes to all configuration files and only reloading the service if a file changed (or if the service isn't loaded) keeps the process idempotent and avoids needless restarts.
**Action:** Implement file state tracking and service loaded-state checks before reloading a service to ensure idempotent behavior.

## 2026-10-11 - Shell Traps and exec
**Learning:** Using `exec` replaces the shell process with the target program, meaning any shell traps (like EXIT, INT, TERM) will not be carried over or fired. To ensure cleanup traps fire, the target program must run as a child process (e.g., in the background or foreground, without `exec`) so the shell can catch the signal and run the trap.
**Action:** Run services as child processes, not with `exec`, when relying on shell traps to perform cleanup upon service unload or termination.

## 2026-10-18 - Make Task Idempotent
**Learning:** Tasks that register a variable and run unconditionally will cause changes on every run.
**Action:** Use conditional checks, changed_when, or idempotent modules to ensure tasks don't register unnecessary changes when the system is already in the desired state.

## 2026-10-19 - Redundant File Permissions Tasks
**Learning:** Setting file permissions (`owner`, `group`, `mode`) using a separate `ansible.builtin.file` task after a creation module like `ansible.builtin.copy` is redundant. Many file creation modules in Ansible support setting these permissions natively during creation.
**Action:** Use native file permission arguments within creation modules (e.g., `copy`, `template`, `get_url`) to set `owner`, `group`, and `mode`, rather than using subsequent `ansible.builtin.file` tasks to avoid extra execution overhead.

## 2026-10-19 - Consolidate Secret Fetches
**Learning:** Fetching secrets individually from external systems (like 1Password) causes execution delays due to multiple network calls, command invocations, or user prompts (e.g., multiple authentication approvals).
**Action:** Consolidate secret fetches into a single bulk operation (e.g., passing all needed references to a single `op inject` call), and publish the results as facts to eliminate redundant calls and repeated user prompts.

## 2026-10-26 - Conditional Verification Tasks
**Learning:** Verification tasks within installation blocks that lack conditional guards (`when`) run on every playbook execution, even when the software check confirmed the application is already installed.
**Action:** Always add the same `when` condition to post-install verification tasks as used for installation steps to avoid redundant subshell execution on idempotent runs.

## 2026-12-03 - is-changed guards fail ansible-lint no-handler
**Learning:** The repo's `.ansible-lint` explicitly enables the `no-handler` rule (production profile), so guarding a task with `when: <registered_task> is changed` fails lint, and skip comments are not an option. Functionally the pattern works (a *skipped* task's register still stores `changed: False`, verified on Ansible 2.20) — it is only lint-rejected.
**Action:** For conditional verifications in this repo, use the merged #259 Pulumi shape instead: a cheap pre-install `which <tool>` command task (register, failed_when/changed_when false) plus an rc-based `when` guard on the verification task.

## 2026-12-06 - homebrew_tap accepts a list of taps
**Learning:** `community.general.homebrew_tap` takes a list for its `name` parameter, so task loops over taps are unnecessary per-item module invocations. Note the repo previously rejected consolidating the separate `brew trust` shell loop (#193/#197), but tap *addition* via the module was not covered.
**Action:** When a community.general collection module's parameter is list-typed (homebrew_tap, homebrew, apt), pass the whole list in one task instead of looping.

## 2026-12-09 - Play-level gather_subset is fair game (unlike the rejected dpkg PRs)
**Learning:** The owner-rejected "architecture fact gathering" PRs (#215/#226) were about replacing `dpkg --print-architecture` commands in roles/docker and local-linux-packages — not about play-level `gather_subset`. Restricting a play that reads only one fact (`playbooks/secrets.yml` read only `ansible_facts['system']`) to `gather_subset: [min]` is a different, accepted-territory change; the min subset includes the platform collector that provides `system`. Note ansible-lint's schema requires `gather_subset` to be a YAML list, not a bare scalar.
**Action:** For plays that only need OS/system info, use `gather_subset: [min]` instead of a full gather; this is distinct from the rejected dpkg/architecture work.

## 2026-12-12 - gather_facts: false for fact-free plays
**Learning:** The "Setup NUT UPS Servers" play gathered full facts over SSH to a Raspberry Pi, but the nut_server role (tasks, handlers, defaults) never reads ansible_facts. Setting `gather_facts: false` removes the whole fact-gather round trip; the first play in the same file already proves connection/become works without facts on those hosts. Contrast: the home_assistant_nodes play must keep gathering because roles/docker uses `ansible_facts.distribution_release`.
**Action:** Before touching play-level gathering, grep the role for `ansible_facts`; if a role reads none, prefer `gather_facts: false` over a subset. Pin the invariant with a static test (see tests/test_raspberry_pis_playbooks.py).

## 2026-12-15 - Mac gh verification guard (complement to #320)
**Learning:** The accepted Linux fix (#320) only covered `roles/workstation/tasks/local-linux-packages.yml`; the Mac path in `local-mac.yml` still ran an unguarded `gh --version` after the bulk homebrew install. The same pre-check + rc-guard pattern now applies there (pinned by tests/test_mac_workstation_tasks.py). The Linux `op --version` verification inside the 1Password block (guarded only by `workstation_optimized_base_check`) is another un-guarded verification left for a future run.
**Action:** When applying an accepted pattern to one platform/file, check the sibling file for the same redundancy — but only do ONE per run.

## 2026-12-19 - Linux op verification intentionally left unguarded
**Learning:** The `op --version` verification in the 1Password block of local-linux-packages.yml must stay unconditional. The apt task uses `state: present` (no upgrade), so a host with an outdated `op` still needs the minimum-version security check on every run. Pinned by tests/test_linux_workstation_tasks.py.
**Action:** Do not add an rc-based `when` guard to this verification.

## 2026-12-22 - authorized_key accepts multiple keys in one call
**Learning:** `ansible.posix.authorized_key` splits its `key` value on newlines (blank lines and comments are skipped), so a loop of one module invocation per SSH key can be replaced by a single task with `key: "{{ list | join('\n') }}"`. Each looped invocation is a full Python module run on the remote host over SSH. Note `ansible.builtin.systemd` does NOT accept a list (exactly one unit), so service loops cannot be consolidated the same way.
**Action:** When a role loops `authorized_key` (or another module whose string parameter supports newline-separated values), join the list into one task instead of looping. Pinned by tests/test_raspberry_pi_role.py.

## 2026-12-26 - Conditional package folds into bulk list-typed install
**Learning:** A separate conditional task that installs one package with a list-typed module (e.g. `community.general.homebrew: name: nut` guarded by a `when`) can be folded into the bulk install task via a Jinja conditional list expression: `name: "{{ (['a','b'] + (['nut'] if var | default(false) else [])) }}"`. Ansible preserves the native list type for full-template expressions (verified with a real template run — plain jinja2 would return a string, but Ansible does not). Each extra module invocation pays full overhead and spawns the underlying tool (brew), so this saves a whole run per playbook execution on hosts where the flag is enabled.
**Action:** When a role has a bulk list-typed install task plus a small conditional single-item task for the same module, merge them with a Jinja conditional append instead of keeping two invocations. Pin it with a static test on the rendered template string (see tests/test_mac_workstation_tasks.py::test_nut_package_joins_bulk_homebrew_install).

## 2026-12-30 - Embedded scripts in copy tasks count as hot code
**Learning:** The repo's largest files are mostly YAML with large embedded shell scripts (op-secure, op-health-check). Those scripts run on every workstation execution, so redundant work inside them (e.g. two `op whoami` calls in check_authentication) is a legitimate Bolt target even though it isn't Ansible task structure. Static tests can parse the script out of the YAML content and pin invariants (single call, `bash -n`).
**Action:** When task-level patterns are exhausted, grep embedded script content in `copy`/`template` tasks for repeated expensive commands.
