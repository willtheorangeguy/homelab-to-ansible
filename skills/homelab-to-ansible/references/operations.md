# Long-term operations and recovery

Build workflows that reflect the discovered lab. For each, document target selection, preconditions, precise commands, any needed operator decisions, approval and downtime, postchecks, rollback or recovery steps, and unsupported actions. Include executable Ansible implementations where enough evidence and module support exist. Use manual runbook steps with verified prerequisites where automation would be unsafe or unsupported.

## Operational entry points

| Workflow | What to implement or document |
| --- | --- |
| Provision new services | Declare resource/guest specs or choose an existing host, validate identity/capacity/topology/image, allocate network/storage and service dependencies, supply secrets, then configure and verify through separate provisioning and in-guest roles. Guest creation requires approval. |
| Update existing services | Version-controlled package/image/application changes with compatible version constraints, preflight/backup review, application-specific upgrade order, migration requirements, limited rollout, health checks and rollback. Isolate routine configuration from updates, restarts and reboots. |
| Audit and drift | A dedicated read-only audit playbook querying selected desired-state properties and producing a sanitized comparison. Report missing, unexpected, changed and unknown/inaccessible resources with evidence. Do not mutate or automatically overwrite desired state. |
| Rebuild a failed guest | Identify original guest and placement, verify backup or recreate from template using declared settings, restore data/identity and secrets, resolve network/storage dependencies, verify health/ownership, cut over only with approval. |
| Migrate workloads | Check destination capacity, CPU/hardware/driver compatibility, device and mount availability, network mappings, storage locality, backup status, service dependency and downtime constraints. For Proxmox consider cluster membership and supported migration modes. Prepare rollback and validate post-migration placement and health. |
| Restore after a host failure | Rebuild management and network/storage prerequisites, identify surviving data and verified backups, select compatible replacement capacity, restore or recreate guests in dependency order, reattach persistent resources, verify applications. Document actions requiring console or manual disk access. |
| Deploy redundant instances | Identify service-level support for clustering, replication, quorum, load balancing, unique identities and failover. Model capacity, placement/failure domains, storage consistency and split-brain risks. Document feasibility, explicit opt-in provisioning and testing. Preserve single-instance behavior until the user approves changes. |
| Verification | Check expected network access, services, versions, mounts, device availability, application health, backup status and dependency connectivity using read-only operations and safe output. Distinguish an absent/unreachable component from failed verification. |

Audit tasks should use field-selected info/stat/service or version-compatible read-only API modules. Guard native queries with accurate changed_when and no side effects. Compare parsed/normalized non-secret observed fields to declared values; avoid comparing all transient state, generated IDs or secret values. Emit a useful report and configurable distinction between drift and query failures. Keep raw audit output out of Git and strip sensitive fields before printing. Authorized safe check-mode results may supplement the audit, but unsupported modules need explicit comparison or a documented gap.

## Test plan for each service

Maintain a service-level test matrix in docs/test-plan.md linked to coverage. For each service, specify a proposed disposable VM/LXC, container, or other appropriate isolated environment, base image/OS and platform, CPU/memory/storage and specialized hardware needs, networking, upstream and downstream dependencies, test-safe credentials and representative non-production data, and criteria for success. Validate provisioning, initial configuration, service health, repeat convergence/idempotence, update path as appropriate, backup/restore, and cleanup. For sensitive or hardware-constrained workloads, identify parts that can be simulated and what needs a representative approved environment.

Use isolated storage, addresses, DNS names and credentials; protect the production inventory from accidental targeting. Avoid contacting production services or binding production data during a test. Include expected results, commands, and observed status (planned, passed, failed, blocked). Do not create, start, delete or alter guests or external test resources without user authorization.

## Git and CI

Provide a repeatable local validation entry point and a CI workflow suited to the user's existing CI provider, such as Gitea Actions, GitHub Actions, GitLab CI or another supported system, where the platform is known. Use vetted dependencies, pinned controller/collection versions, a static fixture inventory, fake secret values and no production credentials for routine YAML, syntax, lint, dependency and targeting checks. Review inventory plugins, lookups and custom dependencies for side effects. Ensure normal CI never makes live API/SSH calls or automatically deploys. If the provider is unknown, document portable commands and how to wire them into a runner. Keep any optional live audit or deployment jobs separately authorized, manually triggered, limited in scope and secret-aware. Do not enable or register runners or change external repositories during discovery.

## Recover without the management plane

Identify whether the Git forge, Ansible controller, identity provider, DNS, secrets store, VPN, backup catalog or monitoring system is hosted within the lab it manages. Build a dependency graph and documented bootstrap sequence that breaks cycles. Record single points of failure, impact, current backup/redundancy evidence and possible mitigations for review.

Provide a recovery path using a separate workstation or disposable controller with a copy of the private infrastructure repository, pinned or independently retrievable dependency artifacts, necessary offline secrets/recovery key references, SSH/TLS trust, console access and backup locations. Document how to reach critical machines without relying on the lab's normal VPN/DNS/identity/forge/controller; use verified manual bootstrap inputs only as authorized. Describe recovery order for those prerequisites, infrastructure, persistent data, applications, and verification. Record which prerequisites still need an independently stored copy or user action. Do not claim controller-independent recovery if the required artifacts, credentials or backups have not been verified.

## Resume and refresh

Keep the repository's progress checklist and coverage records current with per-system status, completed phase work, evidence dates/sources, implementation paths, validation outcomes, pending inputs and approved actions. At a new session, read AGENTS.md, progress, and inventory/coverage, re-establish live authorization as needed, inspect existing changes, and continue the remaining work. On drift refresh, retain intended configuration unless the user chooses to adopt observed changes. Record new/removed/modified/unreachable components, proposed code changes and the remaining review decisions. Re-running discovery is safe and should never silently remove a resource from desired state due to an unavailable endpoint.
