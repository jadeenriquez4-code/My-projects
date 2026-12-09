# Threat model

Scope covers the browser, frontend proxy, API, tenant database, synthetic connectors and optional model provider.

| Risk | Control | Residual work |
| --- | --- | --- |
| Credential guessing | Argon2, dummy hash for unknown emails, login throttling and token revocation | Centralized rate limiting and an identity provider |
| Cross-tenant data access | Derive tenant from session, scope route queries, test foreign IDs | PostgreSQL row-level policies and independent penetration testing |
| Duplicate webhook and task retries | Unique database constraints and transactional conflict handling | Trusted vendor signing keys and replay windows for live connectors |
| Overbroad AI context or fabricated advice | Narrow structured context, validation, review, no external action | Redaction, model evaluation and opt-in governance for real data |
| Malicious input or bulk submissions | Typed validation, row limits, bound queries, React escaping | WAF, security monitoring and capacity tests |
| Unauthorized public writes | Read-only demo identity, public-mode authorization gate | Dedicated demo database and reset policy for any shared hosted sandbox |
| Dependency or secret exposure | CI scans, tracked example env, optional build certificates through secret mounts | Patch cadence, restricted CI credentials and deploy-time scanning |

The user browser and optional external model cross trust boundaries. PostgreSQL and the private API should only be reachable by authorized service operators and workloads. See the [data flow](architecture.md).
