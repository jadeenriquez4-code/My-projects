# Business intelligence queries

Run a selected statement in a PostgreSQL SQL client. Bind `tenant` from trusted application context. The model-risk query also binds `snapshot_month` and `risk_threshold`.

| Question | Query |
| --- | --- |
| How much prior recurring revenue survived contraction and churn? | First query caps account MRR for GRR and includes expansion for NRR. Newly acquired accounts contribute to neither ratio. |
| Are subscriptions or marketplace activity driving sales? | The second query groups both revenue measures by operating model and segment. |
| Which acquisition cohorts retain accounts over time? | Compare active shares by cohort and observation month. |
| How many current buyers returned for another purchase? | The window function accumulates purchases before computing each monthly share. |
| How quickly do users activate? | The milestone query finds the first recorded activation per account. |
| Which support problems grew? | The ticket query groups the reviewed or rule-assigned category over time. |
| How much might a subscription account be worth? | The LTV proxy divides monthly ARPA by subscription logo churn and returns SQL NULL when the denominator is unavailable. |
| How much MRR is associated with our predictive risk threshold? | The final query uses a latest-snapshot model flag. The executive dashboard separately uses a health-band rule. |
