# API reference

The running backend publishes Swagger at `http://localhost:8100/docs` and OpenAPI JSON at `/openapi.json`. With Compose, the port can be overridden through `API_PORT`.

Login returns a bearer token. Include it as `Authorization: Bearer <token>`. The server derives the tenant from the session, including for write paths. Resource IDs outside that tenant return 404.

| Endpoints | Purpose |
| --- | --- |
| POST /auth/login, /auth/logout | Create or revoke the current session |
| GET /overview, /reports/weekly | Historical KPI, cohort and weekly report views |
| GET /accounts, /accounts/{id}, /accounts/{id}/prediction | Directory, full account history and 30-day probability |
| POST /accounts/{id}/notes | Add an audited internal note |
| GET /playbooks, POST /accounts/{id}/playbooks, PATCH /tasks/{id} | View, launch and track internal tasks |
| GET /feedback, PATCH /feedback/{id} | Complaint analytics and category correction |
| POST /copilot/{id} | Structured internal draft with verified facts |
| POST /integrations/events, /integrations/csv | Mock event or batch ingest |
| GET and PUT /settings, GET /audit | Read settings, configure tenant controls and inspect audit events |

A mock event contains `provider,external_id,account_id,kind,occurred,message`. Supported provider names are `hubspot`, `salesforce`, `intercom`, `stripe` and `jira`. Use ISO dates, a real demo account, and an event ID scoped to the chosen provider. Origin systems are fixtures. Production ingestion would require vendor-specific signature verification and source mapping.
