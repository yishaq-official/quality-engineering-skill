# Encryption and Data Protection

## Purpose and Scope

Encryption and data protection ensure sensitive information remains **confidential, intact, and appropriately minimized** both while moving across networks and while stored on disk or in databases.

A quality engineer must preserve critical technical distinctions, use established cryptographic primitives rather than custom schemes, and clearly separate **source-code-verifiable controls** from **deployment-level infrastructure assumptions**.

---

## Critical Conceptual Distinctions

Never confuse these mechanisms during review or remediation:

| Mechanism | Purpose | Reversible? | Appropriate Use |
| :--- | :--- | :--- | :--- |
| **Encoding** (`Base64`, `hex`, URL encoding) | Data representation/transport compatibility | Yes (no secret key) | Never a security control; provides zero confidentiality |
| **Hashing** (`SHA-256`, `SHA-512`) | Integrity verification, deterministic fingerprints, high-entropy token digests | No (one-way) | Verifying file/webhook integrity, hashing API/reset tokens |
| **Password Hashing** (`Argon2id`, `bcrypt`, `scrypt`) | Slow, salted, memory-hard credential verification | No (one-way) | User passwords only (see [authentication.md](./authentication.md)) |
| **Encryption** (`AES-256-GCM`, `ChaCha20-Poly1305`, TLS) | Confidentiality + authenticity (AEAD) | Yes (with key) | Sensitive data at rest or in transit that must later be read |

**Core truth:** Encryption without sound key management provides only an illusion of security. Hardcoding an encryption key alongside encrypted database rows protects against neither source-code leaks nor full system compromise.

---

## Key Protection Domains

### 1. Encryption in Transit (TLS / HTTPS)
- External user traffic, OAuth callbacks, webhooks, and internal service-to-service communication crossing untrusted or shared networks should use TLS 1.2+ (preferring TLS 1.3).
- **Code-level flaws to check:**
  - Explicitly disabling certificate verification (`rejectUnauthorized: false` in Node, `verify=False` in Python `requests`, `InsecureSkipVerify: true` in Go)—this enables trivial Man-in-the-Middle attacks.
  - Hardcoded `http://` endpoints for external APIs or auth redirects.
- **Deployment-dependent checks:** Reverse-proxy/ingress TLS termination, cipher suites, HSTS preload, and automated certificate renewal/expiration monitoring cannot be confirmed from application source code alone.

### 2. Encryption at Rest and Key Management
- **Proportionality and threat model:** Choose encryption scope based on what threat you are defending against rather than encrypting every database column reflexively:
  - *Disk / TDE encryption* protects against physical media or snapshot-volume theft when access is restricted, but transparent DB users and read replicas still see plaintext.
  - *Application-level / envelope encryption* (AEAD such as AES-GCM or KMS-managed data keys) protects specific high-sensitivity secrets/fields (OAuth refresh tokens, webhook secrets, tax/government IDs) even in DB dumps or read replicas—**but does not protect against a compromised application server or leaked KMS permissions**, and breaks normal SQL indexing, sorting, and range queries (requiring keyed HMAC blind indexes if exact-match lookup is needed).
- **Cryptographic & nonce-lifecycle pitfalls:**
  - Broken modes/ciphers: ECB mode (leaks patterns), unauthenticated CBC without HMAC, RC4, DES/3DES, and static/reused IVs or nonces with GCM/CTR (reusing a nonce under the same key breaks AES-GCM confidentiality and authentication completely).
  - **Random nonce limits (NIST SP 800-38D):** With random 96-bit nonces, AES-GCM is limited to **$2^{32}$ encryptions per key** before collision risk becomes unacceptable. High-volume workloads must rotate keys / generate per-record data keys via KMS envelope encryption (or use a 192-bit-nonce AEAD such as XChaCha20-Poly1305) rather than relying on one long-lived static key.
  - **Key rotation & backup coupling:** Prefix ciphertexts with a `key_id`/version so keys can rotate without breaking old records, and ensure backup/disaster-recovery plans preserve access to historical KMS/decryption keys needed to restore older backups. Prefer vetted KMS/envelope SDKs over building custom key-wrapping flows.

