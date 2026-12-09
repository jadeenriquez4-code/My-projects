# Business metrics

The dashboard documents each selected-month denominator in Reports and CSV exports. The funnel is cumulative through month-end, while MRR, feedback, CAC and support resolution are period metrics. Health and risk revenue use the latest feature snapshot only.

- Count paying subscription accounts for ARPA. Report marketplace transactions separately and include active marketplace accounts in overall logo churn.
- Compute GRR and NRR from the previous subscription cohort. GRR caps each account at opening MRR. NRR includes expansion. Add no revenue from new accounts to either numerator.
- Repeat rate counts current marketplace buyers with at least two purchases recorded to date.
- Use acquisition cohorts to show active status over months. A cohort with no available prior period has no retention value for that period.
- Treat CLV as a revenue proxy from subscription ARPA over observed monthly subscription logo churn. Synthetic margins, cost-to-serve and discounting are outside the proxy.
- CX metrics count recorded feedback and resolved tickets. No value is reported when the denominator is zero.
- The latest health distribution reflects active accounts. Model probability and the health-risk flag answer separate questions.

See [PostgreSQL examples](../analytics/) for related executable queries.
