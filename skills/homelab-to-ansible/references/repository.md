# Generating the Ansible repository

## Project layout

Use existing repository conventions if present. Otherwise adapt this layout to the observed lab:

```text
homelab-ansible/
  README.md
  AGENTS.md
  .gitignore
  .ansible-lint
  ansible.cfg
  requirements.yml
  requirements.txt
  inventories/
    homelab/
      hosts.yml
      <platform-dynamic-inventory>.yml
      group_vars/
      host_vars/
    validation/
      hosts.yml
  site.yml
  playbooks/
    provision.yml
    configure.yml
    deploy.yml
    update.yml
    audit.yml
    restore.yml
    verify.yml
  roles/
    <component>/
      tasks/main.yml
      defaults/main.yml
      handlers/main.yml
      templates/
  docs/
    progress.md
    inventory.md
    topology.md
    dependencies.md
    coverage.md
    secrets.md
    operations.md
    recovery.md
    test-plan.md
```

Adapt the example names and split files according to actual lab size. Include routine configuration, separate provisioning, updates, read-only audit/drift, verification, and supported restoration entry points. Keep site.yml as the ordered routine configuration/deployment entry point. Provisioning, updates with downtime, migrations, backup restore and other disruptive operations have distinct explicit entry points. Configure roles_path if using playbooks in subdirectories. Set a valid inventory path, keep SSH host-key checking enabled, and avoid global privilege escalation. Define supported controller Python/Ansible versions and pin compatible collections, roles, Ansible Lint and controller dependencies to verified versions. If offline evidence prevents version verification, identify unresolved dependency versions and their validation requirements explicitly. Document a Linux/macOS/WSL or containerized controller if the workstation runs Windows.

Inventory groups reflect actual platforms and functions. Prefer a supported dynamic inventory for management platforms with authoritative APIs (see [proxmox.md](proxmox.md) for Proxmox); add static sources/overrides for service assignments, connection mappings, standalone hosts and offline validation. Use an isolated static validation inventory with representative groups and dummy hosts for local checks without contacting live systems. Verify precedence, host aliases and membership to prevent duplicate hosts or unintended targeting. Store group/host variables alongside their inventory and role defaults with roles. Use fully qualified module names, component playbooks in dependency order, tags and narrow host patterns. Reuse existing code and sanitized original manifests. Initialize a local Git repository if creating a new project and Git is available. Treat the generated infrastructure project as private and publish only when specifically requested.

Provide an AGENTS.md for subsequent coding-agent sessions, reflecting actual repository structure, controller commands, secret handling, role conventions, inventory targets, read-only discovery, approval boundaries, and how to keep the progress and coverage records current. Include practical .ansible-lint configuration with appropriate project/fixture paths and documented justified exceptions. Keep validation fixtures and example credentials harmless. Preserve existing project standards if updating.

## Executable automation

- Handle the actual OS, package and service managers. Specify intentional packages, repositories and signing keys supported by that platform. Preserve observed versions or compatible constraints. Avoid blindly installing every dependency, unbounded upgrades or replacing configs wholesale. Use validated templates or focused modules with handlers that reload/restart only on change.
- For VM/CT and storage provisioning, use compatible platform collections and verified stable identifiers. Check existing resource identity before creating, importing or modifying it. Make destructive operations such as reformatting or replacement explicit, gated and independent of routine convergence. A missing mountpoint does not establish that a disk is empty.
- Model provisioning (hypervisor/API resource lifecycle) separately from machine bootstrap and in-guest configuration. Target physical/hypervisor hosts, guests and deployment controllers distinctly. Check required CPU/memory/disk capacity, architecture, networking, mount paths, devices, permissions and guest identity. Do not start stopped guests or change their placement during routine adoption.
- For containers, preserve the deployment model. Prefer sanitized Compose files, Helm values, Kubernetes manifests or supported service modules. Use environment variable references, external volume declarations, explicit network/storage dependencies, pinned observed image digests where available, and version-appropriate modules. Preserve the correspondence between logical resource keys and actual engine names (including Compose project prefixes and explicit name/external overrides). Assert that expected persistent data sources and mounts exist before adopting a workload. If the original volume identity is unknown, gate deployment until it is confirmed. Creating a new empty volume requires an intentional provisioning or restore step. Avoid representing generated runtime IDs as desired state.
- Isolate network, firewall, SSH, routing, authentication, DNS and storage changes that can affect connectivity or data in explicit playbooks with preflight assertions, affected config backups as appropriate, and recovery paths. Make routine playbooks safe for adoption of configured machines.
- Prefer idempotent modules. Guard native commands with real state checks or creation markers, accurate changed_when/failed_when, and supported check-mode behavior. Do not suppress errors merely to pass lint.
- Generate usable roles for sufficiently understood components. Where a required value is unknown, use a documented input and assertion before mutation, or a manual recovery step. Avoid inventing a proxy, backup solution, OS, provider or service setting.
- Convert cron jobs, custom systemd units/timers, service accounts, scripts/executables and application settings into intentional parameters, templates and versioned files wherever safe. Preserve relevant execution users, paths, permissions, dependencies, schedules and behavior. Avoid copying entire configuration directories or system state into Git.
- Identify potentially disruptive tasks (restarts, upgrades, kernel/driver changes, host reboots, storage/network actions, destructive restores). Record the risk, prerequisites, affected services, expected outage, rollback and required operator choice; use handlers, serial batches, preflight and health checks where suitable. Keep normal convergence free of destructive or unrelated changes.

## Secrets and data

