# Security Design

## 1. Roles
- **Student**: People who get queue numbers and book appointments.
- **Staff**: Office workers who call and complete tickets.
- **Administrator**: Manages accounts, capacity and the calendar.
- **Auditor**: read-only: can view reports and the audit log, and can change nothing.

## 2. Permissions
| Permission | What it allows | Why it exists |
|---|---|---|
| queue:view | View the live queue board | Allows users to monitor the current queue status and waiting numbers. |
| ticket:create | Get a queue number | Allows students to join the queue and receive a ticket number. |
| ticket:cancel_own | Cancel your own queue number | Allows students to cancel their ticket if they no longer need the service. |
| appointment:book | Book your own appointments | Allows students to schedule appointments. |
| queue:call | Call the next student (own office only) | Allows staff to manage the queue and call students when it is their turn. |
| queue:complete | Mark a ticket done or no-show (own office only) | Allows staff to update ticket statuses and maintain accurate queue records. |
| walkin:issue | Issue a walk-in number (own office only) | Allows staff to accommodate students who arrive without an appointment. |
| capacity:set | Set how many students the office accommodates | Controls the number of students an office can serve within a given period. |
| report:view | View reports | Allows authorized users to review queue statistics and office performance. |
| data:reset | Clear today's numbers | Allows authorized users to reset daily queue numbers when needed. |
| calendar:manage | Manage holidays and closures | Allows authorized users to update office schedules and prevent bookings during unavailable dates. |
| user:create | Create a new account | Allows administrators to register new system users. |
| user:deactivate | Deactivate an account | Allows administrators to disable a user's access to the system. |
| user:assign_role | Give or take away a role | Allows administrators to manage user roles and access permissions. |
| user:reset_password | Set a new password for another user | Allows administrators to help users regain access to their accounts. |
| user:contact:view | View decrypted user contact information | Restricts access to sensitive contact details to authorized administrators. |
| auditlog:read | View the audit log | Allows authorized users to monitor system activities and track important changes. |


## 3. Role-permission matrix
ALLOW = permitted, DENY = not permitted
| Permission | Student | Staff | Administrator | Auditor |
|---|:-:|:-:|:-:|:-:|
| queue:view |ALLOW|ALLOW|ALLOW|ALLOW|
| ticket:create |ALLOW|DENY|DENY|DENY|
| ticket:cancel_own |ALLOW|DENY|DENY|DENY|
| appointment:book |ALLOW|DENY|DENY|DENY|
| queue:call |DENY|ALLOW|DENY|DENY|
| queue:complete |DENY|ALLOW|DENY|DENY|
| walkin:issue |DENY|ALLOW|DENY|DENY|
| capacity:set |DENY|DENY|ALLOW|DENY|
| report:view |DENY|ALLOW|ALLOW|ALLOW|
| data:reset |DENY|DENY|ALLOW|DENY|
| calendar:manage |DENY|DENY|ALLOW|DENY|
| user:create |DENY|DENY|ALLOW|DENY|
| user:deactivate |DENY|DENY|ALLOW|DENY|
| user:assign_role |DENY|DENY|ALLOW|DENY|
| user:reset_password |DENY|DENY|ALLOW|DENY|
| user:contact:view |DENY|DENY|ALLOW|DENY|
| auditlog:read |DENY|DENY|ALLOW|ALLOW|

**Why each role has these permissions**
- Student: Students can view the queue, get a queue number, cancel their own tickets, and manage their own appointments. These permissions allow them to access services without changing office operations or other users' information.
- Staff: Staff can view the queue, call the next student, complete tickets, issue walk-in numbers, and view reports. These permissions help them manage daily office operations efficiently.
- Administrator: Administrators have access to system management features, including managing users, assigning roles, setting office capacity, managing calendars, resetting queue numbers, and viewing reports and audit logs. These permissions allow them to maintain and control the entire system. Administrators can also view decrypted user contact information when necessary.
- Auditor: Auditors can view the queue, reports, and audit logs. Their permissions are limited to viewing information so they can monitor system activities and check records without making changes.

## 4. Rules the system enforces
| Rule | In plain words | Why |
|---|---|---|
| Last administrator | The system must never end up with zero active administrators. | Ensures that someone always has the authority to manage and maintain the system.|
| No self-escalation | A user can't give themselves a role with more power. | Prevents users from gaining unauthorized access or increasing their own privileges.|
| Auditor exclusivity | The Auditor role can't be combined with any other role. | Maintains independence and prevents auditors from changing the records or activities they are supposed to monitor.|
| Office scope | Staff can only act on tickets belonging to their assigned office. | Prevents staff from accessing or managing queues that belong to other offices. It ensures proper separation of responsibilities. |
| Ownership  | A student can only view or cancel their own tickets and appointments. | Protects students' personal information and prevents unauthorized access or changes to other students' records. |

## 5. Password Security

- Passwords are hashed using bcrypt before being stored in the database.
- The minimum password length is 12 characters.
- Passwords longer than 72 UTF-8 bytes are rejected to comply with bcrypt limitations.
- A password blocklist helps prevent the use of commonly compromised passwords.
- Password verification uses the stored bcrypt hash instead of storing or comparing plain-text passwords.

## 6. Login Protection

- The system allows a maximum of five consecutive failed login attempts.
- After five failed attempts, the account is locked for 15 minutes.
- Failed login attempts are recorded for security monitoring.
- Successful authentication creates a JSON Web Token (JWT).
- The JWT has a 15-minute expiration period.
- Logout revokes the current token.
- Session validation checks token validity and whether the associated account is still active.

## 7. Role-Based Access Control (RBAC)

- The system uses role-based permissions to control access to protected operations.
- Permission checks are enforced in the service layer.
- Access is denied when the required permission is missing.
- Users cannot assign or remove their own roles.
- The system prevents removal or deactivation of the last active Administrator.
- The Auditor role cannot be combined with other roles.

## 8. Sensitive Contact Information

- Confidential contact information is encrypted using Fernet symmetric encryption.
- The encryption key is supplied through the `FIELD_KEY` environment variable.
- The system checks the `user:contact:view` permission before retrieving decrypted contact information.
- Contact information is masked before it is displayed in the user interface.
- Unauthorized users cannot retrieve protected contact information.

## 9. Sensitive Administrative Actions

- Administrative role-management and account-deactivation actions require password re-entry.
- The service layer independently checks the required permission before performing protected actions.
- Database transactions are committed after successful operations and rolled back when an operation fails.

## 10. Environment Configuration

The application uses environment variables for sensitive configuration values, including:

- `JWT_SECRET` for signing authentication tokens.
- `FIELD_KEY` for encrypting confidential contact information.
- `LINELIFT_SECRET` is included as a configuration placeholder. Its active use in the application has not yet been verified.

Secret values must not be hardcoded into source files or committed to version control. The `.env.example` file contains configuration placeholders rather than actual secret values.