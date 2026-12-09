# Recruiter-facing materials

## Summary

RetainIQ is an independent customer success engineering project that combines a Next.js workspace, a tenant-scoped FastAPI API, PostgreSQL business intelligence, and an evaluated synthetic churn model. The demo follows a practical customer success flow from account selection through risk interpretation, staff-reviewed outreach, and an auditable retention outcome. [Jade Paul Maël Enriquez](https://jadeenriquez.com)

## Résumé bullets

- Built a Next.js and FastAPI customer success platform with PostgreSQL, 16 calculated KPIs, cohort retention analysis, and an account workspace for subscription and marketplace models.
- Compared calibrated logistic regression and random forest churn models using 12,000 synthetic accounts and chronological splits. The selected model achieved 0.804 ROC-AUC and 0.478 average precision on a 2,000-account synthetic test set.
- Implemented tenant-scoped access controls, an approval-based drafting workflow, and deduplicated retention tasks and simulated event imports. Verified role isolation and workflow behavior with automated API and browser tests.

## LinkedIn announcement draft

I built RetainIQ to explore a question that comes up in customer success: when an account looks at risk, what should the team investigate and do next?

The demo combines customer health scoring, a calibrated churn model, PostgreSQL reporting, and internal retention playbooks. It also includes an AI copilot that separates verified account facts from editable outreach drafts. All customer data is fictional, and the default demo requires no API key.

The repository includes a guided walkthrough, screenshots, and the results of the held-out synthetic evaluation. [My portfolio](https://jadeenriquez.com)
