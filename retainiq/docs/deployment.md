# Deployment

## Local Docker Compose

Docker Compose builds the app and API, starts PostgreSQL, runs Alembic and seeds synthetic data. Copy `.env.example` to `.env` if you need to override local port or password defaults. Database state persists in the Compose volume. The frontend and API host bindings are loopback by default.

When a managed network intercepts TLS, supply its trusted CA bundle to the Docker build as an optional BuildKit secret called `build-ca` for both build targets. Keep certificate verification enabled.

## Hosted read-only demo

1. Run the frontend standalone image on a Node container host with HTTPS, such as a suitable low-cost container service.
2. Run the API Python image on a private service, such as a private container service in the same network. Set `PUBLIC_DEMO=1`, `AI_PROVIDER=demo`, `DATABASE_URL`, `ALLOWED_HOSTS`, and `CORS_ORIGINS`. The public-demo seed permits only the read-only reviewer role. Existing writer sessions are refused in this mode.
3. Use a separate PostgreSQL database, for example a managed PostgreSQL development instance with TLS and an independently managed password. Use only generated data. Run migrations and seeding once before scaling API workers.
4. Set frontend `API_INTERNAL_URL` to the backend private endpoint. Do not place credentials in a frontend public environment variable. Verify sign-in, directory browsing and an attempted mutation from the demo identity before sharing.
5. Add resource and request limits appropriate to the host. Rotate any local default passwords, use HTTPS end to end, centralize rate limiting and logs, and review dependency scans before exposing the service.

No cloud account, hosted database, model key or paid service is required for the local experience.

## Publish the local Git repository

With a GitHub session that can create repositories for the account, run from the RetainIQ checkout:

```sh
gh repo create jadeenriquez4-code/retainiq --public \
  --description "AI-powered customer success and retention intelligence platform featuring predictive churn analytics, explainable customer health scoring, lifecycle automation and business intelligence." \
  --source=. --remote=origin --push
```

If an empty repository already exists, run:

```sh
git remote add origin https://github.com/jadeenriquez4-code/retainiq.git
git push -u origin main
```

Open the Actions tab after the first push to inspect the CI results. This workspace's GitHub integration returned HTTP 403 for repository creation.
