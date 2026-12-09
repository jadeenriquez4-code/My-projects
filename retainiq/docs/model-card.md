# Model card

**Purpose.** Estimate synthetic 30-day account churn and help staff prioritize investigation. The model is a demonstration of evaluation design. Use domain and outcome validation before applying this approach to operational decisions.

**Population.** 12,000 fictional accounts, one feature snapshot per account, grouped in 12 monthly cohorts. Activity, recency, onboarding, purchase counts, subscription flag, failed payments, tickets, escalations, CSAT and trend precede the independently drawn future label. About 13.8% of CSAT values are missing.

**Protocol.** Months 0–6 train (7,000 rows), month 7 calibrates (1,000), months 8–9 select (2,000), and months 10–11 test (2,000). Mean imputation is fit on training data. Class weighting addresses imbalance. Sigmoid calibration uses the separate calibration month. The selected classifier is logistic regression, with validation average precision 0.4515 versus 0.4421 for the random forest. Classification uses a preselected 0.30 threshold. No XGBoost run was required for that comparison.

| Held-out metric | Measured |
| --- | ---: |
| Precision | 0.4835 |
| Recall | 0.3993 |
| F1 | 0.4374 |
| ROC-AUC | 0.8039 |
| PR-AUC (average precision) | 0.4785 |
| Brier score | 0.1012 |

The test prevalence is 14.65%. Confusion matrix entries are TN 1,582, FP 125, FN 176, TP 117. Run `python -m ml.pipeline` to reproduce the output in [evaluation.json](../data/evaluation.json).

**Explainability.** Held-out permutation importance measures the change in average precision after shuffling each feature. Per-account drivers are signed probability differences when one observed feature is replaced by its training median. They are sensitivity checks and do not imply causation. The separate health score is a configurable business rule.

**Limitations.** The data-generating process embeds a relationship between engagement and churn. Synthetic probabilities do not establish real-world utility or calibration. The latest application seeds use an independent random seed and are separate from the test fold. Sample minority patterns, missingness and monthly drift are designed, so they cannot establish fairness across real customer groups or operating models.
