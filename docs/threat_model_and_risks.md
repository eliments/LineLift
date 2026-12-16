# LineLift – Threat Model and Risk Assessment

**Project:** LineLift – Queue and Appointment Management System
**Document:** Threat Model and Risk Assessment
**Prepared:** December 17, 2026
**Scope:** Application security, user data protection, authentication, authorization, database security, and backup and recovery.

---

## 1. Introduction

This document identifies the security threats and risks affecting LineLift, a queue and appointment management system designed to help students and office personnel manage service queues, appointments, and office operations.

The purpose of this threat model is to identify the system's important assets, possible attackers, trust boundaries, security weaknesses, and existing safeguards. It also evaluates the likelihood and impact of identified threats and recommends additional measures to reduce the remaining risks.

The assessment is based on the existing application source code, configuration, database implementation, and available automated tests.

## 2. System Overview

LineLift provides the following main functions:

- Student registration and authentication.
- Queue ticket creation, viewing, and cancellation.
- Appointment booking, checking in, and cancellation.
- Staff queue management and walk-in ticket issuance.
- Office capacity and calendar management.
- Administrative account management.
- Reports and queue performance monitoring.
- SQLite database storage and backup and restore utilities.

The application uses a Flask backend, a Flet-based frontend, and an SQLite database. Authentication uses JSON Web Tokens (JWT), passwords are stored using bcrypt hashes, and confidential contact information is encrypted using Fernet.

## 3. System Assets and Data Classification

The following assets require protection:

| Asset | Description | Classification |
|---|---|---|
| User credentials | Password hashes and authentication information | Confidential |
| Student information | Student names, usernames, and student IDs | Confidential |
| Contact information | Encrypted user contact details | Highly Confidential |
| Queue records | Ticket numbers, student information, office, and service details | Confidential |
| Appointment records | Booking dates, times, student IDs, and appointment status | Confidential |
| User roles | Student, staff, administrator, and auditor permissions | Internal |
| JWT tokens | Authentication and session-related information | Confidential |
| Encryption keys | FIELD_KEY and other application secrets | Highly Confidential |
| Database files | SQLite database and its stored records | Confidential |
| Audit records | Security and application activity records | Internal/Confidential |
| Backup files | Copies of the application database | Confidential |

The application stores some personal information, including names and student IDs, directly in the SQLite database. Contact information is encrypted, while passwords are stored as hashes rather than plaintext.

## 4. Threat Actors

The following actors may pose threats to LineLift:

1. **Unauthorized user** – A person attempting to access the system without a valid account.
2. **Malicious student or user** – An authenticated user attempting to access another user's records or perform unauthorized actions.
3. **Compromised staff account** – A staff account used by an unauthorized person to access office information or manage queues.
4. **Malicious insider** – An authorized employee or administrator misusing their assigned permissions.
5. **External attacker** – An attacker attempting to exploit application weaknesses, steal credentials, or disrupt system availability.
6. **Local device attacker** – A person who obtains unauthorized access to the computer or storage location containing the application database, backup files, or secrets.

## 5. Data Flow and Trust Boundaries

### 5.1 Main Data Flow

The basic LineLift data flow is:

1. A student or staff member interacts with the frontend.
2. The frontend sends requests to the Flask backend.
3. The backend validates requests and checks authentication and permissions.
4. Authorized operations access or update the SQLite database.
5. The backend returns the appropriate response to the frontend.
6. Database backup utilities create and verify backup or restored database files.

### 5.2 Trust Boundaries

| Boundary | Description | Main Security Concern |
|---|---|---|
| TB-01: User to frontend | Users provide credentials and application inputs | Untrusted input and unauthorized access |
| TB-02: Frontend to backend | Requests are sent to the Flask API | Authentication, authorization, and request validation |
| TB-03: Backend to database | Application services read and write SQLite records | Data confidentiality and integrity |
| TB-04: Backend to secret configuration | Application reads encryption and authentication secrets from environment variables | Secret exposure or loss |
| TB-05: Database to backup storage | Database information is copied into backup files | Unauthorized access, corruption, and data loss |

The development configuration uses local application endpoints. If LineLift is deployed across a network, HTTPS/TLS and appropriate network access controls must be configured.

## 6. STRIDE Threat Analysis

STRIDE is used to classify possible security threats.