Implement Ansible Vault or an appropriate existing external secrets provider, including variable naming, secure retrieval/configuration, access prerequisites and operator commands. Provide safe example values, documented key creation/encryption or external reference setup, and assertions for required inputs. Set no_log and disable diffs on tasks passing/rendering secrets, with appropriate file ownership and modes. Avoid logging registered secrets or exposing their values in errors, inventory output, audit reports, CI or model-visible tool output. Keep authentication state (including key material, tokens, cookies and identity/registration credentials) in approved secure storage. Exclude unencrypted vault input, .env files, credentials, private keys, sensitive exports, databases, raw discovery/audit evidence and backup archives from Git. Include relevant .gitignore patterns while allowing intentional example files. Scan staged and untracked project content for secrets. Document secret references, which services require them, and recovery availability independently of the normal controller. Never generate or commit real secrets just to make examples executable.

Application data needs independently recoverable backups. Record source, destination, method, version compatibility, consistency requirements, encryption/key dependencies, restore order, permissions and validation for each persistent component. Preserve existing data during adoption. Require explicit confirmation and target selection for recovery into existing systems. Verify backup availability separately from backup-job configuration. For PBS, use [proxmox.md](proxmox.md) to verify actual snapshots against guest identity (UID where supported), type/VMID, provenance, recorded integrity, and data coverage. Generate a repeatable backup audit and record unverified or mismatched backups; avoid selecting a snapshot solely by VMID. Identify data whose recoverability is still unknown.

## Recovery and coverage

Derive rebuild order from observed dependencies, including bootstrap services that cannot rely on resources they create. For example, prepare a controller and access, then networks/storage, hypervisor/VM provisioning, host bootstrap, dependencies and secrets, applications, data restoration and verification. Adapt to the lab. Include independently executable commands, offline access to artifacts/secrets, console access, bare-metal installation/image requirements and recovery steps for unsupported appliances. See [operations.md](operations.md) for controller-independent recovery and ongoing maintenance design.

Build documentation from component records. Include physical host and guest inventory (parent, resources, addresses, hardware and management), application/service inventory (location, versions, ports, persistence), network and storage topology, dependency graph and recovery order, hardware dependencies, backup and restore requirements, single points of failure, and manually configured or undocumented components. Use tables and diagrams where they communicate relationships. Include a cross-session progress checklist with outstanding inputs/actions and exact validation results.

Build docs/coverage.md from the component records. For every discovered host, major dependency, workload/service, network and storage component, record sanitized evidence source, desired-state file or manual runbook section, status (fully managed, partially managed, manual/unsupported, unknown/inaccessible, or outside scope), test performed and remaining input. Distinguish implementation coverage from validation and actual adoption: generated code alone does not establish production management or rebuildability. Reconcile guest/workload counts and explain unmanaged OS services.

## Validation

Perform YAML parsing (using an Ansible-compatible loader for Vault tags), local inventory validation, role and collection dependency resolution, syntax checks, task/host targeting, and Ansible Lint for every entry point with generated controller dependencies installed. When live dynamic inventory is configured, explicitly use the representative offline validation inventory for local checks and CI; inventory plugins may contact API endpoints during syntax checks. Adjust these example paths for the actual project:

```sh
ansible-galaxy collection install -r requirements.yml
ansible-inventory -i inventories/validation/hosts.yml --graph
ansible-playbook -i inventories/validation/hosts.yml site.yml --syntax-check
ansible-playbook -i inventories/validation/hosts.yml site.yml --list-hosts
ansible-playbook -i inventories/validation/hosts.yml site.yml --list-tasks
ANSIBLE_INVENTORY=inventories/validation/hosts.yml ansible-lint
```

Validate separate playbooks too. Install role dependencies with ansible-galaxy role install when present. Review executable dependencies (collections, inventory plugins, lookups and custom scripts). If runtime dependencies are missing, use a suitable isolated controller environment when available and document unrun checks. Verify variable references, targeting, YAML/Jinja rendering, dependency resolution and secret placeholders. Validate live dynamic inventory with authorized API reads and locally sanitized output. Verify coverage and each claimed automated implementation. Test role convergence and repeat execution for idempotence only in an already authorized disposable environment. Do not create or start test VMs/LXCs without separate approval.

After explicit approval for live checks, reviewed tasks may be evaluated with `ansible-playbook site.yml --check --limit <single-host>` using the correct inventory. Add --diff only when secret-bearing tasks suppress diffs and outputs are safe. Audit each task for check-mode support, including check_mode: false, custom code, API calls, inventory plugins, lookup side effects, conditionals and handlers. Exclude unsafe or unsupported tasks and record gaps; use dedicated read-only audits to compare desired and observed configuration when check mode is inadequate. Actual convergence, provisioning or recovery requires deployment authorization.

Generate a per-service disposable rebuild test plan (see [operations.md](operations.md)), including required guest/image/hardware/resources, secret stubs or approved test credentials, test data, isolation, adoption/deployment, health checks, second-run idempotence, backup/restore and teardown. Include exact commands in README for dependencies, adoption of one target, routine convergence, provisioning, updates, audit, recovery and verification. Identify untested procedures, manual steps and required inputs. Cite upstream documentation for version-sensitive behavior.

Official references:

- [Ansible project layout](https://docs.ansible.com/ansible/latest/tips_tricks/sample_setup.html)
- [Inventory](https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html)
- [Roles](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_reuse_roles.html)
- [Check mode and diff mode](https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_checkmode.html)
- [Ansible Vault](https://docs.ansible.com/ansible/latest/vault_guide/index.html)
- [Ansible Lint configuration](https://docs.ansible.com/projects/lint/configuring/)
