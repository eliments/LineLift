# Changelog

## [1.0.0] - 2026-12-13
### Added
- HMAC-SHA256 chained audit log (`linelift.security.audit.HMACAuditLog`)
with `verify_chain()` tamper detection and structured security event tracking.
- Async Nager.Date public holiday client (`linelift.integrations.nager_date.NagerDateClient`)
with timeout handling, TTL caching, and loading state hook.
- Responsive About view (`linelift.views.about.build`) with live audit chain verification.
- .github/workflows/ci.yml running Ruff, pytest-cov, Bandit, and pip-audit.
