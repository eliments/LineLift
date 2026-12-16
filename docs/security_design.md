# Security Design

## 1. Roles

LineLift uses four user roles:

- **Student**: Can view the queue, get queue numbers, cancel their own tickets, and book appointments.
- **Staff**: Can view and manage queues within their assigned office, issue walk-in numbers, and view reports.
- **Administrator**: Manages office capacity, accounts, daily queue numbers, and office closures.
- **Auditor**: Has read-only access to the queue and reports.

## 2. Permissions

The backend uses the following permissions. Permission names use dot notation and must match the RBAC implementation.

| Permission | What it allows | Why it exists |
|---|---|---|
| queue.view | View the queue and booking information | Allows users to monitor queue information. |
| ticket.create | Get a queue number | Allows students to join the queue. |
| ticket.cancel.own | Cancel your own queue number | Allows students to cancel their own tickets. |
| appointment.book | Book, cancel, and check in to own appointments | Allows students to manage their appointments. |
| queue.call | Call the next student in the assigned office | Allows staff to manage their office queue. |
| queue.complete | Complete a queue ticket in the assigned office | Allows staff to update ticket statuses. |
| walkin.issue | Issue a walk-in number in the assigned office | Allows staff to accommodate walk-in students. |
| capacity.set | Manage office capacity | Allows administrators to control office capacity. |
| reports.view | View reports | Allows authorized users to review queue statistics. |
| accounts.manage | View and manage non-student accounts | Allows administrators to create, activate, deactivate, and remove accounts. |
| data.reset | Clear today's queue numbers | Allows administrators to reset daily queue numbers. |
| calendar.manage | Manage holidays and office closures | Allows administrators to maintain office schedules. |
| user:contact:view | Retrieve decrypted user contact information | Restricts access to unmasked contact information to administrators. |

## 3. Role-Permission Matrix

ALLOW = permitted, DENY = not permitted.

| Permission | Student | Staff | Administrator | Auditor |
|---|:-:|:-:|:-:|:-:|
| queue.view | ALLOW | ALLOW | ALLOW | ALLOW |
| ticket.create | ALLOW | DENY | DENY | DENY |
| ticket.cancel.own | ALLOW | DENY | DENY | DENY |
| appointment.book | ALLOW | DENY | DENY | DENY |
| queue.call | DENY | ALLOW | DENY | DENY |
| queue.complete | DENY | ALLOW | DENY | DENY |
| walkin.issue | DENY | ALLOW | DENY | DENY |
| capacity.set | DENY | DENY | ALLOW | DENY |
| reports.view | DENY | ALLOW | ALLOW | ALLOW |
| accounts.manage | DENY | DENY | ALLOW | DENY |
| data.reset | DENY | DENY | ALLOW | DENY |
| calendar.manage | DENY | DENY | ALLOW | DENY |
| user:contact:view | DENY | DENY | ALLOW | DENY |

### Explanation of Role Permissions

**Student**

Students can view queue information, create queue tickets, cancel their own tickets, and manage their own appointments. They cannot manage office operations or other users' accounts.

**Staff**

Staff can view queues, call students, complete tickets, issue walk-in numbers, and view reports. Their queue-management actions are restricted to their assigned office.

**Administrator**

Administrators can manage office capacity, accounts, daily queue numbers, and office closures. They can also view reports and queue information.

**Auditor**

Auditors have read-only access to queue information and reports. They cannot perform queue-management or administrative operations.

## 4. Rules the System Enforces

| Rule | Description | Purpose |
|---|---|---|
| Deny by default | Access is denied when a role does not have the required permission. | Prevents unauthorized access. |
| Last administrator | The system prevents deactivation or deletion of the last active administrator. | Ensures that the system always has an active administrator. |
| No self-removal | Administrators cannot deactivate or delete their own accounts through the account-management routes. | Prevents accidental loss of administrative access. |
| Office scope | Staff can only manage queues belonging to their assigned office when office-scoped route protection is applied. | Maintains separation between offices. |
| Ownership | Students can only access or modify their own tickets and appointments through ownership-protected operations. | Protects student information and records. |
| Student self-registration | Public registration always creates a Student account. | Prevents users from registering themselves as administrators or staff. |

## 5. Password Security

- Passwords are hashed using bcrypt before being stored in the database.
- The bcrypt work factor is set to 12.
- Newly created passwords must contain at least 12 characters.
- Passwords must not exceed 72 UTF-8 bytes because of bcrypt limitations.
- A password blocklist prevents commonly used passwords from being accepted.
- Password verification uses the stored hash rather than storing plaintext passwords.
- Legacy Werkzeug password hashes are upgraded to bcrypt after a successful login.

