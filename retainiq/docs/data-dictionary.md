# Data dictionary

```mermaid
erDiagram
  USER ||--o{ SESSION : authenticates
  ACCOUNT ||--o{ SNAPSHOT : records
  ACCOUNT ||--o{ EVENT : produces
  ACCOUNT ||--o{ TASK : receives
  ACCOUNT {
    string id PK
    string tenant
    string model
    string acquired
    json features
    float churn_probability
  }
  SNAPSHOT {
    string account_id PK, FK
    string month PK
    float mrr
    int purchases
    float transaction_revenue
    boolean active
  }
  EVENT {
    string id PK
    string account_id FK
    string tenant
    string provider
    string external_id
    json payload
  }
```

| Entity | Unit and purpose |
| --- | --- |
| Account | Fictional organization, assigned owner, segment, operating model, acquisition date and CAD acquisition spend. |
| Snapshot | One account and calendar month. MRR is CAD per month. Transactions, usage and purchases are recorded totals. Activity records account lifecycle state for churn and retention. |
| Event | Dated milestone, support ticket, feedback, note, cancellation, refund, or billing issue. Vendor simulation is deduplicated by tenant, provider and external ID. |
| Task | One account and playbook per reporting cycle. Stores priority, owner, due date, status and staff outcome. |
| User and session | Tenant and role membership, Argon2 password hash, hashed opaque session ID and expiry. |
| Settings | Tenant health weights, band thresholds, configured milestone sequence and trigger toggles. |
| Audit | Tenant, actor, operation, subject and UTC timestamp. |
