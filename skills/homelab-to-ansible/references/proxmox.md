# Proxmox VE migration

Read when discovery finds Proxmox VE. Apply the same host, guest, service and recovery coverage requirements as other platforms.

## Discover management domains

- Identify each independent PVE node and cluster, its API URL, membership, version, node availability, quorum and permissions. One API in a cluster can enumerate that cluster; separate standalone hosts or clusters require separate authorized sources. Do not assume all nodes are clustered.
- Prefer version-compatible Proxmox API GET operations authenticated with an existing scoped audit/read token and verified HTTPS. SSH read-only `pvesh get /nodes` and `pvesh get /cluster/resources --type vm`, `qm list`, and `pct list` are useful when permitted. Use `pvecm status` as applicable; a failure on a standalone node is not evidence of an empty cluster. Keep results scoped to listed systems.
- Include running, stopped and template VMs/LXCs in the discovery record, distinguishing templates from deployable guests. Reconcile resource counts by management domain and node. For each guest inspect selected fields from `/nodes/{node}/{qemu|lxc}/{vmid}/config`, or authorized `qm config` / `pct config` with local filtering before output. Full config responses can contain sensitive cloud-init and custom fields; never display unfiltered responses.
- Capture VMID, guest type, name, node, status, boot order, CPU type/cores, memory/swap, disks/volumes and backing storage, template/image, NIC/bridge/VLAN/MAC and IP settings, mount points, LXC UID/GID mapping and features, hardware passthrough (PCI, GPU, USB, serial, character devices), autostart, tags and guest dependencies.
- Inspect physical hosts, storage IDs/types/shared availability, cluster and network relationships, firewall and backup job configuration through field-selected read-only queries. Capture backup destination, schedules, retention, snapshots, replication, recovery credential references and any separate backup-server dependency. Do not activate storage or run backups during discovery.
- Discover each guest's OS, services and applications over its existing authorized SSH/WinRM connection or approved read-only in-guest commands through the hypervisor. Verify the mapping to the VMID and node. `pct exec` or a guest-agent command can execute as a privileged account; use only approved access and read-only commands. Stopped guests should remain stopped and receive an explicit guest-OS discovery gap.

## Generate the inventory

Prefer the version-compatible `community.proxmox.proxmox` dynamic inventory plugin for PVE, with a static source for approved connection addresses, non-PVE systems, offline validation and role assignments as appropriate. Store each domain's plugin configuration in its own `*.proxmox.yml` or `*.proxmox.yaml` file. Pin the community.proxmox collection, controller Ansible version and Python dependencies (including requests and, where modules need it, proxmoxer) after verifying compatibility.

Illustrative minimal plugin source:

```yaml
plugin: community.proxmox.proxmox
url: https://proxmox.example.invalid:8006
validate_certs: true
want_facts: false
want_proxmox_nodes_ansible_host: false
cache: false
```

Replace the endpoint with the authorized domain. Supply credentials through documented version-compatible environment variables, an external secret provider or encrypted inventory input. The plugin supports environment variables PROXMOX_USER, PROXMOX_TOKEN_ID and PROXMOX_TOKEN_SECRET in current versions; verify against the pinned version. Use separate scoped credentials for separate domains where required and avoid accidentally applying one endpoint's credentials to another. Preserve TLS verification and explicit token permissions. Inventory credential sources must be available on a recovery controller.

Use the minimum required returned facts. Additional guest config facts can contain sensitive settings; only enable when needed and protect/locally sanitize outputs. Keep API timeout and facts concurrency bounded (verify available options for the pinned version). Avoid using the first detected interface as an SSH address; define verified guest and node addresses via supported plugin composition or static overrides. Resolve duplicate guest names and VMIDs across independent domains through stable unique aliases (domain + ID). Verify actual plugin-generated inventory hostnames for collisions before combining domains. If the selected plugin version cannot produce distinct names, use separate domain inventory runs or approved static aliases instead of merging colliding sources. Ensure static override keys match the dynamic names, grouping templates, hypervisors, guests, and service roles appropriately. Use offline fixtures for syntax/lint and authorized credentialed API validation for real inventory. Avoid putting raw inventory dumps or credentials in CI logs.

## Generate provisioning and guest configuration

- Separate API-controlled provisioning and lifecycle (for example version-compatible `community.proxmox.proxmox` for LXC and `community.proxmox.proxmox_kvm` for QEMU) from configuration inside guests via normal Ansible connections. Do not use guest IPs as PVE API identities. Existing guest IDs remain authoritative; preflight for conflicts and verify target domain/node, resource identity and storage before applying changes.
- Define desired guest resource specs using reusable vars/templates. Record images/templates and how to acquire them, disk import/backup restore, network mappings, resource defaults and user-confirmed overrides. Check module parameter support for each setting and document any unsupported or permission-limited operations as gated/manual steps. API token authentication may not support some privileged settings; do not broaden privileges automatically.
- Keep routine configuration separate from guest creation, power state, VM migration, host config changes, network/storage/firewall edits and restore. Provisioning must never replace an existing guest or create a duplicate just because its live node/name changed. Do not start stopped guests during adoption. Include a preflight and operator-approved target for each potentially disruptive action.
- For migration and failed-node recovery, account for shared versus local disks, bind mounts, CPU compatibility, passthrough/device affinity, network bridges/VLANs, node capacity, backup availability and service dependencies. Document offline migration limitations, manual host preparation, storage data import and safe restore options. Never assume HA/live migration is available because multiple nodes exist.

Official references (check the selected collection version):

- [Dynamic Proxmox inventory](https://docs.ansible.com/projects/ansible/latest/collections/community/proxmox/proxmox_inventory.html)
- [LXC module](https://docs.ansible.com/projects/ansible/latest/collections/community/proxmox/proxmox_module.html)
- [QEMU module](https://docs.ansible.com/projects/ansible/latest/collections/community/proxmox/proxmox_kvm_module.html)
- [Authentication](https://docs.ansible.com/projects/ansible/latest/collections/community/proxmox/docsite/guides.html)