| STRIDE Category | Possible Threat | Potential Impact |
|---|---|---|
| Spoofing | An attacker uses stolen credentials or a stolen JWT | Unauthorized account access |
| Tampering | An attacker modifies database records or audit entries | Incorrect or manipulated information |
| Repudiation | A user denies performing an important action | Difficulty investigating incidents |
| Information Disclosure | Student records or contact information are exposed | Privacy violation |
| Denial of Service | Repeated requests or login attempts disrupt availability | Users cannot access services |
| Elevation of Privilege | A user obtains permissions beyond their assigned role | Unauthorized administrative operations |

## 7. Risk Assessment Methodology

Each identified risk is evaluated using two factors:

**Likelihood**

| Score | Meaning |
|---|---|
| 1 | Rare |
| 2 | Unlikely |
| 3 | Possible |
| 4 | Likely |
| 5 | Almost Certain |

**Impact**

| Score | Meaning |
|---|---|
| 1 | Negligible |
| 2 | Minor |
| 3 | Moderate |
| 4 | Major |
| 5 | Severe |

The risk score is calculated using:

**Risk Score = Likelihood × Impact**

### Risk Rating

| Score | Rating |
|---|---|
| 1–4 | Low |
| 5–9 | Medium |
| 10–16 | High |
| 17–25 | Critical |

The scores below are qualitative assessment estimates, not measured incident probabilities. They represent the potential risk before considering the listed safeguards. Remaining weaknesses are discussed separately.

## 8. Risk Register

### R-01: Exposure of Demo Account Credentials

- **STRIDE:** Spoofing
- **Likelihood:** 5
- **Impact:** 5
- **Risk Score:** 25 – Critical
- **Description:** The authentication module contains predefined demo accounts with hardcoded credentials. Demo account seeding is enabled by default in the configuration. If these accounts remain enabled in a deployed environment, unauthorized users may use their known credentials to access the system.
- **Existing Controls:**
  - Passwords are hashed using bcrypt.
  - The application supports disabling demo account seeding through `LINELIFT_SEED_DEMO=0`.
  - Authentication includes login throttling.
- **Remaining Weakness:** Demo credentials must not remain available in production. Password hashing does not prevent someone from using a known demo password. Although demo seeding can be disabled through configuration, this setting must be explicitly configured before production deployment.
- **Recommended Treatment:** Disable demo seeding in production, remove or replace default credentials, and require secure initial account setup.
- **Related Evidence:** `backend/linelift/auth.py`, `backend/config.py`, `backend/tests/test_auth_rbac.py`.

### R-02: Unauthorized Access to Student Records

- **STRIDE:** Information Disclosure
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** An authenticated student may attempt to access another student's queue tickets or appointments by manipulating record identifiers or API requests.
- **Existing Controls:**
  - Ticket ownership is checked by the backend.
  - Appointment ownership is checked by the backend.
  - Unauthorized access to another user's records returns a generic not-found response.
- **Remaining Weakness:** Ownership protections must remain enforced across every endpoint that handles personal records.
- **Recommended Treatment:** Continue testing ownership checks for all record-related endpoints and review new endpoints before release.
- **Related Evidence:** `backend/linelift/queue_service.py`, `backend/linelift/appointment_service.py`, `backend/tests/test_queue.py`, `backend/tests/test_appointments.py`.

### R-03: Privilege Escalation Through Unauthorized API Access

- **STRIDE:** Elevation of Privilege
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** A user may attempt to perform operations outside their assigned role, such as a student accessing staff functions or a staff member changing administrative settings.
- **Existing Controls:**
  - Backend role-based access control.
  - Server-side permission checks.
  - Staff office restrictions.
  - Active account verification.
- **Remaining Weakness:** Every newly introduced protected route must use the appropriate backend permission checks.
- **Recommended Treatment:** Maintain centralized permission checks and add authorization tests whenever protected endpoints are introduced.
- **Related Evidence:** `backend/linelift/rbac.py`, `backend/tests/test_auth_rbac.py`.

### R-04: Exposure of Personal Information Stored in SQLite

- **STRIDE:** Information Disclosure
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** The SQLite database contains personal information, including names and student IDs. A person who obtains unauthorized access to the database file may read these records.
- **Existing Controls:**
  - Contact information is encrypted using Fernet before being stored in the database.
  - The application requires a valid `FIELD_KEY` for contact encryption and decryption.
  - Passwords are stored as bcrypt hashes rather than plaintext.
  - Backend role-based permissions restrict access to protected application records.
  - Contact information can be masked when displayed.
