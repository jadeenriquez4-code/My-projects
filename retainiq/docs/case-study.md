# Case study

A CSM managing hundreds of accounts needs to see when engagement starts falling, why an account looks risky, and which intervention is feasible this week. A separate analyst needs retention metrics they can reproduce.

RetainIQ uses a chronological data model and distinguishes subscription economics from marketplace repeat behavior. The CSM workflow pairs an editable health policy with a separately trained, calibrated probability model. Notes, staff-reviewed ticket categories and retention task outcomes stay in the same tenant-scoped workflow.

A calibrated logistic regression won on validation average precision and reached 0.804 ROC-AUC and 0.478 average precision on the 2,000-row synthetic test set. At a 0.30 cutoff it identified 117 of 293 positives and flagged 125 negatives. The false negatives demonstrate why the demo also exposes adoption, billing and support triggers.

The architecture uses a single deployable API and a read-only public configuration. That makes it easier to review transactions and permissions. It also means rate limiting is process-local, the synthetic reporting period is fixed, and scale beyond the demo has not been benchmarked.
