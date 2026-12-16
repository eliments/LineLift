# LineLift – Business Impact Analysis and Recovery Plan

**Project:** LineLift – Queue and Appointment Management System  
**Document:** Business Impact Analysis and Recovery Plan  
**Prepared:** December 17, 2026  
**Scope:** System availability, operational impact, database backup, restoration, and service recovery.

---

## 1. Introduction

This document presents the Business Impact Analysis (BIA) and Recovery Plan for LineLift, a queue and appointment management system designed to support students and office personnel in managing office services.

LineLift provides important functions such as student registration, queue ticket creation, appointment booking, staff queue management, and administrative operations. If the application becomes unavailable or its database is damaged, students and office personnel may experience delays and interruptions in normal transactions.

The purpose of this document is to identify critical system functions, assess the possible effects of service interruptions, establish proposed recovery objectives, and describe procedures for restoring the application and its database.

## 2. Business Impact Analysis

### 2.1 Critical System Functions

The following functions are considered important to LineLift's operation:

| System Function | Description | Business Importance |
|---|---|---|
| User Authentication | Allows users to access their authorized accounts | Critical |
| Queue Management | Allows students to obtain queue numbers and staff to process them | Critical |
| Appointment Management | Supports appointment booking, checking in, and cancellation | High |
| Staff Operations | Allows staff to issue walk-in tickets and manage queues | Critical |
| Administrative Functions | Supports account management, office capacity, and calendar settings | High |
| Reports | Provides queue and office performance information | Medium |
| Database Operations | Stores user accounts, tickets, appointments, and office information | Critical |

### 2.2 Impact of System Downtime

System downtime may affect students, staff, and administrators.

**Impact on students:**
- Students may be unable to obtain queue numbers.
- Students may be unable to book or check in for appointments.
- Existing transaction information may temporarily become unavailable.
- Students may experience longer waiting times.

**Impact on staff:**
- Staff may be unable to call the next queue number.
- Walk-in ticket issuance may be interrupted.
- Staff may need to use temporary manual procedures.
- Queue processing and office operations may become slower.

**Impact on administrators:**
- Account and office settings may become temporarily inaccessible.
- Reports may not be available.
- Administrative changes may need to be postponed until service is restored.

**Impact on the organization:**

Prolonged downtime may reduce service efficiency, delay transactions, increase manual workload, and affect the reliability of office operations.

### 2.3 Impact Classification

| Downtime Duration | Possible Impact | Suggested Response |
|---|---|---|
| Less than 1 hour | Temporary interruption of transactions | Investigate and restore service |
| 1–4 hours | Increased waiting time and disruption of office operations | Prioritize application and database recovery |
| 4–24 hours | Significant service delays and possible accumulation of pending transactions | Activate continuity procedures and prioritize restoration |
| More than 24 hours | Major operational disruption and increased manual workload | Continue recovery efforts and use temporary manual procedures |

These durations are planning estimates for the project and are not measured operational service-level guarantees.

## 3. Recovery Objectives

Recovery objectives establish the intended limits for restoring application services and minimizing data loss.

### 3.1 Recovery Time Objective (RTO)

The Recovery Time Objective is the maximum targeted period for restoring a system after an interruption.

**Proposed RTO: 4 hours**

LineLift should aim to restore its critical functions within four hours after a disruption is identified.

Priority should be given to:
1. Database availability and integrity.
2. User authentication.
3. Student queue transactions.
4. Staff queue operations.
5. Appointment management.
6. Administrative and reporting functions.

### 3.2 Recovery Point Objective (RPO)

The Recovery Point Objective is the maximum targeted amount of data loss measured in time.

**Proposed RPO: 24 hours**

LineLift should aim to limit data loss to no more than the most recent 24 hours of transactions through regular database backups.

This is a proposed target. The current backup utility does not automatically schedule backups, so achieving this RPO depends on establishing and following a backup schedule.

### 3.3 Recovery Objectives Summary

| Recovery Objective | Proposed Target | Purpose |
|---|---|---|
| RTO | 4 hours | Restore critical application functions |
| RPO | 24 hours | Limit potential loss of recent transaction data |

These targets must be reviewed and validated under actual deployment conditions.

## 4. Backup Strategy

LineLift uses SQLite for database storage.

The database contains important information, including:
- User accounts and account roles.
- Student and staff information.
- Queue tickets and transaction statuses.
- Appointment records.
- Office information and service settings.
- Calendar closures.
- Revoked authentication tokens.