- **Remaining Weakness:** The entire SQLite database is not encrypted by the application. Names and student IDs remain stored as ordinary database values.
- **Recommended Treatment:** Restrict database file permissions, protect the host computer, secure backup locations, and evaluate full-database encryption if required by the deployment environment.
- **Related Evidence:** `backend/linelift/sqlite_repo.py`, `backend/linelift/encryption.py`, `backend/tests/test_auth_rbac.py`.

### R-05: Encryption Key Exposure or Loss

- **STRIDE:** Information Disclosure / Denial of Service
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** The `FIELD_KEY` environment variable is required to encrypt and decrypt confidential contact information. If the key is exposed, encrypted contact information may be compromised. If the key is lost, previously encrypted information may become inaccessible.
- **Existing Controls:**
  - Encryption uses Fernet.
  - The application requires a valid encryption key.
  - The encryption module does not silently fall back to plaintext storage.
- **Remaining Weakness:** Secure key storage, key recovery, and key rotation must be handled outside the encryption module. Database backups alone do not guarantee recovery if the required key is lost.
- **Recommended Treatment:** Store encryption keys separately from database backups, restrict access to secrets, and maintain a protected key recovery procedure.
- **Related Evidence:** `backend/linelift/encryption.py`, `backend/config.py`, `backend/tests/test_auth_rbac.py`.

### R-06: Brute-Force Login Attempts

- **STRIDE:** Spoofing
- **Likelihood:** 3
- **Impact:** 4
- **Risk Score:** 12 – High
- **Description:** An attacker may repeatedly attempt different passwords to gain access to an account.
- **Existing Controls:**
  - Login throttling after five failed attempts.
  - Initial lockout period of 60 seconds.
  - Escalating lockout duration.
  - bcrypt password hashing.
  - Password length and common-password blocklist validation for new accounts.
- **Remaining Weakness:** The login throttle is maintained in application memory. It is not a persistent or distributed rate-limiting mechanism and may reset when the application restarts.
- **Recommended Treatment:** Consider persistent or shared rate limiting for a multi-process deployment and monitor repeated failed login attempts.
- **Related Evidence:** `backend/linelift/auth.py`, `backend/tests/test_auth_rbac.py`.

### R-07: JWT Theft or Unauthorized Session Use

- **STRIDE:** Spoofing
- **Likelihood:** 3
- **Impact:** 4
- **Risk Score:** 12 – High
- **Description:** If an attacker obtains a valid JWT, the attacker may attempt to use it to access protected API endpoints.
- **Existing Controls:**
  - JWT access tokens expire after 15 minutes.
  - The frontend stores the active token in the API client's memory.
  - Authenticated API requests send the token through the Authorization Bearer header.
  - The frontend clears the token when the user logs out.
  - The backend checks the current user's account status and supports token revocation.
- **Remaining Weakness:** A stolen token may still be usable until it expires or is rejected through revocation and account-status checks. Token storage and transmission must also be protected.
- **Recommended Treatment:** Protect client-side token storage, use HTTPS in network deployments, and maintain appropriate token revocation checks.
- **Related Evidence:** `backend/config.py`, `backend/linelift/rbac.py`, `backend/tests/test_auth_rbac.py`.

### R-08: Database Corruption or Data Loss

- **STRIDE:** Tampering / Denial of Service
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** Hardware failure, unexpected shutdown, file corruption, or accidental deletion may damage the database or make stored queue and appointment records unavailable.
- **Existing Controls:**
  - SQLite transactions protect database write operations.
  - The repository uses `BEGIN IMMEDIATE` to acquire a write lock before performing write operations.
  - Failed transactions are rolled back, while successful transactions are committed.
  - Foreign-key enforcement is enabled in SQLite.
  - WAL mode is enabled for file-based databases.
  - Backup utilities use SQLite's backup API.
  - Backup and restored databases are checked using `PRAGMA integrity_check`.
- **Remaining Weakness:** The backup utility does not automatically schedule backups, store copies off-site, or switch the live application to a restored database.
- **Recommended Treatment:** Establish a regular backup schedule, secure backup storage, and a documented restoration procedure.
- **Related Evidence:** `backend/linelift/sqlite_repo.py`, `backend/linelift/backup.py`, `backend/tests/test_backup.py`.

### R-09: Unauthorized Modification or Tampering of Audit Records

