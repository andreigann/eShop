# Security Rules

- Never read into, print, copy, or commit secrets unless the task specifically requires a safe secret-management operation.
- Do not store credentials, tokens, certificates, production datasets, or personal data in prompts, logs, work-item artifacts, or generated documentation.
- Preserve existing authentication and authorization boundaries. Verify ownership and access checks at the object/resource level.
- Validate untrusted input at trust boundaries and use parameterized database access and safe output encoding.
- Avoid leaking sensitive values in logs, telemetry, exception details, or API responses.
- Treat dependency additions, outbound network calls, file operations, deserialization, and configuration changes as security-relevant.
- Security review findings must cite affected code and distinguish confirmed vulnerabilities from recommendations.
