# Generating the Ansible repository

## Project layout

Use existing repository conventions if present. Otherwise adapt this layout to the observed lab:

```text
homelab-ansible/
  README.md
  .gitignore
  ansible.cfg
  requirements.yml
  requirements.txt
  inventories/
    homelab/
      hosts.yml
      group_vars/
      host_vars/
  site.yml
  playbooks/
    provision.yml
    configure.yml
    deploy.yml
    restore.yml
    verify.yml
  roles/
    <component>/
      tasks/main.yml
      defaults/main.yml
      handlers/main.yml
      templates/
  docs/
    topology.md
    coverage.md
    secrets.md
    recovery.md
```

Include files and playbooks useful for the actual environment. Keep site.yml as the ordered routine configuration/deployment entry point, with provisioning and restore as separate explicit entry points where needed. Configure roles_path if using playbooks in subdirectories. Set a valid inventory path, keep SSH host-key checking enabled, and avoid global privilege escalation. Define supported controller Python/Ansible versions and pin compatible collections, roles and controller dependencies to verified versions. If offline evidence prevents version verification, identify unresolved dependency versions and their validation requirements explicitly. Document a Linux/macOS/WSL or containerized controller if the workstation runs Windows.

Inventory groups reflect actual platforms and functions. Store group/host variables alongside their inventory and role defaults with roles. Use fully qualified module names, component playbooks in dependency order, tags and narrow host patterns. Reuse existing code and sanitized original manifests. Initialize a local Git repository if creating a new project and Git is available. Publish only when requested.

## Executable automation

- Handle the actual OS, package and service managers. Specify intentional packages, repositories and signing keys supported by that platform. Preserve observed versions or compatible constraints. Avoid blindly installing every dependency, unbounded upgrades or replacing configs wholesale. Use validated templates or focused modules with handlers that reload/restart only on change.
- For VM/CT and storage provisioning, use compatible platform collections and verified stable identifiers. Check existing resource identity before creating, importing or modifying it. Make destructive operations such as reformatting or replacement explicit, gated and independent of routine convergence. A missing mountpoint does not establish that a disk is empty.
- For containers, preserve the deployment model. Prefer sanitized Compose files, Helm values, Kubernetes manifests or supported service modules. Use environment variable references, external volume declarations, explicit network/storage dependencies, pinned observed image digests where available, and version-appropriate modules. Preserve the correspondence between logical resource keys and actual engine names (including Compose project prefixes and explicit name/external overrides). Assert that expected persistent data sources and mounts exist before adopting a workload. If the original volume identity is unknown, gate deployment until it is confirmed. Creating a new empty volume requires an intentional provisioning or restore step. Avoid representing generated runtime IDs as desired state.
- Isolate network, firewall, SSH, routing, authentication, DNS and storage changes that can affect connectivity or data in explicit playbooks with preflight assertions, affected config backups as appropriate, and recovery paths. Make routine playbooks safe for adoption of configured machines.
- Prefer idempotent modules. Guard native commands with real state checks or creation markers, accurate changed_when/failed_when, and supported check-mode behavior. Do not suppress errors merely to pass lint.
- Generate usable roles for sufficiently understood components. Where a required value is unknown, use a documented input and assertion before mutation, or a manual recovery step. Avoid inventing a proxy, backup solution, OS, provider or service setting.

## Secrets and data

Establish how lab secrets will be available during recovery (existing secret manager, encrypted Ansible Vault files, or user-provided secret files). Use obviously fake example values and assertions for required inputs. Set no_log and disable diffs on tasks passing/rendering secrets, with appropriate file ownership and modes. Avoid logging registered secrets. Exclude unencrypted vault input, .env files, credentials, private keys, sensitive exports, databases, raw discovery evidence and backup archives from Git. Include relevant .gitignore patterns while allowing intentional example files. Scan staged and untracked project content for secrets.

Application data needs independently recoverable backups. Record source, destination, method, version compatibility, consistency requirements, encryption/key dependencies, restore order, permissions and validation for each persistent component. Preserve existing data during adoption. Require explicit confirmation and target selection for recovery into existing systems. Verify backup availability separately from backup-job configuration. Identify data whose recoverability is still unknown.

## Recovery and coverage

Derive rebuild order from observed dependencies, including bootstrap services that cannot rely on resources they create. For example, prepare a controller and access, then networks/storage, hypervisor/VM provisioning, host bootstrap, dependencies and secrets, applications, data restoration and verification. Adapt to the lab. Include independently executable commands, offline access to artifacts/secrets, console access, bare-metal installation/image requirements and recovery steps for unsupported appliances.

Build docs/coverage.md from the component records. For every discovered host, major dependency, workload/service, network and storage component, record sanitized evidence source, desired-state file or manual runbook section, status (automated, partially automated, manual, unknown, or outside scope), test performed and remaining input. Reconcile guest/workload counts and explain unmanaged OS services. Include a topology table or diagram where it clarifies dependencies.

## Validation

Use local commands with the generated controller dependencies installed, adjusting paths for the actual layout:

```sh
ansible-galaxy collection install -r requirements.yml
ansible-inventory -i inventories/homelab/hosts.yml --graph
ansible-playbook -i inventories/homelab/hosts.yml site.yml --syntax-check
ansible-playbook -i inventories/homelab/hosts.yml site.yml --list-hosts
ansible-playbook -i inventories/homelab/hosts.yml site.yml --list-tasks
ansible-lint
```

Validate separate playbooks too. Install role dependencies with ansible-galaxy role install when present. Review executable dependencies (collections, inventory plugins and custom scripts). If runtime dependencies are missing, use a suitable isolated environment when available and document unrun checks. Review variable references, targeting, YAML/Jinja rendering, dependency resolution and secret placeholders. Verify coverage and each claimed automated implementation. If a disposable isolated environment is available, test role convergence and repeat execution for idempotence.

After authorization for live checks, reviewed tasks may be evaluated with `ansible-playbook site.yml --check --limit <single-host>` using the correct inventory. Add --diff only when secret-bearing tasks suppress diffs and outputs are safe. Check mode has module and conditional limitations. Audit check_mode: false, custom code, API calls and lookups first. Actual convergence, provisioning or recovery requires deployment authorization.

Include exact commands in the generated README for dependencies, adoption of one target, routine convergence, provisioning, recovery, verification and a second-run check. Identify untested procedures, manual steps and required inputs. Cite upstream documentation for version-sensitive behavior.

Official references:

- [Ansible project layout](https://docs.ansible.com/ansible/latest/tips_tricks/sample_setup.html)
- [Inventory](https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html)
- [Roles](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_reuse_roles.html)
- [Check mode and diff mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html)
- [Ansible Vault](https://docs.ansible.com/ansible/latest/vault_guide/index.html)
