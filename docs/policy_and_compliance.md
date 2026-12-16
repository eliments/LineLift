# LineLift – Information Security Policy and Compliance

**Project:** LineLift – Queue and Appointment Management System  
**Document:** Information Security Policy and Compliance  
**Prepared:** December 17, 2026  
**Scope:** User accounts, personal information, application security, database protection, access control, and data privacy compliance.

---

## 1. Introduction

This document establishes the information security policies and data protection practices applicable to the LineLift Queue and Appointment Management System.

LineLift processes information belonging to students and office personnel, including account details, student identifiers, queue records, appointment information, and contact details. Because the system handles personal information, appropriate safeguards are necessary to protect confidentiality, integrity, and availability.

This policy identifies the security rules that should guide the development, operation, and maintenance of LineLift. It also describes existing technical controls and additional practices recommended for deployment.

## 2. Objectives

The objectives of this policy are to:

1. Protect personal and confidential information stored and processed by LineLift.
2. Prevent unauthorized access to application accounts and records.
3. Ensure users can only perform actions permitted by their assigned roles.
4. Protect passwords, authentication tokens, encryption keys, and database files.
5. Maintain the integrity and availability of queue and appointment records.
6. Establish appropriate backup, recovery, and incident-handling procedures.
7. Support compliance with the Philippine Data Privacy Act of 2012 (Republic Act No. 10173).

## 3. Scope and Responsibilities

This policy applies to the following system users and personnel:

- **Students:** Must protect their login credentials and use the system only for their own permitted transactions.
- **Staff:** Must access only the information and functions required for their assigned office responsibilities.
- **Administrators:** Must manage accounts and system settings responsibly and protect administrative credentials.
- **Auditors:** Must use authorized access for reviewing system information and must maintain confidentiality.
- **Developers and system operators:** Must protect application secrets, database files, backups, and development or deployment environments.

All individuals with access to LineLift must handle personal information responsibly and must not disclose it to unauthorized persons.

## 4. Account and Access Control Policy

### 4.1 User Authentication

All protected application functions must require valid authentication.

LineLift uses JWT-based authentication to identify authenticated users. Access tokens are configured to expire after 15 minutes.

Users must:
- Keep their passwords confidential.
- Avoid sharing accounts or authentication tokens.
- Log out when finished using shared computers.
- Report suspected unauthorized account access.

### 4.2 Role-Based Access Control

Access must follow the user's assigned role.

| Role | Authorized Activities |
|---|---|
| Student | View the queue, create and cancel their own tickets, and book appointments |
| Staff | View and manage queues within the assigned office, issue walk-in tickets, and view permitted reports |
| Administrator | Manage accounts, office capacity, reports, calendar settings, and other authorized administrative functions |
| Auditor | View permitted queue and report information without administrative modification privileges |

The backend must enforce permissions instead of relying only on frontend restrictions.

Staff access to office-specific operations must be restricted to their assigned office. The backend implements this restriction on routes configured with office scoping; it should not be assumed that every staff-accessible route automatically applies this restriction.

### 4.3 Account Management

- New accounts must be created through authorized registration or administrative procedures.
- Student registration must not allow a user to assign themselves an administrative or staff role.
- Inactive accounts must not retain access to protected functions.
- Administrative privileges must be limited to authorized personnel.
- Demo accounts must be disabled before production deployment.

**Existing implementation:** LineLift uses backend permission checks, active-account verification, and role restrictions. Demo account seeding can be disabled through `LINELIFT_SEED_DEMO=0`.

## 5. Password and Authentication Policy

Users must create passwords that meet the application's password requirements.

The current implementation includes:

- Minimum password length of 12 characters.
- Maximum password input length of 72 UTF-8 bytes for bcrypt processing. This limit is measured in encoded bytes, not necessarily characters.
- Common-password blocklist checking for newly created passwords.
- bcrypt hashing with a configured cost factor of 12.
- Login throttling after five failed attempts.
- An initial lockout period of 60 seconds, with escalating lockout duration.

Passwords must never be stored in plaintext or included in application logs.

The application must use persistent and securely configured authentication secrets in production.

**Existing implementation:** Password validation and bcrypt hashing are implemented in `backend/linelift/auth.py`. Login throttling is also implemented, but it is maintained in application memory and is not a persistent or distributed rate-limiting solution.

## 6. Personal Data Protection Policy

### 6.1 Collection and Use

Personal information must only be collected when needed for legitimate LineLift functions, such as:

- User registration and authentication.
- Student identification.
- Queue ticket management.
- Appointment scheduling.
- Office service administration.
- Authorized reporting and operational activities.

Information must not be used for unrelated purposes or disclosed without an appropriate lawful basis.

### 6.2 Confidentiality

Users and personnel must not:
- Share student information with unauthorized individuals.
- Expose database files or backup copies.
- Share passwords, JWTs, or encryption keys.
- Use personal information for unauthorized purposes.
- Publish private student information through public queue displays.

