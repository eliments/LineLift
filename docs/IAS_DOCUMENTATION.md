# Information Assurance and Security (IAS) Documentation

## 1. Security Architecture Overview
LineLift implements defense-in-depth security controls across authentication, audit logging, static code analysis, and supply-chain verification.

## 2. Cryptographic Audit Trail (HMACAuditLog)
- **Module:** src/linelift/security/audit.py
- **Threat Mitigated:** Log tampering, unauthorized modification, undetected deletion, and repudiation.
- **Mechanism:** Each event is signed with HMAC-SHA256 using LINELIFT_AUDIT_SECRET and chained to the previous entry prev_hash.
- **Verification:** HMACAuditLog.verify_chain() uses constant-time comparison via hmac.compare_digest and is exposed in the About view and 	ests/test_security_audit.py.

## 3. Structured Security Event Logging & PII Redaction
- **Modules:** src/linelift/security/events.py, src/linelift/security/logging_config.py
- **Controls:** Standardized security event taxonomy, rotating file handlers, and redaction of passwords, tokens, and secrets before persistence.

## 4. Authentication & Session Safeguards
- **Brute-Force Mitigation:** Lockout timer (login_lock_until) after 5 consecutive failed sign-in attempts.
- **Session Expiry Handling:** Background polling detects 401 Unauthorized, clears tokens, and resets navigation to login.

## 5. SAST & Supply-Chain Integrity
- **Static Analysis:** Bandit (0 Medium/High issues) and pip-audit enforced in CI.
- **Release Integrity:** SHA-256 checksums published in dist/SHA256SUMS.txt.
