# Security policy

Nexus is a small-scope portfolio deployment, not a security-critical service.
Do not upload regulated, confidential, or production customer data.

## Reporting

For a private repository, report suspected vulnerabilities to the maintainer
directly. Do not publish credentials, tokens, private datasets, or exploit
details in an issue.

## Current controls

- Argon2 password hashing and short-lived JWTs.
- HttpOnly SameSite browser sessions; bearer tokens are limited to automation.
- Server-side workspace ownership checks on every private resource.
- Strict request schemas, CSV-only uploads, upload size limits, content hashes,
  sanitized filenames, and artifact path containment.
- Production configuration rejects the development secret and wildcard CORS.
- Caddy terminates HTTPS and applies HSTS/security headers.
- CI runs Ruff, mypy, pytest, Bandit, pip-audit, and npm audit.

Before handling sensitive data, add managed secrets, encrypted backups, malware
scanning, centralized logs, rate limiting, dependency update automation, and an
independent security review.
