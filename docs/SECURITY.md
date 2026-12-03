# Security

The primary assets are passwords, session and reset credentials, customer rows and report content. Threats include unauthorized workspace access, cross-site requests, session replay, expensive-job abuse and unsafe exports.

Implemented protections include Argon2id password verification, SHA-256 session and recovery token digests, HTTP-only session cookies, CSRF checks on authenticated writes, rate limits on authentication routes, server-side dataset and job ownership checks, parameterized ORM statements, bounded upload sizes, XLSX expanded-size checks and spreadsheet-safe values. Secure cookies are configurable for HTTPS. Public sample analytics are read-only.

For production, add monitoring and alerting, protect the artifact volume and development mail spool, verify the provider's proxy trust configuration before using forwarded client IPs, and add distributed abuse limits and explicit retention enforcement. Authentication limits are in process. SMTP delivery, transport settings and public proxy behavior require separate production verification.
