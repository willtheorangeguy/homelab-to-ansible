# Discovering a homelab

## Seed and reconcile

Start from the user's seed. Inspect static inventories and exports locally, and prefer authenticated inventory/list operations against management APIs. Inspect executable inventory scripts and plugins before running them. Reconcile DNS, DHCP, existing SSH aliases, hypervisor lists, cluster member listings and documented hostnames. Distinguish hypervisors, guests, container hosts, appliances, management endpoints and application endpoints. A container or VM is a component even if its parent is in inventory.

Check the local controller OS, Python, Ansible, SSH client, available collection versions, agent availability, and known connection aliases without printing credentials or private SSH config. Check authorized management API endpoints with authenticated read-only list requests and verified TLS. Record whether each system is known, reachable, authenticated and sufficiently accessible. Use a small bounded worker pool (start with 2–4 across hosts, fewer on shared controllers or fragile devices), explicit SSH/API/command deadlines, and limited retries only for transient failures. Record errors by category and avoid repeatedly probing unavailable hosts. Persist sanitized progress after each batch.

Where the user requests discovery of a CIDR, use bounded host discovery (for example `nmap -sn <authorized-cidr>`, if available) or existing neighbor and DHCP records. Only probe relevant service ports on authorized targets when necessary. An unreachable or ICMP-silent IP is not proof of absence. Do not follow routes or enumerate adjacent networks outside the authorized boundary.

## Linux first pass

Run the included collector from the control machine. Substitute the installed skill path and authorized SSH destination.

```sh
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --ssh lab-host --output /private/discovery/lab-host.json
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --ssh admin@192.168.1.20 --port 2222 --output /private/discovery/host20.json
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --local --output /private/discovery/local.json
```

On Windows, use `python` and an access-controlled directory on the control machine. Create the private output directory first and use a new filename per run. The --output option creates a report with POSIX mode 0600 where supported, does not replace existing files and prints only generic collection status. Windows relies on the directory's existing access restrictions. SSH mode streams the helper through OpenSSH to the remote `python3` using existing SSH configuration and authentication. It requires a verified host key, uses batch mode, leaves no collector file on the host and never calls sudo. Python 3.8+ is required on both ends. If Python or OpenSSH is unavailable, use targeted native read-only commands or supplied exports. For multiple hosts, collect each authorized destination and retain probe status. A failed or absent tool indicates incomplete evidence.

The helper lists OS, CPU and memory visible inside the system, PCI/USB device metadata, interfaces/routes, listening ports, disks/filesystems, packages, service and timer metadata, container and hypervisor summaries. Guest allocations and passthrough mappings still require independent hypervisor evidence. It omits service arguments, environment variables, mount options, container labels and configuration contents. Metadata can still be private or contain unusually named sensitive values. Select/sanitize fields locally before printing them or reading them into model context. Keep raw snapshots private, outside the generated project.

## Follow-up by component

Investigate applicable categories until each is covered or has an explicit gap. Use field-selected queries, native read-only reports and known configuration paths. Prefer existing maintained manifests over inferring desired config from runtime state. Select non-secret fields or sanitize files locally before displaying them.

