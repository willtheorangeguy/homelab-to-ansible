# Discovering a homelab

## Seed and reconcile

Start from the user's seed. Inspect static inventories and exports locally, and prefer authenticated inventory/list operations against management APIs. Inspect executable inventory scripts and plugins before running them. Reconcile DNS, DHCP, existing SSH aliases, hypervisor lists, cluster member listings and documented hostnames. Distinguish hypervisors, guests, container hosts, appliances, management endpoints and application endpoints. A container or VM is a component even if its parent is in inventory.

Where the user requests discovery of a CIDR, use bounded host discovery (for example `nmap -sn <authorized-cidr>`, if available) or existing neighbor and DHCP records. Only probe relevant service ports on authorized targets when necessary. An unreachable or ICMP-silent IP is not proof of absence. Do not follow routes or enumerate adjacent networks outside the authorized boundary.

## Linux first pass

Run the included collector from the control machine. Substitute the installed skill path and authorized SSH destination.

```sh
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --ssh lab-host
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --ssh admin@192.168.1.20 --port 2222
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --local
```

On Windows, use `python` on the control machine. SSH mode streams the helper through OpenSSH to the remote `python3` using existing SSH configuration and authentication. It requires a verified host key, uses batch mode, leaves no collector file on the host and never calls sudo. Python 3.8+ is required on both ends. If Python or OpenSSH is unavailable, use targeted native read-only commands or supplied exports. For multiple hosts, collect each authorized destination and retain probe status. A failed or absent tool indicates incomplete evidence.

The helper lists OS, interfaces/routes, listening ports, disks/filesystems, packages, unit names and states, container and hypervisor summaries. It omits service arguments, environment variables, mount options, container labels and config contents. Metadata can still be private or contain unusually named sensitive values. Review and sanitize evidence before sharing or including it in Git. Keep full snapshots private, outside the generated project.

## Follow-up by component

Investigate applicable categories until each is covered or has an explicit gap. Use field-selected queries, native read-only reports and known configuration paths. Prefer existing maintained manifests over inferring desired config from runtime state. Select non-secret fields or sanitize files locally before displaying them.

| Component | Evidence needed for reconstruction |
| --- | --- |
| Host and OS | Distribution, version, architecture, installation source, deliberately installed packages, repositories, version constraints, users/groups and numeric IDs, approved SSH public keys, permissions, kernel/sysctl settings, scheduled jobs, time/locale, systemd units and overrides, custom scripts and paths. Preserve relevant intent without freezing incidental dependencies. |
| Network and access | Links, bridges, VLANs, IPs, routes, DNS zones/records, DHCP reservations, firewall/NAT policy, VPN/overlay, reverse proxy routes, certificate issuers/renewal and authentication dependencies. Record the appliance that owns each setting and alternate access for recovery. |
| Hypervisors | Clusters, storage IDs/pools, templates/images, VM/CT IDs and resources, disks and attachments, bridge/VLAN mappings, passthrough, autostart and backup jobs. For Proxmox, use read-only `pvesh get` resource queries and selected VM/CT settings, `qm list` and `pct list` as authorized. For libvirt, `virsh --readonly list --all` and targeted domain XML fields. Discover guest OS configurations separately. |
| Filesystems and NAS | Block devices and stable identities, filesystem types/mountpoints, pools/RAID, datasets, encryption key references, share/export settings, ACLs, service account IDs, NFS/SMB clients, replication, snapshots and backup locations. Use vendor read-only APIs or native ZFS list/status and record existing data imports and manual disk preparation. |
| Docker/Podman | Running and stopped workloads, image tags/digests, Compose project/service names and manifest locations, container names, networks, published ports, bind mounts, named volumes, restart/health/dependency settings, users, required devices and privileges, environment variable **names**, secret references. Capture the mapping between Compose logical volume/network keys and actual engine names or external resources. Inspect selected fields. Compose files and .env files may contain secrets. Distinguish rootless workloads from rootful workloads. |
| Kubernetes and other clusters | Distribution, node roles, namespaces, workloads, images, ingress/services, storage classes/PVCs, Helm charts/versions, CRDs/operators, RBAC intent, GitOps and external secrets references. Use read-only listing and selected manifest fields. Avoid dumping Secret resources or credential-bearing ConfigMaps. Restore persistent data independently. |
| Native and managed applications | Version/source, config schema/location, runtime user, ports/URLs, auth, databases/dependencies, persistence paths, scheduled jobs, health checks, plugins, upgrade/recovery constraints. Use supported sanitized exports or APIs. |
| Windows, BSD, macOS and appliances | Use approved WinRM/PSRP, SSH or vendor API, read-only facts and native queries. On Windows, use selected CIM/PowerShell facts for OS, services, installed app metadata, features, networking and scheduled tasks. Avoid Win32_Product because it can trigger repair. Record manual recovery for inaccessible proprietary settings. |
| Operations and external services | Backup schedules/retention, restore prerequisites, monitoring/alerting, log forwarding, update policy, external DNS/domain registrars, cloud storage, mail, licenses, identity providers. Record provider, owner, resource relationship and secret references. |

For complex services, locate the upstream version-compatible Ansible collection, CLI, API or deployment mechanism. Use read-only requests during discovery. Authentication can create session/audit events even for read-only queries.

## Evidence model

Maintain a concise component record with stable ID, type, parent/host, endpoint, version, source and date, non-secret settings, dependencies, persistence/restore needs, access limitations and management method. Classify facts as observed, inferred, user-confirmed or unknown. Keep conflicting facts visible until resolved. Use canonical hostnames or aliases consistently.

Reconcile all initial targets, listed guests/workloads, relevant enabled and running services, listening endpoints, shared storage, scheduled backup jobs, and network infrastructure. Identify items managed by an OS, upstream orchestrator or external provider. Ask focused questions only for material gaps that targeted inspection cannot resolve. Continue generating confirmed implementation while missing access or answers remain outstanding.
