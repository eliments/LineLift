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
| appointment:book | Book, cancel and check in to your own appointments | Allows students to manage their own appointments conveniently. |
| queue:call | Call the next student (own office only) | Allows staff to manage the queue and call students when it is their turn. |
| queue:complete | Mark a ticket done or no-show (own office only) | Allows staff to update ticket statuses and maintain accurate queue records. |
| walkin:issue | Issue a walk-in number (own office only) | Allows staff to accommodate students who arrive without an appointment. |
| capacity:set | Set how many students the office accommodates | Controls the number of students an office can serve within a given period. |
| report:view | View reports | Allows authorized users to review queue statistics and office performance. |
| data:reset | Clear today's numbers | Allows authorized users to reset daily queue numbers when needed. |
| calendar:manage | Manage holidays and closures | Allows authorized users to update office schedules and prevent bookings during unavailable dates. |
| user:create | Create a new account | Allows administrators to register new system users. |
| user:deactivate | Turn an account off or back on | Allows administrators to control access to the system. |
| user:assign_role | Give or take away a role | Allows administrators to manage user roles and access permissions. |
| user:reset_password | Set a new password for another user | Allows administrators to help users regain access to their accounts. |
| auditlog:read | View the audit log | Allows authorized users to monitor system activities and track important changes. |

## 3. Role–permission matrix
✔ = allowed, X = denied
| Permission | Student | Staff | Administrator | Auditor |
|---|:-:|:-:|:-:|:-:|
| queue:view |✔|✔|✔|✔|
| ticket:create |✔|X|X|X|
| ticket:cancel_own |✔|X|X|X|
| appointment:book |✔|X|X|X|
| queue:call |X|✔|X|X|
| queue:complete |X|✔|X|X|
| walkin:issue |X|✔|X|X|
| capacity:set |X|X|✔|X|
| report:view |X|✔|✔|✔|
| data:reset |X|X|✔|X|
| calendar:manage |X|X|✔|X|
| user:create |X|X|✔|X|
| user:deactivate |X|X|✔|X|
| user:assign_role |X|X|✔|X|
| user:reset_password |X|X|✔|X|
| auditlog:read |X|X|✔|✔|

**Why each role has these permissions**
- Student: Students can view the queue, get a queue number, cancel their own tickets, and manage their own appointments. These permissions allow them to access services without changing office operations or other users' information.
- Staff: Staff can view the queue, call the next student, complete tickets, issue walk-in numbers, and view reports. These permissions help them manage daily office operations efficiently.
- Administrator: Administrators have access to system management features, including managing users, assigning roles, setting office capacity, managing calendars, resetting queue numbers, and viewing reports and audit logs. These permissions allow them to maintain and control the entire system.
- Auditor: Auditors can view the queue, reports, and audit logs. Their permissions are limited to viewing information so they can monitor system activities and check records without making changes.

## 4. Rules the system enforces
| Rule | In plain words | Why |
|---|---|---|
| Last administrator | The system must never end up with zero active administrators. | Ensures that someone always has the authority to manage and maintain the system.|
| No self-escalation | A user can't give themselves a role with more power. | Prevents users from gaining unauthorized access or increasing their own privileges.|
| Auditor exclusivity | The Auditor role can't be combined with any other role. | Maintains independence and prevents auditors from changing the records or activities they are supposed to monitor.|
| Office Scope | Staff can only act on tickets of their own office. | Prevents staff from accessing or managing queues that belong to other offices. It ensures proper separation of responsibilities. |
| Ownership  | A student can only view or cancel their own tickets and appointments. | Protects students' personal information and prevents unauthorized access or changes to other students' records. |