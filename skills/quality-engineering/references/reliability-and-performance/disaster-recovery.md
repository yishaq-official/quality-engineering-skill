# Disaster Recovery and Resilience

## Purpose and Scope

Disaster recovery (DR) ensures an application can **recover critical data and resume service within acceptable loss and downtime limits** after catastrophic events (accidental `DROP TABLE`/bad migration, storage failure, ransomware, region outage, or corrupted deployment).

**Critical evidence rule:** Never claim backups are reliable merely because a backup script, cron schedule, or cloud snapshot flag exists in configuration. **Actual periodic restoration testing** is the decisive evidence of recoverability—and runtime backup/restore posture is almost always **deployment-dependent**.

---

## Core Disaster Recovery Concepts

### 1. RPO and RTO (Proportionality Anchors)
- **Recovery Point Objective (RPO):** Maximum acceptable period of data loss measured in time (e.g., 5 minutes via continuous WAL archiving vs. 24 hours via nightly dumps).
- **Recovery Time Objective (RTO):** Maximum acceptable downtime to restore service after an incident.

Evaluate backup and failover designs strictly against realistic RPO/RTO needs: an internal analytics dashboard tolerates a 24-hour RPO and 4-hour RTO; a payment ledger does not.

### 2. Backup Hygiene and Failure Modes
Common ways "existing" backups silently fail when actually needed:
- **Same credentials/blast radius:** Backups stored in the same account, bucket, or writable server where an attacker or mistaken `terraform destroy` can delete both production data and backups. Backups need **access isolation / immutability (Object Lock / separate account)**.
- **Unencrypted or unverified dumps:** Backups containing PII/secrets must be encrypted at rest with keys stored separately from the dump; dump scripts ignoring exit codes (`pg_dump ... || true`) can silently store empty 0-byte files!
- **Missing schema/key dependencies:** Restoring a database backup without the matching encryption keys (KMS/secret backups) or object-storage attachments leaves data unreadable or inconsistent.
- **Untested restores:** Backup files corrupted by partial writes, missing extensions, or outdated engine versions are frequently discovered only during an outage.

### 3. Code-Level Recoverability Helpers
Even when infrastructure handles snapshots, application code influences recoverability:
- **Reversible / safe data migrations:** Avoid irreversible destructive drops (`DROP COLUMN`, `TRUNCATE`) in the same deployment as schema switches; back up or retain legacy columns briefly during cutover.
- **Idempotent replay / reconciliation:** Event logs, webhooks, or outbox tables that support safe replay help rebuild derived state after partial outages.
- **Soft-delete / audit retention where legally/operationally needed:** Prevents one accidental click from permanently erasing critical tenant records (balanced against GDPR/deletion obligations).

---

## How to Investigate Disaster Recovery Posture

1. **Determine whether the system holds critical persistent state:** Stateless frontends or static sites do not need database backup strategies—focus on reproducible builds and versioned deployments instead.
2. **Inspect repository artifacts if available:** Check IaC (`terraform`, `helm`, `docker-compose`), backup scripts, retention policies, and migration practices.
3. **Check backup script error handling and secret isolation:** Look for `set -euo pipefail`, exit-code checks, encryption, and offsite destination config.
4. **Report deployment gaps honestly:** When only application source code is present (no infrastructure/runbook/restore-test logs), explicitly note that RPO/RTO, backup execution, encryption, and restoration testing **cannot be verified from source code**.

---

## Practical Example: Silent Failing Backup Script vs. Verified Backup Discipline

### Flawed Backup Script (Shell)

```bash
#!/bin/bash
pg_dump $DATABASE_URL | gzip > /var/backups/db-$(date +%F).sql.gz
```

**Why it is flawed:**
1. Without `set -euo pipefail`, if `pg_dump` fails (auth error, connection timeout), `gzip` still exits `0` and overwrites/creates a corrupt near-empty `.sql.gz` file!
2. Stores unencrypted database dump locally on the same host (single point of failure / ransomware risk).
3. No retention cleanup (fills disk) and no restore verification.

### Improved Script Pattern

```bash
#!/usr/bin/env bash
set -euo pipefail

# Stream dump with strict pipeline failure propagation, encrypt, and upload to isolated immutable storage
# Pair with scheduled automated restore tests into an isolated staging DB (e.g., weekly pg_restore + sanity query)
```

*(Alongside documented RPO/RTO targets, separate secret/key backup procedures, and periodic automated restore verification.)*

---

## Common False Positives

- **Failing an application source-code PR for lacking Terraform/RDS backup rules when infra lives in a separate repo:** Mark backup/restore posture as `Unverified / Deployment-dependent` rather than falsely claiming backups are missing.
- **Demanding active-active multi-region failover for a small regional app:** Multi-region active-active introduces severe data-consistency and cost complexity; single-region automated snapshots + tested restore or warm standby fits far more workloads.

---

## Related References

- [data-integrity.md](../database/data-integrity.md) — Schema constraints and avoiding irreversible data corruption.
- [encryption-and-data-protection.md](../security/encryption-and-data-protection.md) — Encrypting backups and protecting recovery keys.
- [resilience-and-fault-tolerance.md](./resilience-and-fault-tolerance.md) — Runtime failure containment and graceful degradation.
