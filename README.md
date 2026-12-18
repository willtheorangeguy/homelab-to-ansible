# Homelab to Ansible

An installable Agent Skill that takes an existing homelab and produces an Ansible repository for managing and rebuilding it.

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

The skill uses existing SSH configuration or API authentication and conducts read-only discovery. Live deployment and data restoration are separately authorized. Use accounts with the permissions needed for the intended reads, verified SSH host keys, and a secure secret manager.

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
├── ansible.cfg
├── requirements.yml
├── requirements.txt
├── inventories/homelab/
├── site.yml
├── playbooks/
├── roles/
└── docs/
    ├── topology.md
    ├── coverage.md
    ├── secrets.md
    └── recovery.md
```

The exact structure is adapted to your lab. The result includes reusable automation for confirmed components, separate provisioning and recovery entry points where applicable, and a coverage document mapping discovered resources to code or manual recovery. Persistent application data is recovered from documented backups.

## Requirements

- An Agent Skills-compatible coding agent with a terminal and local file access.
- Network access to the lab or supplied offline configuration exports.
- OpenSSH and Python 3.8+ on the agent's computer and Linux targets for the bundled SSH collector. Existing SSH aliases and keys can be reused. Alternative discovery methods are available when Python is absent.
- An Ansible-compatible controller (Linux, macOS, WSL or a suitable container) to validate and run the generated repository, plus the collections required for your specific infrastructure.

The collector can also be run independently to inspect one authorized Linux system:

```sh
python3 skills/homelab-to-ansible/scripts/collect_linux.py --ssh my-server
```

The resulting JSON contains targeted metadata and per-probe status. Keep discovery evidence private, as it can disclose your lab's internal topology and other identifying information.

## Development

Run the collector tests from the repository root:

```sh
python3 -m unittest discover -s tests -v
```