### 6.3 Data Minimization

Only information necessary for the intended application function should be collected and processed.

Personal information should not be unnecessarily duplicated or retained longer than required.

### 6.4 Public Information

Public queue displays must not expose unnecessary student information.

Private information should only be made available through authorized application functions.

**Existing implementation:** Contact information is encrypted, and the public queue board is designed to hide student names. Names and student IDs in the SQLite database are not protected by full-database encryption.

## 7. Encryption and Secret Management Policy

The application must protect confidential information and sensitive configuration values.

### 7.1 Contact Information

LineLift uses Fernet encryption to protect stored contact information.

The `FIELD_KEY` environment variable provides the encryption key.

The following practices are required:

- Encryption keys must not be committed to source control.
- Keys must not be shared through public repositories or unsecured messages.
- Access to encryption keys must be restricted.
- Keys must be stored separately from database backup copies.
- Key recovery procedures must be established before production deployment.

### 7.2 Authentication Secrets

The `LINELIFT_SECRET` environment variable must contain a persistent, securely generated secret in production.

The application must not depend on a newly generated temporary secret when persistent authentication is required.

### 7.3 Audit Secrets

The `LINELIFT_AUDIT_SECRET` value must be protected from unauthorized access because it is used to generate and verify HMAC-SHA256 audit signatures.

**Existing implementation:** The application requires a valid `FIELD_KEY` for contact encryption. The audit module also requires an audit secret. Secure secret storage and recovery remain deployment responsibilities.

## 8. Database and Backup Security Policy

### 8.1 Database Protection

The SQLite database contains user information, queue records, appointments, and other application data.

The following practices are required:

- Restrict access to the database file.
- Protect the computer and storage location hosting the database.
- Use parameterized SQL queries.
- Maintain database integrity through appropriate transaction handling.
- Prevent unauthorized modification or deletion of records.
- Protect SQLite backup and WAL-related files from unauthorized access.

### 8.2 Backup Management

Database backups must be created and stored securely.

The backup process should:

1. Create a consistent database copy.
2. Verify database integrity.
3. Store the backup in an access-restricted location.
4. Keep encryption keys separately protected.
5. Maintain a documented backup schedule.
6. Periodically test restoration.

### 8.3 Restore Management

Restoration must be performed by authorized personnel.

A restored database must be verified before it is considered suitable for recovery.

**Existing implementation:** `backend/linelift/backup.py` provides database backup, restoration into a new file, and integrity verification. It refuses to overwrite existing backup and restore destinations. Automatic scheduling, off-site storage, and switching the live application to a restored database are not provided by this utility.

## 9. Audit Logging and Accountability Policy

Important system activities should be recorded where appropriate to support accountability and incident investigation.

Audit records should be protected against unauthorized modification or disclosure.

LineLift includes an HMAC-SHA256 audit-chain implementation that:

- Signs audit entries.
- Links entries through previous-entry hashes.
- Verifies the integrity of the audit chain.
- Detects modified entries and broken links.

The About view uses the audit component to check the integrity of the audit log. However, integration with all queue, appointment, account, and administrative operations has not been established. Therefore, the presence of the audit component does not guarantee that all important system activities are currently recorded.

However, a cryptographically chained local log is not automatically tamper-proof. Audit secrets and log files must be protected through appropriate storage permissions and operational controls.

The use of audit logging should be reviewed to ensure that sensitive information, passwords, and authentication tokens are not unnecessarily recorded.

## 10. Application and Development Security Policy

Developers and maintainers must follow secure development practices.

These include:

1. Validate incoming application data.
2. Use parameterized SQL queries for database operations.
3. Apply backend authorization checks to protected routes.
4. Avoid hardcoding production credentials and secrets.
5. Review code changes before integrating them into the project.
6. Test authentication, authorization, and data ownership restrictions.
7. Check backup and restore functionality.
8. Avoid exposing private information through error messages or public responses.
9. Keep dependencies and development tools appropriately maintained.
10. Review security weaknesses before deployment.

Security-related changes must be tested to ensure that existing protections are not unintentionally weakened.

## 11. Security Incident and Data Breach Handling

A suspected security incident must be handled promptly.

Examples include:

- Unauthorized account access.
- Exposure of student or staff information.
- Loss or theft of database files.
- Exposure of encryption or authentication secrets.
- Unauthorized modification of queue or appointment records.
- Database corruption or deletion.

### 11.1 Response Procedure

The recommended response procedure is:

1. **Identify:** Determine the suspected incident and affected system components.
2. **Contain:** Restrict access, disable affected accounts, or isolate affected systems as appropriate.
3. **Preserve evidence:** Secure relevant logs, database copies, and other evidence without unnecessarily altering them.
4. **Assess:** Determine what information may have been exposed, changed, or lost.
5. **Recover:** Restore affected services using verified recovery procedures when necessary.
6. **Document:** Record the incident, actions taken, and findings.
7. **Review:** Identify the cause and implement improvements to reduce the chance of recurrence.