| Component | Evidence needed for reconstruction |
| --- | --- |
| Host and OS | Hostname, IPs, distribution, version, architecture, CPU/memory/storage allocations, installation source, deliberately installed packages, repositories and signing-key references, manually installed applications/binaries, version constraints, users/groups and numeric IDs, approved SSH public keys, permissions, kernel/sysctl settings, enabled systemd units/timers and overrides, cron/system and per-user scheduled jobs, time/locale, custom scripts and executables with dependencies. Preserve relevant intent without freezing incidental dependencies. |
| Network and access | Links, bridges, VLANs, IPs, routes, DNS zones/records, DHCP reservations, firewall/NAT policy, VPN/overlay, reverse proxy routes, certificate issuers/renewal and authentication dependencies. Record the appliance that owns each setting and alternate access for recovery. |
| Hypervisors | Physical nodes, cluster memberships, independent hosts, storage IDs/pools, templates/images, VM/CT IDs and parents, CPU/memory/storage allocations, disk/host bind attachments, bridge/VLAN mappings, devices and passthrough, autostart and backup jobs. For Proxmox see [proxmox.md](proxmox.md). For libvirt, use `virsh --readonly list --all` and selected domain XML fields. For other hypervisors, use compatible read-only inventory APIs. Discover guest OS configurations separately. |
| Filesystems and NAS | Block devices and stable identities, filesystem types/mountpoints, pools/RAID, datasets, encryption key references, share/export settings, ACLs, service account IDs, NFS/SMB clients, replication, snapshots and backup locations. Use vendor read-only APIs or native ZFS list/status and record existing data imports and manual disk preparation. |
| Docker/Podman | Running and stopped workloads, image tags/digests, Compose project/service names and manifest locations, container names, networks, published ports, bind mounts, named volumes, restart/health/dependency settings, users, required devices and privileges, environment variable **names**, secret references. Capture the mapping between Compose logical volume/network keys and actual engine names or external resources. Inspect selected fields. Compose files and .env files may contain secrets. Distinguish rootless workloads from rootful workloads. |
| Kubernetes and other clusters | Distribution, node roles, namespaces, workloads, images, ingress/services, storage classes/PVCs, Helm charts/versions, CRDs/operators, RBAC intent, GitOps and external secrets references. Use read-only listing and selected manifest fields. Avoid dumping Secret resources or credential-bearing ConfigMaps. Restore persistent data independently. |
| Native and managed applications | Version/source and installation method, config schema/location, runtime user, permissions/ACLs, listening ports/URLs, auth mechanism, databases/dependencies, persistence paths, scheduled jobs, health checks, plugins, custom services/scripts and upgrade/recovery constraints. Use supported sanitized exports or APIs. |
| Hardware and physical dependencies | CPU features/architecture, GPU/accelerator model and driver/runtime versions, NIC/storage controllers, USB/serial devices, tun/other special devices, IOMMU/passthrough, virtualization features, device paths/permissions, location and host affinity. Record portable alternatives only if supported and tested. |
| Windows, BSD, macOS and appliances | Use approved WinRM/PSRP, SSH or vendor API, read-only facts and native queries. On Windows, use selected CIM/PowerShell facts for OS, services, installed app metadata, features, networking and scheduled tasks. Avoid Win32_Product because it can trigger repair. Record manual recovery for inaccessible proprietary settings. |
| Operations and external services | Backup schedules/retention, restore prerequisites, monitoring/alerting, log forwarding, update policy, external DNS/domain registrars, cloud storage, mail, licenses, identity providers. Record provider, owner, resource relationship and secret references. |

For complex services, locate the upstream version-compatible Ansible collection, CLI, API or deployment mechanism. Use read-only requests during discovery. Authentication can create session/audit events even for read-only queries.

For application and host follow-up, first identify configuration locations through metadata (unit FragmentPath/DropInPaths, installed package manifests, Compose project file labels, existing deployment repositories). Select a known subset of safe configuration keys with a local parser, separate secret-valued fields into named references, and omit ambiguous fields until they can be safely reviewed. Do not print raw systemd ExecStart, cron commands, container environment, process command lines, shell history, database dumps, full configs, or authentication files; arguments and comments can contain credentials. Collect relevant sanitized command intent and script source only after local review. Use structured parsers appropriate to the format, including nested objects, connection strings and URLs with embedded authentication. Avoid attempting to rely on a password-keyword regex alone. Record inaccessible configurations and continue.

## Classify evidence

| Type | Treatment |
| --- | --- |
| Configuration | Declarative non-secret settings, intentional packages, service definitions, templates and custom code. Translate into maintainable roles/variables. |
| Secrets and authentication state | Passwords, tokens, keys, cookies, identity/registration credentials, licensing and recovery material. Keep values out of model-visible outputs and Git; capture required variable references and recovery mechanism. |
| Application data | Databases, media, records, persistent application state, volumes and files. Capture locations, permissions, consistency/backup/restore requirements and identity; use approved independent backup/restore mechanisms. |
| Runtime state | PIDs, generated IDs, leases, metrics, ephemeral containers, transient cache and other derived state. Keep only meaningful observed facts for comparison or documentation. |

## Evidence model

Maintain a concise component record with stable ID, type, physical parent/guest or owning service, hostname/endpoint, version, resource allocation, source and date, non-secret settings, hardware/storage/network dependencies, persistence/restore needs, access limitations, discovery completeness and management method. Classify facts as observed, inferred, user-confirmed or unknown. Keep conflicting facts visible until resolved. Use canonical hostnames or aliases consistently. For identical names or guest IDs on independent management domains, use globally distinct inventory identifiers.

Reconcile all initial targets, listed guests/workloads (including stopped ones), relevant enabled and running services, timers and cron jobs, listening endpoints, shared storage, scheduled backup jobs, and network infrastructure. Identify items managed by an OS, upstream orchestrator or external provider. Identify dependency cycles, critical services that depend on a single node, disk, network path, DNS/identity service, backup system or management controller, and other single points of failure. Ask focused questions only for material gaps that targeted inspection cannot resolve. Continue generating confirmed implementation while missing access or answers remain outstanding.
