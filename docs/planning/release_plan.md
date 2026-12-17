# LineLift – Software Release Plan

**Project:** LineLift – Queue and Appointment Management System
**Release Version:** v1.0.0
**Release Date:** December 13, 2026
**Prepared:** December 17, 2026

## 1. Purpose

This document describes the branching strategy, versioning approach, release preparation, and rollback procedure for LineLift.

## 2. Branching Strategy

The repository contains a main branch and several feature and development branches.

The recommended branching workflow is:

1. Keep `main` as the primary stable branch.
2. Develop new features in separate feature branches.
3. Test changes before merging them into `main`.
4. Review and merge completed changes through pull requests.
5. Tag verified releases so previous versions can be identified.

This workflow is based on the repository's observed branches and commit history. It is a documented project recommendation, not a claim that every contribution followed this process.

## 3. Versioning Strategy

LineLift uses a version number consistent with Semantic Versioning:

**MAJOR.MINOR.PATCH**

- MAJOR: Incompatible changes.
- MINOR: New features that maintain compatibility.
- PATCH: Bug fixes and small corrections.

The project contains a `v1.0.0` Git tag and a corresponding version in `pyproject.toml`.

Future releases should use incremented version numbers and matching Git tags.

## 4. Release Preparation

The v1.0.0 release preparation included:

- Project configuration and documentation.
- Authentication and security implementation.
- Backend and frontend integration.
- Continuous integration workflow.
- Security audit documentation.
- About view.
- CHANGELOG.md.

The project also contains a SHA256SUMS.txt file added in a later commit. It was not included in the original v1.0.0 tag.

Before future releases, the team should:

1. Run the automated test suite.
2. Review security and configuration settings.
3. Verify required application files.
4. Update CHANGELOG.md.
5. Generate and verify release checksums.
6. Create a version tag.
7. Preserve a copy of the release and database backup.

## 5. Rollback Plan

If a release causes serious errors or prevents normal operation, the following recovery procedure is recommended:

1. Stop the affected application to prevent additional changes.
2. Preserve the current database and application files for investigation.
3. Identify the last known working release tag.
4. Restore the previous application version using the appropriate Git release tag or a verified deployment copy.
5. If database recovery is necessary, use the documented SQLite backup and restore procedures.
6. Verify database integrity and application configuration.
7. Run relevant automated tests.
8. Restart the application only after confirming that recovery was successful.
9. Document the failure and recovery actions.

Database backups must be preserved before restoration. Existing database files must not be overwritten without first securing a copy.

**Note:** This is the proposed rollback procedure. A completed production rollback has not been established by the available project evidence.

## 6. Release Verification

The project has a recorded backend test result of 141 passing tests.

The repository also contains a CI workflow and release documentation. However, the available evidence does not establish that every release verification step listed in this plan was performed for v1.0.0.

Future releases should retain test results, checksum verification, and release records.

## 7. Conclusion

LineLift has an existing v1.0.0 release tag, project version, and CHANGELOG. Its repository history shows development and feature branches.

This plan establishes a consistent recommended approach for branching, versioning, release preparation, and rollback. The rollback procedure should be tested before production deployment.