Development demo accounts currently use passwords that do not follow the new password policy. Demo account seeding must be disabled in production.

## 6. Login Protection and Session Management

- The system allows a maximum of five consecutive failed login attempts before applying a lockout.
- The first lockout lasts 60 seconds.
- Each subsequent group of five failed attempts increases the lockout duration by 60 seconds (120 seconds, 180 seconds, 240 seconds, and so on).
- Login failures are tracked by username and IP address.
- Successful authentication resets the corresponding failed-attempt counter and lockout progression.
- Lockout state is currently stored in memory and resets when the backend restarts.
- Successful authentication creates a JSON Web Token (JWT).
- JWT access tokens expire after 15 minutes.
- Logout revokes the current token using its unique JWT ID (JTI).
- The application checks revoked tokens through the repository's token blocklist.
- Session validation checks whether the associated account still exists and remains active.
- Deactivated or deleted accounts cannot continue using protected routes after account validation.

## 7. Role-Based Access Control (RBAC)

- The backend uses a centralized permission dictionary for the four user roles.
- Protected routes use the `require_permission()` decorator.
- The permission-checking function denies access when a role does not contain the required permission.
- Unknown roles and undefined permissions are denied by default.
- Staff office restrictions are enforced through office-scoped route protection.
- Administrators manage accounts through the combined `accounts.manage` permission.
- The backend permission matrix is generated from the permission labels defined in the RBAC module.

## 8. Sensitive Contact Information

- Contact information is encrypted using Fernet symmetric encryption.
- The encryption key is supplied through the `FIELD_KEY` environment variable.
- Contact information is encrypted before being stored in the repository.
- The SQLite and in-memory repositories support the encrypted contact field.
- The public account response does not include the encrypted contact field.
- The encryption key must be kept secret and must not be committed to version control.
- A persistent encryption key must be used so previously encrypted information can still be decrypted.

**Implementation status:**

- Administrators can retrieve decrypted contact information through a protected POST endpoint.
- The endpoint requires the `user:contact:view` permission and current administrator password verification.
- Student, Staff, and Auditor access is denied.
- Automated tests cover both the in-memory and SQLite repositories.

## 9. Sensitive Administrative Actions

The backend protects administrative operations through the required administrative permissions.

Before performing sensitive administrative actions, the system requires the authenticated administrator to re-enter their current password.

The password is verified against the stored password hash. If verification fails, the operation is rejected with HTTP 403 and the `invalid_password` error code.

The following operations require password re-entry:

- Updating office settings.
- Resetting today's queue numbers.
- Creating an account.
- Activating or deactivating an account.
- Deleting an account.
- Adding an office closure.
- Removing an office closure.

The system also prevents administrators from deactivating or deleting their own accounts and protects the last active administrator.

## 10. Environment Configuration

The application uses environment variables for sensitive configuration values.

| Variable | Purpose |
|---|---|
| LINELIFT_SECRET | Secret used to sign authentication tokens. |
| FIELD_KEY | Fernet encryption key for confidential contact information. |
| LINELIFT_SEED_DEMO | Controls whether development demo accounts are created. |
| LINELIFT_CORS_ORIGINS | Defines the allowed browser origins. |
| LINELIFT_REPOSITORY | Selects the repository implementation. |
| LINELIFT_DB | Sets the SQLite database path. |

Additional security settings:

- JWT expiration is configured for 15 minutes.
- Login protection allows five failed attempts.
- The lockout duration is 15 minutes.
- The application uses Asia/Manila as its timezone.
- Responses include `Cache-Control: no-store`.
- Responses include `X-Content-Type-Options: nosniff`.

The application generates a temporary secret if `LINELIFT_SECRET` is not configured. A persistent secret must be supplied in production.

Demo account seeding is enabled by default for development. Set `LINELIFT_SEED_DEMO=0` in production.

The backend reads environment variables directly. It does not automatically load a `.env` file. Real secret values must never be committed to version control.

## 11. Remaining Security Tasks

The following security tasks remain for deployment or further verification:

1. Verify audit-log access and its authorization rules with the audit-log implementation.
2. Ensure demo accounts are disabled in production.
3. Require persistent JWT and encryption keys in production.
4. Verify that the frontend permission matrix matches the backend permission definitions.
5. Consider persistent storage for login lockout state so that restarting the backend does not reset lockout progression.

These tasks must be completed and tested before the corresponding features are described as fully implemented.