-- PostgreSQL. Execute one statement at a time with a bound :tenant parameter.
-- Revenue and logo churn compare existing customers to the previous month.
WITH monthly AS (
  SELECT s.* FROM snapshots s JOIN accounts a ON a.id = s.account_id WHERE a.tenant = :tenant
), baseline AS (
  SELECT p.month AS prior_month, p.mrr AS opening_mrr, p.active AS opening_active,
         COALESCE(n.mrr, 0) AS closing_mrr, COALESCE(n.active, false) AS closing_active
  FROM monthly p LEFT JOIN monthly n ON n.account_id = p.account_id
    AND n.month = to_char(to_date(p.month || '-01', 'YYYY-MM-DD') + interval '1 month', 'YYYY-MM')
)
SELECT prior_month,
       COUNT(*) FILTER (WHERE opening_active AND NOT closing_active)::numeric /
           NULLIF(COUNT(*) FILTER (WHERE opening_active), 0) AS logo_churn,
       SUM(LEAST(opening_mrr, closing_mrr)) / NULLIF(SUM(opening_mrr), 0) AS grr,
       SUM(closing_mrr) FILTER (WHERE opening_mrr > 0) / NULLIF(SUM(opening_mrr), 0) AS nrr
FROM baseline WHERE prior_month < (SELECT MAX(month) FROM monthly)
GROUP BY prior_month ORDER BY prior_month;

-- Recurring revenue and customer segmentation. Marketplace transaction revenue stays separate.
SELECT s.month, a.segment, a.model, COUNT(*) FILTER (WHERE s.active) AS active_accounts,
       SUM(s.mrr) AS mrr, SUM(s.transaction_revenue) AS marketplace_revenue
FROM snapshots s JOIN accounts a ON a.id = s.account_id
WHERE a.tenant = :tenant GROUP BY s.month, a.segment, a.model ORDER BY s.month, a.segment;

-- Acquisition cohort retention. Rows exist for every month from acquisition forward.
SELECT LEFT(a.acquired, 7) AS cohort, s.month, AVG(s.active::int) AS retained_share
FROM accounts a JOIN snapshots s ON s.account_id = a.id WHERE a.tenant = :tenant
GROUP BY cohort, s.month ORDER BY cohort, s.month;

-- Share of this month's marketplace buyers who reached two lifetime purchases.
WITH history AS (
  SELECT s.*, SUM(purchases) OVER (PARTITION BY a.id ORDER BY month) AS lifetime_purchases
  FROM snapshots s JOIN accounts a ON a.id = s.account_id
  WHERE a.tenant = :tenant AND a.model = 'marketplace'
)
SELECT month, AVG((lifetime_purchases >= 2)::int) FILTER (WHERE purchases > 0) AS repeat_share
FROM history GROUP BY month ORDER BY month;

-- Registered-to-activated conversion and mean time to first value.
WITH milestones AS (
  SELECT a.id, MIN(a.acquired::date) AS registered,
         MIN(e.occurred::date) FILTER (WHERE e.payload->>'stage' = 'activated') AS activated
  FROM accounts a LEFT JOIN events e ON e.account_id = a.id AND e.tenant = a.tenant AND e.kind = 'milestone'
  WHERE a.tenant = :tenant GROUP BY a.id
)
SELECT AVG((activated IS NOT NULL)::int) AS activation_rate,
       AVG(activated - registered) AS mean_days_to_value FROM milestones;

-- Monthly support complaint trends.
SELECT LEFT(occurred, 7) AS month, payload->>'category' AS category, COUNT(*) AS tickets
FROM events WHERE tenant = :tenant AND kind = 'ticket'
GROUP BY month, category ORDER BY month, tickets DESC;

-- Subscription revenue LTV proxy from billed ARPA over monthly subscription logo churn.
WITH subscription AS (
  SELECT s.* FROM snapshots s JOIN accounts a ON a.id = s.account_id
  WHERE a.tenant = :tenant AND a.model = 'subscription'
), periods AS (
  SELECT s.month, AVG(s.mrr) FILTER (WHERE s.mrr > 0) AS arpa,
         COUNT(*) FILTER (WHERE p.active AND NOT s.active)::numeric /
           NULLIF(COUNT(*) FILTER (WHERE p.active), 0) AS churn
  FROM subscription s LEFT JOIN subscription p ON p.account_id = s.account_id
    AND p.month = to_char(to_date(s.month || '-01', 'YYYY-MM-DD') - interval '1 month','YYYY-MM')
  GROUP BY s.month
)
SELECT month, arpa / NULLIF(churn, 0) AS revenue_ltv_proxy FROM periods ORDER BY month;

-- Revenue by supplied risk flag. :risk_threshold is a model probability, separate from the app's health-based at-risk metric.
SELECT s.month, SUM(s.mrr) FILTER (WHERE a.churn_probability >= :risk_threshold) AS model_flagged_mrr
FROM snapshots s JOIN accounts a ON a.id = s.account_id
WHERE a.tenant = :tenant AND s.month = :snapshot_month GROUP BY s.month;
