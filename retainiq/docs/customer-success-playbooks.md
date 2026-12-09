# Retention playbooks

| Playbook | Trigger | Recommended first step |
| --- | --- | --- |
| New customer onboarding | Joined in the last 30 days | Review setup readiness with the owner |
| Declining engagement | Trend below −15% | Identify the workflow that lost traction |
| High-value account risk | MRR at least CAD 450 and health at risk | Agree on an account recovery plan |
| Failed payment | Recorded payment failure | Confirm billing status and draft guidance |
| Technical issue | Escalation signal or open ticket | Confirm the escalation owner and next update |
| Cancellation | Cancellation event | Document the reason and proposed follow-up |
| Win-back | Account inactive in latest month | Review friction before proposing reactivation |
| Incomplete activation | Onboarding factor below 75% | Offer milestone coaching |
| Repeat recovery | Marketplace account with at most one purchase in latest feature window | Review purchasing friction |

Admins can toggle triggers by tenant. CSMs launch matching playbooks and update their owned workflow queue. The account owner is assigned automatically, and due dates use two days for high priority or seven for normal priority from the simulated as-of date. A database constraint permits one task per tenant, account, playbook and reporting month. Completion requires a recorded outcome. Launch and update are audited.
