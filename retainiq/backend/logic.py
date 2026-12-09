from datetime import date

AS_OF = date(2026, 10, 31)
MONTHS = [f"2026-{month:02d}" for month in range(1, 11)]
WEIGHTS = {
    "usage": 13, "recency": 10, "onboarding": 15, "purchases": 6, "subscription": 7,
    "failures": 10, "tickets": 8, "escalations": 12, "csat": 9, "trend": 10,
}
DEFAULT_CONFIG = {
    "weights": WEIGHTS, "at_risk": 45, "healthy": 72,
    "milestones": ["registered", "configured", "activated", "repeat"],
    "playbooks": {},
}
PLAYBOOKS = {
    "onboarding": ("New customer onboarding", "Send a setup checklist for staff approval.", "normal"),
    "engagement": ("Declining engagement", "Review usage and offer a workflow check-in.", "normal"),
    "high-value": ("High-value account risk", "Prepare an account recovery plan with the owner.", "high"),
    "payments": ("Failed payment", "Verify billing status and draft payment guidance.", "high"),
    "technical": ("Unresolved technical issue", "Confirm the escalation owner and next update.", "high"),
    "cancellation": ("Cancellation request", "Document the reason and propose a retention conversation.", "high"),
    "win-back": ("Win-back", "Review prior friction and draft a reactivation offer.", "normal"),
    "activation": ("Incomplete activation", "Schedule a milestone coaching session.", "normal"),
    "repeat": ("Repeat-purchase recovery", "Review purchase friction and suggest a follow-up.", "normal"),
}
ISSUES = {
    "Access": ("login", "access", "password"),
    "Billing": ("invoice", "payment", "refund"),
    "Integration": ("sync", "import", "api"),
    "Onboarding": ("setup", "training", "activation"),
    "Performance": ("slow", "timeout", "latency"),
}


def classify(message):
    lowered = message.casefold()
    return next((name for name, words in ISSUES.items() if any(word in lowered for word in words)), "Other")


def health(features, config, model, active=True):
    f = features
    scores = {
        "usage": f["usage"] / 25,
        "recency": 1 - f["recency"] / 30,
        "onboarding": f["onboarding"],
        "purchases": f["purchases"] / 4,
        "subscription": int(active),
        "failures": 1 - f["failures"] / 3,
        "tickets": 1 - f["tickets"] / 6,
        "escalations": 1 - f["escalations"] / 2,
        "csat": ((f["csat"] if f["csat"] is not None else 3) - 1) / 4,
        "trend": (f["trend"] + 1) / 2,
    }
    applicable = {key: value for key, value in config["weights"].items()
                  if key != ("purchases" if model == "subscription" else "subscription")}
    total = sum(applicable.values())
    contributions = {
        key: round(100 * weight / total * min(1, max(0, scores[key])), 2)
        for key, weight in applicable.items()
    }
    score = round(sum(100 * weight / total * min(1, max(0, scores[key]))
                      for key, weight in applicable.items()))
    band = "At risk" if score < config["at_risk"] else "Healthy" if score >= config["healthy"] else "Watch"
    return {"score": score, "band": band, "contributions": contributions}


def playbook_matches(account, current, events, config, account_health):
    f = account.features
    flags = {
        "onboarding": (AS_OF - date.fromisoformat(account.acquired)).days <= 30,
        "engagement": f["trend"] < -.15,
        "high-value": bool(current and current.mrr >= 450 and account_health["band"] == "At risk"),
        "payments": f["failures"] > 0 or any(event.kind == "payment_failed" for event in events),
        "technical": f["escalations"] > 0 or any(
            event.kind == "ticket" and event.payload.get("status") == "open" for event in events),
        "cancellation": any(event.kind == "cancellation" for event in events),
        "win-back": bool(current and not current.active),
        "activation": f["onboarding"] < .75,
        "repeat": account.model == "marketplace" and f["purchases"] <= 1,
    }
    return [key for key, flag in flags.items() if flag and config["playbooks"].get(key, True)]
