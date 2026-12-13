# Software Engineering Documentation

## 1. System Architecture & Project Structure
LineLift uses a modular dual-package layout separating the Flet 1.x frontend (src/linelift) from the backend services (ackend/linelift), managed by Hatchling in pyproject.toml.

## 2. Key Architectural Decisions & Design Patterns
- **Stack-Based Navigation:** App manages routes via self.hist with go() and ack(), supporting public routes (home, login, bout) and role-gated views (student, staff, dmin).
- **Responsive UI Layout:** Uses 640px mobile breakpoints and Flet ResponsiveRow column spans.
- **Async External API Integration (NagerDateClient):** Async httpx client for Nager.Date public holidays with timeout handling, in-memory TTL caching, and is_loading state hooks.

## 3. Quality Assurance, Testing & CI/CD Pipeline
- **Linting & Formatting:** Ruff (PEP 8, import sorting, bugbear, security rules).
- **Automated Testing:** Pytest with pytest-cov covering HMAC tamper detection, Nager.Date caching/timeouts, and smoke tests.
- **Continuous Integration:** .github/workflows/ci.yml runs Ruff, pytest-cov, Bandit, and pip-audit on every push and pull request to main.

## 4. Build, Packaging & Release Engineering
- **Packaging:** Hatchling builds linelift-1.0.0-py3-none-any.whl and linelift-1.0.0.tar.gz with dist/SHA256SUMS.txt.
- **Versioning:** Semantic Versioning (1.0.0) tracked in CHANGELOG.md and annotated Git tag.
