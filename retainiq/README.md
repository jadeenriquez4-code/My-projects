# RetainIQ

[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

RetainIQ is an independent customer success intelligence portfolio project by **Jade Paul Maël Enriquez**. It helps a CSM move from portfolio-level churn signals to an account investigation, an explainable next action, and a tracked retention outcome. The repository uses fictional subscriptions, purchases, feedback and support events.

![RetainIQ executive dashboard showing recurring revenue, risk and customer health](docs/screenshots/overview.png)

[Customer 360 screenshot](docs/screenshots/customer-360.png) · [Copilot screenshot](docs/screenshots/copilot.png) · [Retention playbook screenshot](docs/screenshots/playbooks.png)

## Try it

From the RetainIQ repository root, with Docker and Compose installed:

```sh
docker compose up --build --wait
```

Open **http://localhost:3000** and select **Open read-only demo**. For a local write-enabled walkthrough, sign in as `csm@retainiq.example` with `RetainIQ-demo-2026`. The local administrator and analyst accounts use `admin@retainiq.example` and `analyst@retainiq.example` with the same local demo password. The API reference is at **http://localhost:8100/docs**. Set `WEB_PORT` or `API_PORT` if either port is in use.

1. Open **Churn Intelligence** and select an account. Compare the health contributions with the feature changes behind its prediction.
2. In a local CSM session, launch a matching playbook and track it under **Retention Playbooks**. Enter a sample outcome to complete the task.
3. Generate a structured briefing in **AI Copilot**, edit and approve the draft for download, then compare acquisition cohorts in **Reports**.

[Full demo guide](docs/demo-guide.md)

## What it demonstrates

| Workspace | What you can do |
| --- | --- |
| Executive overview and reports | Compare 16 calculated KPIs, filter by calendar month, segment and business model, inspect cohort retention, and export metrics |
| Customer 360 and health | Filter accounts, inspect product and revenue history, review support and onboarding events, and add internal notes |
| Churn intelligence | Sort by estimated probability, inspect individual drivers, and distinguish model risk from configurable health bands |
| Workflows | Review a milestone funnel, launch one of nine triggered playbooks, and record auditable task outcomes |
| Voice of the customer | Rank themes by frequency and associated MRR, monitor sentiment and reasons, and correct a ticket category |
| Copilot and mock integrations | Draft a briefing or reviewable outreach using a local deterministic provider, ingest mock JSON or CSV events, and test deduplication |
| Security administration | Configure health factors and thresholds, choose optional milestones and active triggers, and review a tenant audit log |

## Architecture

Next.js and TypeScript render a responsive Tailwind and shadcn-style component interface with Recharts. The frontend proxies requests to a FastAPI and Pydantic REST service. SQLAlchemy and Alembic manage the PostgreSQL schema, and pandas, NumPy and scikit-learn generate and evaluate the churn model.

```mermaid
flowchart LR
  A["Recruiter or CSM"] --> B["Next.js workspace"]
  B --> C["FastAPI / tenant authorization"]
  C --> D[("PostgreSQL snapshots and events")]
  E["Synthetic generator and model trainer"] --> D
  E --> F["Calibrated churn artifact"]
  C --> F
  C --> G["Deterministic AI provider"]
```

[System architecture](docs/architecture.md) · [Database ER diagram and dictionary](docs/data-dictionary.md) · [API reference](docs/api-reference.md) · [Security architecture](docs/security-architecture.md)

## Model results

A chronological split trained, calibrated, selected, and tested on separate cohorts from 12,000 reproducibly generated accounts. Logistic regression won validation average precision over a random forest. On 2,000 held-out synthetic accounts it reached **0.804 ROC-AUC**, **0.478 average precision**, and **0.101 Brier score**. At the fixed 0.30 threshold, precision was **0.483**, recall **0.399**, and F1 **0.437**. The confusion matrix was **1,582 TN, 125 FP, 176 FN, 117 TP**.

The synthetic label process shapes these results. The model card explains class balance, leakage prevention, calibration, local explanations, and limits on generalization. [Model card](docs/model-card.md) · [Raw evaluation](data/evaluation.json) · [Business case study](docs/case-study.md)

## Develop and test

For a local SQLite workflow, use Python 3.12 and Node.js 22 or newer. Set `DATABASE_URL` to use PostgreSQL instead.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
./scripts/bootstrap.sh
uvicorn backend.api:app --port 8100
```

In another terminal run `cd frontend && npm ci && npm run dev`.

```sh
ruff check backend ml tests
python -m pytest --cov=backend -q
cd frontend && npm run lint && npm run typecheck && npm run test && npm run build
```

For PostgreSQL-specific assertions, set `TEST_DATABASE_URL` to a **disposable, empty test database**. The suite upgrades, downgrades, and re-upgrades its schema. For browser checks run `pip install playwright`, `python -m playwright install chromium`, and `python tests/browser_flow.py` against a fresh local instance with the CSM login enabled.

Run `python -m ml.explore /tmp/retainiq-data` for the historical training export and descriptive analysis. The [SQL examples](analytics/) include cohort retention, recurring revenue and subscription churn. The [metric guide](docs/business-metrics.md) explains denominator choices.

## Verification

The PostgreSQL suite passed 8 tests with 92.31% backend statement coverage. Two frontend component tests passed. Desktop and mobile Chromium verified the full CSM walkthrough. Both container images built locally. The Docker daemon ran out of storage while creating the full Compose stack, so the browser walkthrough ran against the standalone Next.js server, FastAPI, and PostgreSQL. The GitHub Actions workflows are configured to run after publication.

## Deployment and limits

[Deployment guide](docs/deployment.md) · [Threat model](docs/threat-model.md) · [Implementation checklist](docs/progress.md)

The read-only configuration is ready to run against a separate synthetic database. A persistent public service was not deployed. The main navigation and overview support English and French, and detailed operational forms still include English labels. Health and prediction explanations use the latest synthetic snapshot. The local rate limiter is process-local. Vendor adapters are simulated, and the optional paid AI provider requires explicit configuration. Future work includes distributed quotas, richer workflow configuration, complete localization, and validation on independently sourced data.

**Author** · Jade Paul Maël Enriquez · [Professional portfolio](https://jadeenriquez.com)
**License** · [MIT](LICENSE)