Because these records support normal application operations, database backups are important for recovery.

### 4.1 Implemented Backup Utility

The project includes:

`backend/linelift/backup.py`

The module provides three main functions:

**1. `create_backup(source_path, backup_path)`**

Creates a consistent database backup using SQLite's built-in backup API.

It also:
- Checks whether the source database exists.
- Prevents using the same source and destination.
- Refuses to overwrite an existing backup.
- Verifies the resulting backup using an integrity check.

**2. `verify_database(database_path)`**

Checks the database using:

```sql
PRAGMA integrity_check;
```

The function returns success when SQLite reports `ok` and raises an error when the database is missing or fails the integrity check.

**3. `restore_backup(backup_path, destination_path)`**

Restores a verified backup into a new database file.

It also:
- Checks that the backup exists.
- Verifies the backup before restoration.
- Refuses to overwrite an existing destination.
- Verifies the restored database.
- Removes an incomplete destination if restoration fails.

### 4.2 Backup Storage Recommendations

The following practices are recommended:

- Store backup files in a restricted-access location.
- Keep backup copies separate from the primary database.
- Protect backup copies against unauthorized modification and deletion.
- Protect encryption keys separately from database files.
- Maintain multiple backup copies where practical.
- Establish a regular backup schedule.
- Periodically test backup restoration.

The current utility provides backup and restoration functions, but does not automatically schedule backups, encrypt backup files, or provide off-site storage.

## 5. Database Recovery Procedure

The following procedure describes how an authorized operator should recover the database after corruption, accidental deletion, or another database-related failure.

### Step 1: Identify the Problem

Determine whether the application interruption is caused by:
- Database corruption.
- Accidental deletion.
- Storage or hardware failure.
- Application errors.
- Missing or inaccessible database files.

Record the problem and affected application functions.

### Step 2: Protect the Existing Database

Before attempting restoration:

- Stop application processes that may write to the affected database.
- Preserve the original database and relevant files for investigation.
- Avoid overwriting the original database.
- Identify the most recent valid backup.

### Step 3: Verify the Backup

Use the database verification utility to check the selected backup.

The backup must pass SQLite's integrity check before restoration.

### Step 4: Restore into a New Database File

Use the `restore_backup()` function to create a restored database file.

The function refuses to overwrite an existing destination, helping prevent accidental loss of existing data.

### Step 5: Validate the Restored Database

Check the restored database for:
- Successful integrity verification.
- Expected database tables.
- Availability of user records.
- Availability of queue and appointment records.
- Correct office and service information.

The required `FIELD_KEY` must also be available to decrypt protected contact information.

### Step 6: Return the Application to Service

After the restored database has been validated:

- Have an authorized operator perform the required database configuration or replacement.
- Ensure the application points to the intended database.
- Restart the application services.
- Test authentication and important queue and appointment operations.
- Confirm that the application can read and write records successfully.

**Important limitation:** The current `restore_backup()` function creates a new database file. It does not automatically replace the active application database or switch the running application to the restored file. These steps require a separate controlled operational procedure.

### Step 7: Document the Recovery

Record:
- Date and time of the incident.
- Cause of the interruption, if known.
- Backup file used.
- Restoration result.
- Validation performed.
- Time services became available again.

## 6. Recovery Testing and Verification

Backup and restoration functions must be tested to determine whether database copies can be created and recovered successfully.

### 6.1 Automated Backup Tests

The project includes:

`backend/tests/test_backup.py`

The test file contains eight tests covering:

| Test | Expected Result |
|---|---|
| Backup creation | Creates a valid backup |
| Backup restoration | Restores database records |
| Existing backup protection | Refuses to overwrite an existing backup |
| Existing restore destination protection | Refuses to overwrite an existing destination |
| Same source and destination | Rejects the operation |
| Same backup and destination | Rejects the operation |
| Missing database | Raises an appropriate error |
| Invalid database | Rejects the invalid database |

### 6.2 Actual Database Backup and Restore Verification

In addition to automated tests, the backup and restore utilities were tested using the project's actual SQLite database.

The verification procedure:
1. Created a backup of the existing database.
2. Restored the backup into a separate database file.
3. Compared the records in the original and restored databases.
4. Checked the integrity of the restored database.
5. Removed the temporary verification files.

**Recorded result:**

