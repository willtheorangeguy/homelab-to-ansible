# Proxmox VE migration

Read when discovery finds Proxmox VE. Apply the same host, guest, service and recovery coverage requirements as other platforms.

## Discover management domains

- Identify each independent PVE node and cluster, its API URL, membership, version, node availability, quorum and permissions. One API in a cluster can enumerate that cluster; separate standalone hosts or clusters require separate authorized sources. Do not assume all nodes are clustered.
- Prefer version-compatible Proxmox API GET operations authenticated with an existing scoped audit/read token and verified HTTPS. SSH read-only `pvesh get /nodes` and `pvesh get /cluster/resources --type vm`, `qm list`, and `pct list` are useful when permitted. Use `pvecm status` as applicable; a failure on a standalone node is not evidence of an empty cluster. Keep results scoped to listed systems.
- Include running, stopped and template VMs/LXCs in the discovery record, distinguishing templates from deployable guests. Reconcile resource counts by management domain and node. For each guest inspect selected fields from `/nodes/{node}/{qemu|lxc}/{vmid}/config`, or authorized `qm config` / `pct config` with local filtering before output. Full config responses can contain sensitive cloud-init and custom fields; never display unfiltered responses.
- Capture VMID, guest type, name, node, status, PVE guest identity `meta.uid` when available (plus creation/registration times), boot order, CPU type/cores, memory/swap, disks/volumes and backing storage, template/image, NIC/bridge/VLAN/MAC and IP settings, mount points, LXC UID/GID mapping and features, hardware passthrough (PCI, GPU, USB, serial, character devices), autostart, tags and guest dependencies.
- Inspect physical hosts, storage IDs/types/shared availability, cluster and network relationships, firewall and backup job configuration through field-selected read-only queries. Capture backup destination, schedules, retention, snapshots, replication, recovery credential references and any separate backup-server dependency. Do not activate storage or run backups during discovery.
- Discover each guest's OS, services and applications over its existing authorized SSH/WinRM connection or approved read-only in-guest commands through the hypervisor. Verify the mapping to the VMID, node, and identity. Stopped guests should remain stopped and receive an explicit guest-OS discovery gap.

## Automated in-guest LXC discovery

