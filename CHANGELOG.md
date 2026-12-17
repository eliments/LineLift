# Changelog

## [1.1.0] - 2026-12-17

### Added
- Backend backup and restore functionality with automated tests.
- Security, threat model, and risk documentation.
- Policy and compliance documentation.
- Business impact analysis and recovery planning.
- Backend test suite covering API and application behavior.
- Updated GitHub Actions workflow to run main and backend tests separately.

### Improved
- Integrated backend and application contributions.
- Expanded automated quality and security verification.
- Improved release and project documentation.

## [1.0.0] - 2026-12-13

### Added
- HMAC-SHA256 chained audit log (`linelift.security.audit.HMACAuditLog`)
  with `verify_chain()` tamper detection and structured security event tracking.
- Async Nager.Date public holiday client (`linelift.integrations.nager_date.NagerDateClient`)
  with timeout handling, TTL caching, and loading state hook.
- Responsive About view (`linelift.views.about.build`) with live audit chain verification.
- `.github/workflows/ci.yml` running Ruff, pytest-cov, Bandit, and pip-audit.