| Verification Item | Result |
|---|---|
| Users table | Match |
| Offices table | Match |
| Office services table | Match |
| Tickets table | Match |
| Appointments table | Match |
| Closures table | Match |
| Revoked tokens table | Match |
| Database integrity | Passed |
| Full record comparison | Passed |
| Temporary file cleanup | Successful |

The original database remained untouched during the verification.

### 6.3 Backend Test Suite

The complete backend test suite was executed using:

```powershell
python -m pytest backend/tests -q
```

**Recorded result: 141 passed.**

This demonstrates that the automated backend tests passed during the recorded test run. It does not establish that the proposed RTO and RPO targets have been achieved under actual production failure conditions.

## 7. Business Continuity Measures

If LineLift becomes unavailable, office personnel should be able to continue essential transactions through temporary manual procedures.

Recommended continuity measures include:

1. Use a manual queue list while the system is unavailable.
2. Record student transaction details using approved temporary forms.
3. Maintain an orderly manual queue numbering process.
4. Inform students and staff about the service interruption.
5. Secure temporary records to prevent unauthorized access.
6. Enter or reconcile necessary transactions after service restoration.
7. Review manually recorded transactions to prevent duplicate entries.

Temporary records must be handled securely because they may contain personal information.

## 8. Roles and Responsibilities During Recovery

| Responsible Person | Recovery Responsibility |
|---|---|
| System Administrator | Coordinates recovery activities and authorizes restoration |
| Developer / Technical Personnel | Investigates application errors and performs technical recovery |
| Database Operator | Verifies backups and performs database restoration |
| Office Staff | Maintains temporary manual queue operations |
| Management / Project Representative | Reviews service impact and approves continuity arrangements |

The actual operating organization should assign these responsibilities to specific personnel before deployment.

## 9. Recovery Risks and Limitations

The following limitations should be considered:

| Risk or Limitation | Possible Effect | Recommended Action |
|---|---|---|
| No automatic backup schedule | Recent data may not be included in a backup | Establish scheduled backups |
| Backup stored with primary database | Both copies may be lost in one incident | Maintain a separate protected copy |
| Backup files are not encrypted by the utility | Personal information may be exposed | Use appropriately protected storage |
| Encryption key is unavailable | Encrypted contact information may become inaccessible | Maintain secure key recovery procedures |
| No automatic live database switching | Restoration requires operator intervention | Document and test the controlled replacement procedure |
| Recovery targets not measured in production | Actual recovery may exceed proposed targets | Conduct timed recovery exercises |
| Manual continuity procedures may introduce errors | Duplicate or inaccurate transactions | Reconcile temporary records after recovery |

## 10. Recovery Plan Maintenance

The recovery plan should be reviewed periodically and whenever important changes occur in the application.

Review activities should include:

- Checking whether the backup utility still works.
- Verifying database integrity.
- Testing restoration into a separate file.
- Reviewing backup storage permissions.
- Checking access to required encryption and authentication secrets.
- Reviewing the proposed RTO and RPO.
- Updating recovery responsibilities.
- Recording recovery test results.

Any changes to the database structure, backup utilities, or application configuration should be reflected in this document.

## 11. Conclusion

LineLift depends on its database and application services to support student queue transactions, appointment scheduling, and office operations. A disruption may affect service availability and delay important transactions.

The project includes SQLite backup and restoration utilities that use the SQLite backup API and database integrity checks. Automated tests and actual database verification provide evidence that the backup and restore functions work under the tested conditions.

However, regular backup scheduling, protected off-site storage, encryption of backup files, and controlled live database replacement remain important operational requirements.

The proposed RTO of four hours and RPO of 24 hours provide initial recovery targets. These objectives should be validated through scheduled recovery exercises before the system is used in a production environment.

A maintained backup and recovery plan will help reduce data-loss risks and support the continued operation of LineLift during unexpected interruptions.

## 12. References

1. LineLift source code:
   - `backend/linelift/backup.py`
   - `backend/linelift/sqlite_repo.py`
   - `backend/config.py`
   - `backend/linelift/encryption.py`

2. LineLift automated tests:
   - `backend/tests/test_backup.py`
   - `backend/tests/test_sqlite_repo.py`

3. SQLite Documentation, Online Backup API: https://www.sqlite.org/backup.html

4. SQLite Documentation, PRAGMA Statements: https://www.sqlite.org/pragma.html