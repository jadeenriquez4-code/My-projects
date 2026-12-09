# Architecture

The Next.js App Router renders the workspace and relays API requests through a same-origin route. FastAPI validates each request, resolves its database-backed session, and scopes data by tenant. SQLAlchemy connects to PostgreSQL by default in Compose, with SQLite available for development. Alembic owns schema changes.

```mermaid
flowchart LR
    Browser -->|"HTTPS / bearer session"| Next["Next.js workspace and API proxy"]
    Next -->|"Private REST"| API["FastAPI policy and workflows"]
    API --> DB[("PostgreSQL")]
    Seed["Seed and temporal model pipeline"] --> DB
    Seed --> Artifact["Trusted local churn artifact"]
    API --> Artifact
    API --> Demo["Deterministic draft provider"]
    API -. "Optional selected context" .-> AI["OpenAI"]
```

The training job is an offline build step. Account rows store the latest scores for sorting, while the prediction endpoint calculates local driver comparisons from the same artifact. No external computation is needed to browse the demo.
