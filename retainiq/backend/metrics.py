from collections import Counter
from datetime import date

from sqlalchemy import select

from backend.db import Account, Event, Snapshot
from backend.logic import MONTHS, health

DEFINITIONS = {
    "customers": "Active accounts in the selected month.",
    "mrr": "End-of-month recurring subscription revenue in CAD.",
    "arr": "Selected-month MRR multiplied by 12.",
    "grr": "Prior-month cohort MRR retained, capping each account at its starting MRR.",
    "nrr": "Current MRR from prior-month subscribers divided by their prior MRR.",
    "churn": "Share of prior-month active accounts inactive in the selected month.",
    "repeat": "Share of marketplace buyers this month with at least two recorded purchases to date.",
    "risk": "Current subscription MRR associated with at-risk health scores.",
    "clv": "Illustrative subscription revenue LTV proxy, subscription ARPA divided by monthly subscription logo churn.",
    "arpa": "Selected-month MRR divided by paying subscription accounts.",
    "cac": "Average synthetic acquisition spend for accounts acquired in the month.",
    "csat": "Average feedback rating out of 5 recorded in the selected month.",
    "nps": "Percent promoters (9–10) minus percent detractors (0–6).",
    "resolution": "Mean resolution hours among resolved tickets recorded in the selected month.",
    "completion": "Share of registered accounts activated by the end of the selected month.",
    "ttfv": "Mean days from registration to activation among activated accounts.",
}


def ratio(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else None


def dashboard(db, tenant, month, segment, config, model=None):
    query = select(Account).where(Account.tenant == tenant, Account.acquired <= month + "-31")
    if segment:
        query = query.where(Account.segment == segment)
    if model:
        query = query.where(Account.model == model)
    accounts = {a.id: a for a in db.scalars(query)}
    snapshots = list(db.scalars(select(Snapshot).join(Account).where(
        Account.tenant == tenant, Snapshot.month <= month, Snapshot.account_id.in_(accounts))))
    events = list(db.scalars(select(Event).where(Event.tenant == tenant,
                                                  Event.account_id.in_(accounts),
                                                  Event.occurred <= month + "-31")))
    current = {s.account_id: s for s in snapshots if s.month == month}
    prev_month = MONTHS[MONTHS.index(month) - 1] if month != MONTHS[0] else ""
    previous = {s.account_id: s for s in snapshots if s.month == prev_month and s.active}
    active = {key: row for key, row in current.items() if row.active}
    prior_mrr = sum(row.mrr for row in previous.values())
    mrr = sum(row.mrr for row in active.values())
    prior_subscribers = {key: row for key, row in previous.items() if row.mrr > 0}
    arpa = ratio(mrr, sum(row.mrr > 0 for row in active.values()))
    sub_churn = ratio(sum(key not in active for key in prior_subscribers), len(prior_subscribers))
    buyers = {key for key, row in current.items() if row.purchases}
    purchases = Counter()
    for row in snapshots:
        purchases[row.account_id] += row.purchases
    feedback = [event.payload for event in events if event.kind == "feedback" and event.occurred[:7] == month]
    tickets = [event.payload["resolution_hours"] for event in events if event.kind == "ticket"
               and event.occurred[:7] == month and event.payload.get("resolution_hours") is not None]
    activated = {}
    funnel = {}
    for stage in config["milestones"]:
        matches = {}
        for event in events:
            if event.kind == "milestone" and event.payload.get("stage") == stage:
                first = matches.get(event.account_id, event.occurred)
                matches[event.account_id] = min(first, event.occurred)
        funnel[stage] = len(matches)
        if stage == "activated":
            activated = matches
    # Latest-only feature measures cannot be backfilled into historical charts.
    health_by_id = {key: health(accounts[key].features, config, accounts[key].model, row.active)
                    for key, row in active.items()} if month == MONTHS[-1] else {}
    cohort_groups = {}
    for key, account in accounts.items():
        cohort_groups.setdefault(account.acquired[:7], set()).add(key)
    trend = []
    cohorts = []
    for period in MONTHS[:MONTHS.index(month) + 1]:
        period_rows = [row for row in snapshots if row.month == period]
        trend.append({"month": period, "mrr": round(sum(row.mrr for row in period_rows), 2),
                      "transactions": round(sum(row.transaction_revenue for row in period_rows), 2),
                      "active": sum(row.active for row in period_rows)})
        retained = {row.account_id for row in period_rows if row.active}
        for cohort, members in sorted(cohort_groups.items()):
            if cohort <= period:
                cohorts.append({"cohort": cohort, "month": period,
                                "rate": ratio(len(retained & members), len(members))})
    acquired = [a.acquisition_cost for a in accounts.values() if a.acquired[:7] == month]
    return {
        "metrics": {
            "customers": len(active), "mrr": round(mrr, 2), "arr": round(mrr * 12, 2),
            "grr": ratio(sum(min(row.mrr, current[key].mrr if key in current else 0)
                             for key, row in previous.items()), prior_mrr),
            "nrr": ratio(sum(current[key].mrr for key in prior_subscribers if key in current), prior_mrr),
            "churn": ratio(sum(key not in active for key in previous), len(previous)),
            "repeat": ratio(sum(purchases[key] >= 2 for key in buyers), len(buyers)),
            "risk": round(sum(active[key].mrr for key, result in health_by_id.items()
                              if result["band"] == "At risk"), 2) if month == MONTHS[-1] else None,
            "clv": round(arpa / sub_churn, 2) if arpa is not None and sub_churn else None,
            "arpa": arpa, "cac": ratio(sum(acquired), len(acquired)),
            "csat": ratio(sum(row["csat"] for row in feedback), len(feedback)),
            "nps": ratio(100 * sum((row["nps"] >= 9) - (row["nps"] <= 6) for row in feedback), len(feedback)),
            "resolution": ratio(sum(tickets), len(tickets)),
            "completion": ratio(len(activated), len(accounts)),
            "ttfv": ratio(sum((date.fromisoformat(day) - date.fromisoformat(accounts[key].acquired)).days
                              for key, day in activated.items()), len(activated)),
        },
        "definitions": DEFINITIONS, "trend": trend, "cohorts": cohorts, "funnel": funnel,
        "health": dict(Counter(item["band"] for item in health_by_id.values())),
    }
