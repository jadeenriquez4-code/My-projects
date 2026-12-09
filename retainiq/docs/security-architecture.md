# Security architecture

- Passwords are stored as Argon2 hashes. Opaque bearer tokens are kept in page memory and stored as SHA-256 digests in the session table. Sessions expire in eight hours and logout revokes the active token.
- The administrator manages thresholds, playbook toggles and audit logs. The CSM manages notes, feedback and tasks. Analysts and the public demo account are read-only.
- Server-side tenant filters protect accounts, events, settings and tasks. The API ignores client assertions of tenant identity. SQLAlchemy uses bound parameters.
- The demo rate limiter applies per IP to login and per account to authenticated actions, with a lower rate for copilot requests. It is in-memory and process-local.
- Next.js relays requests to a configured private backend, limits body size, and avoids caching API responses. Browser CORS origins are explicit; production should use HTTPS and restrict backend ingress.
- Staff mutations create tenant-scoped audit records. Unique constraints prevent duplicate event imports and playbook tasks. No live integration executes outgoing actions.
- OpenAI is opt-in, disabled for read-only roles, and receives account aggregates, synthetic names, and category labels. The API validates the returned shape. The browser separates verified facts from draft advice.

## Sample customer security questionnaire

| Question | Demo answer |
| --- | --- |
| Can a tenant read another tenant’s accounts? | The API filters by authenticated tenant and returns 404 for out-of-tenant IDs. Integration tests cover cross-tenant reads. |
| Can a read-only role change customer data? | Backend role checks reject updates with 403. Public mode also refuses privileged sign-in and previously issued privileged sessions. |
| How are secrets managed? | Runtime variables, untracked local environment files and optional BuildKit secret mounting for build certificates. |
| Is a generated draft sent to customers? | Draft text is editable and can be exported after review. The demo exposes no send or refund endpoint. |
| What audit evidence is available? | Administrators can review staff changes and sign-ins for their tenant. Logs are database rows and would need external immutable retention for a production deployment. |
| Is the app certified or approved for regulated data? | This portfolio uses fictional data exclusively and has no independent certification or assessment. |
