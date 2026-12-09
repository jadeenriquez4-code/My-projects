import os
from datetime import date, timedelta

import joblib
import numpy as np
from argon2 import PasswordHasher
from sqlalchemy import select

from backend.db import Account, Event, SessionLocal, Setting, Snapshot, User
from backend.logic import AS_OF, DEFAULT_CONFIG, MONTHS, classify
from ml.pipeline import FEATURES, MODEL, generate, train

DEMO_PASSWORD = "RetainIQ-demo-2026"
NAMES = ["Northstar", "Juniper", "Aster", "Birch", "Mariner", "Cobalt", "Pioneer", "Orchard",
         "Foxglove", "Tamarack", "Alder", "Horizon"]
OWNERS = ["Camille Roy", "Morgan Lee", "Sam Rivers"]
TICKETS = [
    "Login access stopped after the role change", "Invoice shows a duplicate payment",
    "The roster import failed during nightly sync", "We need setup training for new staff",
    "The dashboard is slow during the afternoon",
]


def seed(factory=SessionLocal, size=420):
    if not MODEL.exists():
        train()
    rng = np.random.default_rng(81)
    frame = generate(seed=81, size=size)
    probabilities = joblib.load(MODEL)["model"].predict_proba(frame[FEATURES])[:, 1]
    with factory() as db:
        if db.scalar(select(User.id).limit(1)):
            return
        hasher = PasswordHasher()
        local_password = hasher.hash(os.getenv("DEMO_PASSWORD", DEMO_PASSWORD))
        demo_password = hasher.hash(DEMO_PASSWORD)
        public = os.getenv("PUBLIC_DEMO", "0") == "1"
        if public:
            db.add(User(tenant="demo", email="demo@retainiq.example", password=demo_password,
                        role="analyst", read_only=True))
        for tenant in ("demo", "other"):
            db.add(Setting(tenant=tenant, config=DEFAULT_CONFIG))
        db.add_all(User(tenant=tenant, email=email, password=demo_password if email == "demo@retainiq.example" else local_password, role=role, read_only=readonly)
                   for tenant, email, role, readonly in [
                       ("demo", "admin@retainiq.example", "admin", False),
                       ("demo", "csm@retainiq.example", "csm", False),
                       ("demo", "analyst@retainiq.example", "analyst", True),
                       ("demo", "demo@retainiq.example", "analyst", True),
                       ("other", "analyst@other.example", "analyst", True),
                   ] if not public)
        for index, row in frame.iterrows():
            identifier = f"A-{index + 1:04d}"
            tenant = "other" if index >= size - 10 else "demo"
            start = int(rng.integers(0, 10))
            acquired = date(2026, start + 1, int(rng.integers(1, 18)))
            model = "subscription" if row.subscription else "marketplace"
            segment = ("Enterprise", "Growth", "Small business")[index % 3]
            price = (780, 340, 115)[index % 3]
            stopped = bool(start < 8 and rng.random() < (.07 + probabilities[index] * .5))
            stop_month = int(rng.integers(start + 1, 10)) if stopped else 10
            features = {key: float(row[key]) if np.isfinite(row[key]) else None for key in FEATURES}
            db.add(Account(id=identifier, tenant=tenant, name=f"{NAMES[index % len(NAMES)]} {index + 1:03d}",
                           segment=segment, owner=OWNERS[index % 3], model=model,
                           acquired=acquired.isoformat(), acquisition_cost=float(rng.integers(90, 850)),
                           features=features, churn_probability=float(probabilities[index])))
            db.flush()

            def add(kind, occurred, payload):
                db.add(Event(tenant=tenant, account_id=identifier, provider="seed",
                             external_id=f"{identifier}-{kind}-{len(db.new)}",
                             kind=kind, occurred=occurred.isoformat(), payload=payload))

            for month_index in range(start, 10):
                active = month_index < stop_month
                latest = month_index == 9
                buys = int(row.purchases if latest else rng.poisson(1.8)) if active and model == "marketplace" else 0
                monthly_price = price * (1 + .05 * ((month_index + index) % 5 - 2))
                db.add(Snapshot(account_id=identifier, month=MONTHS[month_index], active=active,
                                mrr=round(monthly_price, 2) if active and model == "subscription" else 0,
                                purchases=buys, transaction_revenue=buys * (price // 3),
                                usage=int(row.usage if latest else rng.poisson(max(1, row.usage))) if active else 0))
            add("milestone", acquired, {"stage": "registered"})
            if row.onboarding >= .35:
                add("milestone", acquired + timedelta(days=2), {"stage": "configured"})
            activation = acquired + timedelta(days=int(rng.integers(4, 14)))
            if row.onboarding >= .75 and activation <= AS_OF:
                add("milestone", activation, {"stage": "activated"})
                if row.usage >= 12 and activation + timedelta(days=4) <= AS_OF:
                    add("milestone", activation + timedelta(days=4), {"stage": "repeat"})
            ticket_date = max(acquired, AS_OF - timedelta(days=int(rng.integers(0, 55))))
            for number in range(min(int(row.tickets), 4)):
                message = TICKETS[(index + number) % len(TICKETS)]
                open_ticket = number == 0 and row.escalations > 0
                add("ticket", ticket_date, {"text": message, "category": classify(message),
                                           "status": "open" if open_ticket else "resolved",
                                           "resolution_hours": None if open_ticket else int(rng.integers(2, 72)),
                                           "sentiment": "negative" if number == 0 else "neutral"})
            nps = int(rng.integers(0, 11))
            if features["csat"] is not None:
                add("feedback", ticket_date, {"csat": round(features["csat"], 2), "nps": nps})
            if stopped:
                add("cancellation", date(2026, stop_month + 1, 1),
                    {"reason": ["Budget", "Integration friction", "Low adoption"][index % 3]})
            if row.failures and index % 5 == 0:
                add("refund", ticket_date, {"reason": "Payment correction", "amount": 40})
        db.commit()


if __name__ == "__main__":
    seed()