- **STRIDE:** Tampering / Repudiation
- **Likelihood:** 3
- **Impact:** 4
- **Risk Score:** 12 – High
- **Description:** An attacker with access to audit-log files or the audit secret may attempt to modify, remove, or forge audit records.
- **Existing Controls:**
  - The project includes an HMAC-SHA256 audit-log component.
  - The component supports previous-entry hash chaining and full-chain integrity verification.
  - Constant-time signature comparison is used when verifying audit entries.
  - The About view uses the component to check the integrity of the audit log.
  - Integration with all queue, appointment, account, and administrative operations has not been established.
- **Remaining Weakness:** The audit log is tamper-evident, not tamper-proof. Local access to the log and secret may allow an attacker to alter or recreate records. Removing the newest entries may not necessarily be detected by the remaining chain.
- **Recommended Treatment:** Restrict audit-file access, protect the audit secret separately, and consider external or centralized log storage with independent retention.
- **Related Evidence:** `src/linelift/security/audit.py`.

### R-10: SQL Injection and Malicious Input

- **STRIDE:** Tampering
- **Likelihood:** 2
- **Impact:** 5
- **Risk Score:** 10 – High
- **Description:** An attacker may submit specially crafted input to manipulate database queries or cause unexpected application behavior.
- **Existing Controls:**
  - SQLite queries use bound parameters for user-supplied values.
  - Validation functions check input types, lengths, and formats.
  - Request bodies must be JSON objects.
  - The backend restricts request size.
- **Remaining Weakness:** New database queries and input-handling functions must continue following the same secure practices.
- **Recommended Treatment:** Use parameterized SQL for every user-controlled database value and test validation on newly introduced endpoints.
- **Related Evidence:** `backend/linelift/sqlite_repo.py`, `backend/linelift/validation.py`, `backend/config.py`.

### R-11: Denial of Service Through Excessive Requests

- **STRIDE:** Denial of Service
- **Likelihood:** 3
- **Impact:** 4
- **Risk Score:** 12 – High
- **Description:** Repeated or excessive requests may consume application resources and make queue and appointment services unavailable.
- **Existing Controls:**
  - Maximum request body size of 64 KB.
  - Login throttling.
  - Database transaction handling.
- **Remaining Weakness:** The current configuration does not establish a comprehensive rate limit for every API endpoint or a production-grade denial-of-service protection service.
- **Recommended Treatment:** Consider API-wide rate limiting, request monitoring, and infrastructure-level protections when deployed beyond local development.
- **Related Evidence:** `backend/config.py`, `backend/linelift/auth.py`.

### R-12: Backup File Exposure

- **STRIDE:** Information Disclosure
- **Likelihood:** 3
- **Impact:** 5
- **Risk Score:** 15 – High
- **Description:** Backup files contain copies of the database and may expose personal information if stored in an unsecured folder or shared with unauthorized people.
- **Existing Controls:**
  - Backup creation uses SQLite's backup API.
  - Existing backup destinations are not overwritten.
  - Backup integrity is verified.
  - Restore operations reject existing destinations rather than overwriting them.
- **Remaining Weakness:** The backup utility does not encrypt backup files or manage their storage permissions. It also does not protect the encryption key automatically.
- **Recommended Treatment:** Store backups in access-restricted locations, protect them with appropriate storage encryption, and keep encryption keys separately secured.
- **Related Evidence:** `backend/linelift/backup.py`, `backend/tests/test_backup.py`.

## 9. Existing Security Controls Summary

The following security controls are implemented in the current LineLift codebase:

| Security Area | Implemented Control |
|---|---|
| Authentication | JWT-based authentication |
| Password storage | bcrypt password hashing |
| Password requirements | Minimum length and common-password blocklist |
| Login protection | Failed-login throttling and escalating lockout |
| Authorization | Role-based access control |
| Office restrictions | Staff access limited by assigned office |
| Account management | Active-account verification and deactivation |
| Personal information | Fernet encryption for contact information |
| Database operations | Parameterized SQL queries and transactions |
| Input validation | Type, length, date, and integer validation |
| Token management | JWT expiration and revocation |
| Database recovery | SQLite backup and restore utilities |
| Backup verification | SQLite integrity checks |
| Audit integrity | HMAC-SHA256 hash chaining |

## 10. Security Testing Evidence

Automated backend tests provide evidence that several security controls are functioning as intended.

| Test File | Security Function Verified |
|---|---|
| `backend/tests/test_auth_rbac.py` | Authentication, lockout, password validation, JWT expiration, token revocation, permissions, office restrictions, and encrypted contact handling |
| `backend/tests/test_queue.py` | Ticket ownership, queue permissions, and unauthorized cancellation prevention |
| `backend/tests/test_appointments.py` | Appointment ownership, office restrictions, booking rules, and permission checks |
| `backend/tests/test_backup.py` | Backup creation, restore, integrity verification, missing files, invalid databases, and overwrite protection |
| `backend/tests/test_sqlite_repo.py` | Database persistence and token revocation storage |