For each authorized PVE node, automatically reconcile its local LXC list (for example `pct list` or the node's LXC API list) against management-domain inventory. Iterate the authorized, running, non-template LXCs on their current owning nodes. When in-guest privileged reads via the hypervisor are already approved, use the bundled collector with the PVE node SSH destination and explicit numeric VMID. This works even when the guest has no SSH server or independently routable IP:

```sh
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --ssh pve-node --pct 105 --output /private/discovery/domain-node-105.json
# From the owning PVE node, if the helper is already available locally:
python3 /path/to/homelab-to-ansible/scripts/collect_linux.py --local --pct 105 --output /private/discovery/domain-node-105.json
```

The collector streams its read-only Python probes through `pct exec` into the selected running container, without copying a collector file into it. It explicitly sets `--keep-env 0` to prevent forwarding the PVE host environment, and writes a private per-guest report when --output is supplied. It never starts a guest or escalates privileges. Tag results with the parent destination and VMID, then associate them with the verified management domain and guest identity. Use the collector to inspect packages, services/timers, listening ports, operating system, network, storage and local container-engine metadata. Interpret virtualized hardware and resource facts in conjunction with PVE allocations. Before invoking the collector, check configured bind mounts for externally bound engine sockets or other resources outside scope; if uncertain about a socket's ownership, use targeted in-guest probes instead of the full collector.

Use bounded batches (start with one or two concurrent guests per node) and timeouts. Recheck guest status, parent and identity before and after collecting; if a guest has moved or its identity changed, discard or quarantine the stale association and re-enumerate within the authorized scope. Record successful, partial, stopped, inaccessible and unsupported results per guest. Do not start stopped guests, retry with host environment inheritance, upload scripts, install Python or enter interactive root shells. If the guest lacks Python or `pct exec` is unavailable, use separately reviewed read-only native probes through a supported environment-isolated command or the existing approved guest connection. Verify the installed PVE options. A failure should remain visible as a coverage gap. For QEMU guests, use authorized SSH/WinRM or explicitly approved read-only guest-agent access; `pct exec` applies to LXCs.

## Proxmox Backup Server snapshot identity and integrity

When PBS is present, treat actual snapshot verification as part of discovery and generate a repeatable, read-only backup audit in the repository. VMIDs can be reused after deletion and can collide on independent PVE nodes. PBS groups backups by type and ID within a datastore namespace, so the latest snapshot of `ct/105` or `vm/105` may belong to a different incarnation of the guest. A successful server integrity check does not establish that it is the right guest.

1. Establish the expected management domain/cluster ID, node history, guest type (LXC = `ct`, QEMU = `vm`), VMID, current or last trusted guest config, and PVE-to-PBS mapping (server, datastore, namespace and storage ID). Check provenance from explicit per-domain namespace or trusted backup job/history, especially for shared namespaces, replication and migrated guests. A shared namespace, group owner, matching display name or VMID alone cannot establish source.
2. List real snapshots using authorized PBS read credentials and verified TLS. Use the version-compatible PBS snapshot listing API or `proxmox-backup-client snapshot list ct/105 --ns <namespace> --output-format json` with the correct configured repository; omit --ns only for the root namespace. For PVE-backed storage use its approved content listing and actual returned backup volume IDs. Do not infer that a configured schedule means a snapshot exists. Record candidate timestamps, guest type/ID, source mapping, and existing verification status/time from PBS. Avoid echoing raw lists, notes, credentials or configurations.
3. Read each candidate's backed-up guest config (for example `pvesm extractconfig <exact-volume-id>` through the PVE storage configuration). On PBS, the config archive is commonly `pct.conf.blob` or `qemu-server.conf.blob`; use the version-compatible supported archive-read mechanism to privately retrieve only this configuration if PVE extraction is unavailable. Use scoped existing credentials/encryption keys, no guest restore or mount, and capture configs in restricted files or local memory before displaying any comparison. Compare against the current `pct config` or `qm config` (or a trusted pre-failure config for a missing guest). Do not read pending or saved internal snapshot config sections as the current identity.
4. On supported PVE releases (9.3+), compare `meta.uid` in the expected and backed-up config. A differing UID means a different identity even when the VMID and name match; reject that snapshot for automatic recovery. UID is stable across many legitimate migrations and restores; `meta.rtime` can change when registered in a cluster and is not a unique ID, and `ctime` is inherited by clones. A UID match must be considered together with source provenance; it does not prove the originating cluster. Record name, MAC, SMBIOS UUID (QEMU), and timestamp differences as corroboration or review evidence. For pre-9.3 backups without UID, a matching name and additional evidence (such as MACs, SMBIOS UUID, creation metadata or documented lineage) can identify a legacy candidate; keep identity unverified for automatic restore until an operator resolves it. Do not manufacture a guest UID or modify the guest to create one.
5. Compare candidate snapshots individually, from newest to older within a bounded, documented search. Record mismatches, inaccessible and unverified candidates instead of treating the presence of a group as a valid backup. If a guest changed VMID, check explicitly documented historical type/ID mappings and confirmed lineage rather than silently choosing another group. Record the latest eligible identity-matched snapshot and its age; use a defined recovery-point or backup schedule threshold for freshness. Separately record PBS's last recorded integrity verification result/time, encryption key availability and whether all required guest disks/bind mounts/application data are backed up. An identity match is not a successful integrity check or restore test. Missing, stale or failed verification remains visible. Do not initiate backup/verify jobs, prune, sync, or restore during discovery.

Use the bundled local comparator for each candidate after obtaining the appropriate evidence. It reads config files locally, never prints names, UIDs, MACs or raw configuration values, and emits only comparison statuses:

```sh
python3 /path/to/homelab-to-ansible/scripts/verify_pbs_identity.py \
  --guest-type ct --vmid 105 --snapshot ct/105/2026-12-01T00:00:00Z \
  --live-config /private/discovery/current.conf --backup-config /private/discovery/backup.conf \
  --source-confirmed
```

Pass --source-confirmed only when independent domain, repository and namespace/backup provenance have been established. The comparator validates the expected type/VMID, compares UID and corroborating fields, and distinguishes matched (exit 0), mismatch (exit 1), and unverified or legacy candidate (exit 2). It performs no API or backup reads itself and does not establish integrity. For a documented historical VMID, use the confirmed historical group ID for the comparison and record how it maps to the current guest. Protect input files and don't put them in Git.

Record backup coverage per guest in the audit and recovery records, including the exact candidate source, full snapshot identifier/time, identity comparison status, integrity status and age, key/data coverage and restore-test status. Include the comparator or an equivalent tested implementation in the generated Ansible repository so the audit and recovery preflight can run independently of the installed skill. Exercise fixtures for reused VMIDs with different UIDs, matching UIDs, shared/unconfirmed namespaces, and legacy snapshots. Keep fixture configs synthetic and suppress sensitive task output. Require a reviewed, identity-appropriate snapshot and explicit restore authorization before running restoration. Never automatically pass a version-specific identity-mismatch override to bypass PVE safeguards. When the original guest or UID is unavailable, retain the uncertainty and require an operator to approve the candidate.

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
- [Proxmox container CLI implementation](https://github.com/proxmox/pve-container/blob/master/src/PVE/CLI/pct.pm)
- [PVE guest identity and backup configuration](https://github.com/proxmox/pve-docs/blob/master/vzdump.adoc)
- [PBS backup groups and namespaces](https://pbs.proxmox.com/docs/terminology.html)
- [PBS backup client commands](https://pbs.proxmox.com/docs/command-syntax.html)
- [PBS integrity verification](https://pbs.proxmox.com/docs/maintenance.html)
