# Homelab to Ansible

An installable Agent Skill that reverse-engineers an existing homelab into a reusable, idempotent Ansible infrastructure-as-code repository for provisioning, managing, updating, auditing, and rebuilding it.

Give a coding agent a starting point, such as your Proxmox server, SSH hosts, an existing inventory, your own network range, or configuration exports. The agent discovers your infrastructure and translates the observed setup into Ansible playbooks, roles, inventory, configurations, and recovery instructions.

## Install

Install with the [skills CLI](https://skills.sh/) and select your coding agent:

```sh
npx skills add willtheorangeguy/homelab-to-ansible
```

Alternatively, download `homelab-to-ansible.zip` from the [latest GitHub release](https://github.com/willtheorangeguy/homelab-to-ansible/releases/latest) and extract its skill folder into your agent's skills directory.

Copy the entire [homelab-to-ansible skill folder](skills/homelab-to-ansible) into your agent's skills directory. The instructions and collector are both required for the full workflow.

To install manually from source, clone the repository:

```sh
git clone https://github.com/willtheorangeguy/homelab-to-ansible.git
cd homelab-to-ansible
```

From this repository, on Linux/macOS:

```sh
# Codex
mkdir -p ~/.agents/skills
cp -R skills/homelab-to-ansible ~/.agents/skills/

# Claude Code
mkdir -p ~/.claude/skills
cp -R skills/homelab-to-ansible ~/.claude/skills/
```

On Windows using PowerShell:

```powershell
# Codex
New-Item -ItemType Directory -Force "$HOME/.agents/skills" | Out-Null
Copy-Item -Recurse -Force skills/homelab-to-ansible "$HOME/.agents/skills/"

# Claude Code
New-Item -ItemType Directory -Force "$HOME/.claude/skills" | Out-Null
Copy-Item -Recurse -Force skills/homelab-to-ansible "$HOME/.claude/skills/"
```

You can also install from the local checkout with a recent GitHub CLI that supports skills:

```sh
gh skill install . homelab-to-ansible --from-local --agent codex --scope user
```

For other agents supporting the [Agent Skills standard](https://agentskills.io/), use their documented skills directory. Start a new session after installing.

## Use

Open a coding-agent session in a workspace where it can write the Ansible repository. Run the agent somewhere with access to your lab, existing authentication, and permissions to read the systems you want captured.

In Codex:

> Use $homelab-to-ansible to discover my homelab starting from the SSH alias `proxmox`. Generate a complete Ansible repository in `./homelab-ansible`. My authorized lab network is 192.168.50.0/24.

In Claude Code:

> /homelab-to-ansible Discover my lab from the SSH hosts `nas`, `docker-01`, and `proxmox`. Generate the Ansible repository in ./homelab-ansible.

Other examples:

> Use homelab-to-ansible with this existing Ansible inventory and the configuration exports in ./exports. Document all remaining gaps in coverage.

> Refresh my existing homelab-ansible repository from the hosts it already manages. Show the detected drift and update the relevant roles.

The skill inspects the controller and creates an implementation plan and progress checklist, using existing SSH configuration or API authentication for read-only discovery. Production changes, guest creation, testing in new guests, and restore require explicit approval. Use scoped credentials, verified SSH host keys/TLS, and a secure secret manager.

## Migration workflow

1. **Discovery** — enumerate physical hosts, independent or clustered hypervisors, running and stopped guests, resource allocations, applications, scheduled jobs, configurations, hardware and dependencies.
2. **Documentation** — inventory, network and storage topology, dependency graph, backup requirements, single points of failure and gaps.
3. **Infrastructure as code** — generate idempotent roles, templates, inventory, provisioning and in-guest configuration, maintenance and verification playbooks.
4. **Secrets and data** — use Ansible Vault or an appropriate external secrets provider; document persistent data recovery separately from configuration.
5. **Validation** — parse YAML, validate inventory/dependencies, syntax and lint, review drift and check-mode safety, and prepare disposable per-service rebuild test plans.
6. **Maintenance and recovery** — workflows for new services, updates, audits, migrations and redundancy where supported, CI checks and recovery even when the normal Git forge or controller is unavailable.

Progress and coverage records preserve the remaining work across coding-agent sessions. Proxmox labs additionally get dynamic inventory guidance using `community.proxmox`, automated read-only discovery inside authorized running LXCs through `pct exec` (including guests without SSH), and distinct guest provisioning and OS configuration. When PBS is present, the skill audits actual snapshots using guest identity, VMID/type, datastore/namespace provenance, and independently records backup integrity and restore-test status.

## What it discovers

| Area | Examples |
| --- | --- |
| Hosts | Linux, Windows, macOS, BSD, packages, services, users and scheduled jobs |
| Virtualization | Proxmox, VMs, LXC, libvirt, storage and guest provisioning |
| Containers | Docker, Podman, Compose, Kubernetes, Helm, images and persistent volumes |
| Networks | VLANs, bridges, IPs, firewall, DNS, DHCP, proxies and VPNs |
| Storage | NAS, ZFS, RAID, disks, datasets, NFS and SMB shares |
| Applications | Settings, databases, dependencies, identities, certificates and health checks |
| Operations | Monitoring, log forwarding, backups, recovery order and external dependencies |

Coverage depends on the agent's access, the available evidence, and the automation supported by each platform. The generated repository records gaps, manual procedures and unverified components so they remain visible during a rebuild.

## What the agent creates

```text
homelab-ansible/
├── README.md
├── AGENTS.md
├── .ansible-lint
├── ansible.cfg
├── requirements.yml
├── requirements.txt
├── inventories/
│   ├── homelab/
│   └── validation/
├── site.yml
├── playbooks/
├── roles/
└── docs/
    ├── progress.md
    ├── inventory.md
    ├── topology.md
    ├── dependencies.md
    ├── coverage.md
    ├── secrets.md
    ├── operations.md
    ├── recovery.md
    └── test-plan.md
```

The exact structure is adapted to your lab. The result includes separate provisioning, configuration, update, read-only audit, verification and recovery entry points and a coverage document mapping resources to code, reported validation status or manual recovery. Persistent application data is recovered from documented backups. The skill keeps the generated infrastructure repository private unless you explicitly request publication.

## Requirements

- An Agent Skills-compatible coding agent with a terminal and local file access.
- Network access to the lab or supplied offline configuration exports.
- OpenSSH and Python 3.8+ on the agent's computer and Linux targets for the bundled SSH collector. Existing SSH aliases and keys can be reused. Alternative discovery methods are available when Python is absent.
- An Ansible-compatible controller (Linux, macOS, WSL or a suitable container) to validate and run the generated repository, plus the collections required for your specific infrastructure.

The collector can also be run independently to inspect one authorized Linux system:

```sh
python3 skills/homelab-to-ansible/scripts/collect_linux.py --ssh my-server --output /path/to/private/my-server.json
```

For an authorized running LXC without SSH, point it at the owning Proxmox node and guest ID:

```sh
python3 skills/homelab-to-ansible/scripts/collect_linux.py --ssh pve-node --pct 105 --output /path/to/private/ct105.json
```

The [Proxmox reference](skills/homelab-to-ansible/references/proxmox.md) also describes how to use the included PBS identity comparator with private guest and snapshot config files. On supported PVE releases it checks the persistent guest UID; older backups without a UID are treated as unverified or legacy candidates.

Create the private directory beforehand. The resulting JSON contains targeted metadata and per-probe status. The --output option writes a new report without printing its contents. Keep discovery evidence private and sanitize it before sharing or including it in model context or Git.

## Development

Run the collector tests from the repository root:

```sh
python3 -m unittest discover -s tests -v
```
