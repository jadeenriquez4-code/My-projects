# Engineering decisions

- **Relational snapshots and events.** Monthly facts make preceding-cohort retention SQL inspectable. Dated events preserve the provenance of onboarding and customer support activity. PostgreSQL runs in Compose and SQLite offers a quick inspection path.
- **Rule score and statistical model.** The health score captures operational priorities; calibrated churn is a separate statistical signal. Balanced logistic and forest candidates provide interpretable trade-offs without an extra boosting dependency.
- **Controlled automation.** Recommendations lead to an internal task or an editable draft. Mutations are explicit staff operations. Mock providers share a validated normalized API.
- **Same-origin browser proxy.** The browser keeps only an in-memory token and does not require an external API origin. Private deployments can keep the API behind the frontend.
- **Date boundaries.** The reference snapshot ends October 31, 2026. Historical metrics derive from recorded events and monthly facts. Historical health is unavailable because the serving health factors exist only for the latest snapshot.
- **Portable demo mode.** OpenAI and public hosting are optional. Deterministic AI and local Compose support a zero-key walkthrough.

The workflow configuration is intentionally bounded in this implementation. Admins toggle built-in playbooks rather than writing new trigger expressions. The CSM explicitly launches an internal task. Onboarding settings enable predefined milestones, and the simulated adapters use a normalized schema rather than vendor-specific payload mappings. The fixed date reporting view and generated histories make the walkthrough reproducible.