### 3. Data Minimization, PII, and Lifecycle Hygiene
- **Collect and retain only what is needed:** Every unnecessary PII field stored increases breach liability.
- **Temporary files & exports:** Write sensitive intermediate data with restrictive permissions (`0o600`), never predictable world-readable `/tmp` names, and remove reliably in `finally`/cleanup blocks.
- **Accidental exposure:** Exclude sensitive fields (passwords, tokens, SSNs, raw secrets) from API DTOs, error traces, analytics payloads, and browser caching (`Cache-Control: no-store` on sensitive responses).
- **Deletion:** Account/data deletion requirements should remove or cryptographically shred sensitive user data across primary tables, attachments, and caches as required by policy (noting backup retention trade-offs honestly).

---

## How to Investigate Cryptography and Data Protection

1. **Search for explicit crypto usage and TLS overrides:** Inspect `crypto`, `cryptography`, `bcrypt`, `jwt`, `rejectUnauthorized`, `InsecureSkipVerify`, `verify=False`, `AES`, `MD5`, `SHA1`.
2. **Trace where keys and IVs/nonces come from:** Every AEAD encryption call must generate a fresh CSPRNG nonce/IV per encryption operation and store it alongside the ciphertext.
3. **Trace sensitive data fields (PII/tokens):** Follow them from ingestion -> DB storage -> API responses -> logs -> temporary files.
4. **Separate code from infra:** When TLS termination or disk encryption is handled by AWS/Cloudflare/Nginx outside the repo, record it as an unverified deployment dependency rather than claiming it is verified or broken.

---

## Practical Example: Static IV & Unauthenticated AES vs. Authenticated Encryption (AEAD)

### Flawed Implementation (Python)

```python
from Crypto.Cipher import AES

STATIC_IV = b"1234567890123456"
KEY = b"hardcoded_32_byte_encryption_key"

def encrypt_token(plaintext: bytes) -> bytes:
    # Reused IV + unauthenticated CBC + hardcoded key!
    cipher = AES.new(KEY, AES.MODE_CBC, iv=STATIC_IV)
    pad_len = 16 - (len(plaintext) % 16)
    return cipher.encrypt(plaintext + bytes([pad_len] * pad_len))
```

**Why it is flawed:** Hardcoded key in source code, static IV leaks identical plaintexts/prefixes, and unauthenticated CBC mode allows ciphertext tampering and padding-oracle vulnerabilities.

### Improved Implementation (Python `cryptography` / AEAD)

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_token(key: bytes, plaintext: bytes, associated_data: bytes) -> bytes:
    """Encrypt with AES-256-GCM using a fresh 96-bit CSPRNG nonce per message."""
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, associated_data)
    return nonce + ciphertext  # prefix version/key_id in production for rotation
```

*(In production, prefer managed KMS envelope encryption or a vetted key-rotation wrapper that prefixes a `key_id`/version and rotates keys well before the $2^{32}$ random-nonce limit per key; never commit keys to source, and bind `associated_data` such as `user_id` or `record_id` to prevent ciphertext transplantation.)*

**Why it is appropriate:** Uses authenticated encryption (confidentiality + tamper detection), generates a fresh 96-bit CSPRNG nonce per encryption, binds contextual AAD, and accepts the key from managed configuration.

**How to verify:** Unit-test round-trip decryption, verify identical plaintexts produce distinct ciphertexts, verify bit-flips in ciphertext or mismatched `associated_data` fail authentication (`InvalidTag`), and verify key-length validation.

---

## Common False Positives

- **Flagging MD5 or SHA-1 for non-security checksums/ETags/cache keys:** Weak hashes are dangerous for passwords, signatures, and collision-sensitive integrity checks, but benign for non-adversarial UI cache-busting (though SHA-256 is just as easy for new code).
- **Flagging `verify=False` inside local test suites targeting self-signed mock servers:** Distinguish test-only fixtures from production HTTP clients.
- **Assuming missing TLS config in app code means HTTP is used in production:** Many apps run behind TLS-terminating reverse proxies/load balancers; report as deployment-dependent verification needed rather than confirmed plaintext transport.

---

## Related References

- [authentication.md](./authentication.md) — Password hashing (Argon2id/bcrypt) and token verification.
- [secrets-management.md](./secrets-management.md) — Key storage, rotation, and preventing credential leaks.
- [secure-configuration.md](./secure-configuration.md) — Transport headers and deployment-level configuration hygiene.