### 11.2 Breach Notification

The responsible organization must assess applicable legal notification obligations when a personal data breach occurs.

Where notification is legally required, the responsible personnel must follow the applicable National Privacy Commission requirements and deadlines.

Under the applicable breach notification rules, a personal data breach requiring notification must generally be reported to the National Privacy Commission and affected data subjects within 72 hours from knowledge of, or reasonable belief that, the breach occurred, subject to applicable legal requirements and exceptions.

The project documentation does not establish that an operational breach-response team or notification process is already in place. These procedures must be assigned and implemented by the organization operating LineLift.

## 12. Data Retention and Disposal Policy

Personal information must not be retained longer than necessary for the purpose for which it was collected, subject to applicable legal obligations and legitimate retention requirements.

The operating organization should establish a retention schedule for:

- User account information.
- Queue tickets.
- Appointment records.
- Audit logs.
- Database backups.
- Security incident records.

When information is no longer required and no legal retention obligation applies, it should be securely deleted or disposed of.

Backup copies must also be considered when establishing retention and deletion procedures.

**Implementation status:** A formal retention schedule and automated data-disposal process have not been verified in the current LineLift implementation. These must be established before production operation.

## 13. Compliance with the Data Privacy Act of 2012 (RA 10173)

LineLift is designed for use in the Philippines and may process personal information belonging to students and office personnel.

The Data Privacy Act of 2012 establishes requirements for lawful processing and protection of personal information.

The following principles are relevant to LineLift:

### 13.1 Transparency

Individuals should be informed about the collection and processing of their personal information, including the purpose and relevant handling practices.

### 13.2 Legitimate Purpose

Personal information must be processed for declared, specified, and legitimate purposes related to the operation of the system.

### 13.3 Proportionality

The system should collect and process only information that is adequate, relevant, and necessary for its intended functions.

### 13.4 Data Accuracy and Retention

Personal information should be accurate and kept only for as long as necessary, subject to applicable legal requirements.

### 13.5 Security of Personal Information

Appropriate organizational, physical, and technical safeguards should protect personal information against unauthorized access, disclosure, alteration, loss, or destruction.

### 13.6 Rights of Data Subjects

The operating organization should establish procedures to support applicable data subject rights, including:

- The right to be informed.
- The right to access.
- The right to object, where applicable.
- The right to correct inaccurate information.
- The right to erasure or blocking, where legally applicable.
- The right to data portability, where applicable.
- The right to damages, where applicable.
- The right to file a complaint with the National Privacy Commission.

These rights must be handled in accordance with the Act and its Implementing Rules and Regulations.

### 13.7 Compliance Limitations

The presence of encryption, access controls, and security tests does not automatically establish full compliance with RA 10173.

Additional organizational and operational requirements must be addressed, including privacy notices, lawful processing documentation, retention procedures, assigned privacy responsibilities, data subject request handling, and breach-response procedures.

The organization responsible for operating LineLift must determine and fulfill its applicable legal obligations.

## 14. Policy Review and Maintenance

This policy should be reviewed whenever:

- New application features introduce additional personal information.
- Authentication or authorization mechanisms change.
- Database or backup procedures are modified.
- A security incident reveals a weakness.
- Applicable privacy requirements change.
- The application is prepared for deployment in a different environment.

Updates must be documented so that the policy remains consistent with the actual implementation.

## 15. Conclusion

The LineLift Information Security Policy establishes the rules and recommended practices for protecting application accounts, personal information, database records, and system operations.

The current implementation already includes several safeguards, such as bcrypt password hashing, JWT authentication, role-based access control, Fernet contact encryption, parameterized database operations and transaction handling, and backup integrity checks.

However, additional operational measures are necessary before production deployment. These include secure secret management, restricted database and backup access, formal retention procedures, incident-response responsibilities, and appropriate data privacy procedures.

The policy should be maintained alongside the actual application implementation to ensure that documented protections accurately reflect the system.

## 16. References

1. Republic Act No. 10173, *Data Privacy Act of 2012*. National Privacy Commission. https://privacy.gov.ph/DATA-PRIVACY-ACT/

2. National Privacy Commission, *Implementing Rules and Regulations of Republic Act No. 10173*. https://privacy.gov.ph/implementing-rules-regulations-data-privacy-act-2012/

3. LineLift source code:
   - `backend/config.py`
   - `backend/linelift/auth.py`
   - `backend/linelift/encryption.py`
   - `backend/linelift/rbac.py`
   - `backend/linelift/backup.py`
   - `backend/linelift/sqlite_repo.py`
   - `src/linelift/security/audit.py`

4. LineLift automated backend tests:
   - `backend/tests/test_auth_rbac.py`
   - `backend/tests/test_queue.py`
   - `backend/tests/test_appointments.py`
   - `backend/tests/test_backup.py`
   - `backend/tests/test_sqlite_repo.py`