The complete backend automated test suite was executed with:

```powershell
python -m pytest backend/tests -q
```

**Recorded result:** 141 passed.

This result demonstrates that the backend tests passed at the time of execution. It does not establish that every possible security vulnerability has been eliminated.

## 11. Recommended Risk Treatment Priorities

The following actions should be prioritized:

| Priority | Recommended Action |
|---|---|
| Critical | Disable demo account seeding and replace default credentials before production deployment. |
| High | Protect database files and backup copies through appropriate operating-system permissions and secure storage. |
| High | Securely store and recover encryption keys and application secrets. |
| High | Maintain ownership and role checks on all protected backend routes. |
| High | Establish regular database backup and restoration procedures. |
| High | Protect audit logs and their HMAC secret from unauthorized access. |
| Medium | Evaluate persistent rate limiting for production deployment. |
| Medium | Review API request validation and parameterized SQL usage whenever new features are added. |
| Medium | Configure HTTPS/TLS and appropriate network restrictions for network-based deployment. |

## 12. Conclusion

The LineLift system implements several security controls to protect user accounts, personal information, queue records, appointments, and database operations. These include bcrypt password hashing, JWT authentication, role-based access control, encrypted contact information, input validation, database transactions, and backup integrity verification.

Automated backend tests provide evidence for important authentication, authorization, ownership, encryption, and backup functions.

However, certain risks remain. These include default demo credentials, plaintext personal information in the SQLite database, protection of encryption keys, in-memory login throttling, backup storage security, and limitations of local audit-log protection.

The project should therefore be considered a system with implemented security safeguards and identified residual risks, rather than a system guaranteed to be completely secure. The recommended treatments should be considered before production deployment.

## 13. Risk Review Log

**Review Date:** December 17, 2026
**Review Basis:** Existing threat model, current implementation evidence, and automated backend test results.

The original discovery dates were not recorded. The entries below document the risks reviewed on December 17, 2026, rather than claiming that this was their original discovery date.

| Risk ID | Finding During Review | Handling / Current Status |
|---|---|---|
| R-01 | Demo account credentials may be exposed if default accounts remain enabled. | Demo account restrictions are documented. Disabling demo credentials before production remains a priority. |
| R-02 | Unauthorized access to student records remains a concern. | Ownership and access restrictions are implemented and covered by backend tests. Continue reviewing protected routes. |
| R-03 | Users may attempt to access functions beyond their assigned roles. | RBAC permissions and role checks are implemented and tested. Continue permission reviews when adding features. |
| R-04 | Personal information stored in SQLite may be exposed. | Contact information encryption is implemented. Database file protection remains necessary. |
| R-05 | Exposure or loss of encryption keys may compromise protected information. | Encryption is implemented, but secure key storage and recovery procedures remain necessary. |
| R-06 | Repeated login attempts may compromise accounts. | Login throttling and escalating lockout are implemented and tested. Review protection before production deployment. |
| R-07 | Stolen or misused JWTs may allow unauthorized sessions. | Token expiration, revocation, and active-account checks are implemented and tested. Continue protecting tokens and secrets. |
| R-08 | Database corruption or data loss may interrupt operations. | SQLite backup and restore utilities are implemented and tested. Maintain regular backups and test recovery. |
| R-09 | Audit records may be modified or their integrity compromised. | HMAC-SHA256 hash chaining is implemented. Protect the audit secret and log storage. |
| R-10 | Malicious input may affect database operations or application behavior. | Parameterized SQL and input validation are implemented. Continue validating new inputs and routes. |
| R-11 | Excessive requests may make services unavailable. | Request-size limits and login throttling exist. Comprehensive API-wide rate limiting remains recommended. |
| R-12 | Unsecured backup files may expose personal information. | Backup integrity and overwrite protections are implemented and tested. Secure storage and encryption of backup files remain recommended. |

### Review Outcome

The review confirmed that several identified risks have corresponding implemented controls, supported by backend tests. However, implementation of a control does not automatically eliminate its associated risk.

Risks involving demo credentials, encryption-key protection, database and backup storage, and production-level request protection require further attention before production deployment.

The backend test run recorded 141 passing tests. This supports the tested controls but does not establish that all risks have been eliminated.
