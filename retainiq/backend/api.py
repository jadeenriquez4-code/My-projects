import hashlib
import io
import csv
import os
import secrets
import time
from collections import Counter, defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from threading import Lock
from typing import Annotated, Literal

import httpx
import joblib
import pandas as pd
from argon2 import PasswordHasher
from starlette.middleware.trustedhost import TrustedHostMiddleware
from argon2.exceptions import VerificationError
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from backend.copilot import provider
from backend.db import Account, Audit, Event, Session, SessionLocal, Setting, Snapshot, Task, User
from backend.logic import AS_OF, DEFAULT_CONFIG, MONTHS, PLAYBOOKS, WEIGHTS, classify, health, playbook_matches
from backend.metrics import dashboard
from ml.pipeline import FEATURES, MODEL

app = FastAPI(title="RetainIQ", version="0.1.0")
hosts = os.getenv("ALLOWED_HOSTS")
if hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts.split(","))
app.add_middleware(CORSMiddleware, allow_origins=os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(","), allow_methods=["GET", "POST", "PATCH", "PUT"], allow_headers=["Authorization", "Content-Type"])
bearer = HTTPBearer(auto_error=False)
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(24))
rate_lock = Lock()
attempts = {}
WINDOW = 60


def db_session():
    with SessionLocal() as db:
        yield db


DB = Annotated[object, Depends(db_session)]


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def gate(key, limit):
    now = time.monotonic()
    with rate_lock:
        for entry in list(attempts):
            if attempts[entry][-1] <= now - WINDOW:
                del attempts[entry]
        queue = attempts.setdefault(key, deque())
        while queue and queue[0] <= now - WINDOW:
            queue.popleft()
        if len(queue) >= limit:
            raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "60"})
        queue.append(now)


def authenticate(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    session = db.get(Session, digest(credentials.credentials)) if credentials else None
    if not session or session.expires <= time.time():
        raise HTTPException(401, "Sign in required", headers={"WWW-Authenticate": "Bearer"})
    user = db.get(User, session.user_id)
    if user is None or (os.getenv("PUBLIC_DEMO") == "1" and user.email != "demo@retainiq.example"):
        raise HTTPException(401, "Sign in required")
    gate(("api", user.id), 600)
    return user


Current = Annotated[User, Depends(authenticate)]


def writer(user: Current):
    if user.read_only or user.role not in {"admin", "csm"}:
        raise HTTPException(403, "This role has read-only access")
    return user


def admin(user: Current):
    if user.read_only or user.role != "admin":
        raise HTTPException(403, "Administrator required")
    return user


Writer = Annotated[User, Depends(writer)]
Admin = Annotated[User, Depends(admin)]


def audit(db, user, action, target):
    db.add(Audit(tenant=user.tenant, actor=user.email, action=action, target=target,
                 occurred=datetime.now(timezone.utc).isoformat(timespec="seconds")))


def fields(entity, names):
    return {name: getattr(entity, name) for name in names.split()}


def get_account(db, user, account_id):
    account = db.scalar(select(Account).where(Account.id == account_id, Account.tenant == user.tenant))
    if account is None:
        raise HTTPException(404, "Account not found")
    return account


def account_events(db, user, account_id):
    return list(db.scalars(select(Event).where(Event.tenant == user.tenant, Event.account_id == account_id)
                           .order_by(Event.occurred.desc(), Event.id)))


def config_for(db, tenant):
    row = db.get(Setting, tenant)
    return row.config if row else DEFAULT_CONFIG


def detail(db, user, account, config, current=None):
    result = fields(account, "id name segment owner model acquired churn_probability features")
    if current is None:
        current = db.get(Snapshot, (account.id, MONTHS[-1]))
    result["mrr"] = current.mrr if current else 0
    result["active"] = bool(current and current.active)
    result["health"] = health(account.features, config, account.model, result["active"])
    return result


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Strict):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class Notes(Strict):
    text: str = Field(min_length=1, max_length=1000)


class Launch(Strict):
    playbook: str = Field(max_length=32)


class TaskUpdate(Strict):
    status: Literal["open", "in_progress", "completed"]
    outcome: str = Field(default="", max_length=1000)


class Settings(Strict):
    weights: dict[str, int]
    at_risk: int = Field(ge=1, le=98)
    healthy: int = Field(ge=2, le=99)
    milestones: list[Literal["registered", "configured", "activated", "repeat"]] = Field(min_length=2, max_length=4)
    playbooks: dict[str, bool] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_settings(self):
        if self.weights.keys() != WEIGHTS.keys() or any(not 1 <= n <= 100 for n in self.weights.values()):
            raise ValueError("Supply all scoring weights as numbers from 1 to 100.")
        if self.healthy <= self.at_risk:
            raise ValueError("Healthy threshold must exceed at-risk threshold.")
        if set(self.playbooks) - PLAYBOOKS.keys():
            raise ValueError("Unknown playbook.")
        stages = DEFAULT_CONFIG["milestones"]
        if not {"registered", "activated"}.issubset(self.milestones) or self.milestones != [
            stage for stage in stages if stage in self.milestones
        ]:
            raise ValueError("Include registered and activated once, in lifecycle order.")
        return self


class Webhook(Strict):
    provider: Literal["hubspot", "salesforce", "intercom", "stripe", "jira"]
    external_id: str = Field(min_length=1, max_length=100)
    account_id: str = Field(min_length=1, max_length=32)
    kind: Literal["ticket", "payment_failed", "cancellation", "refund", "milestone"]
    occurred: date
    message: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_kind(self):
        if self.occurred > AS_OF:
            raise ValueError("Event date exceeds the demo snapshot.")
        if self.kind == "milestone" and self.message not in DEFAULT_CONFIG["milestones"]:
            raise ValueError("Milestone requires a supported stage as the message.")
        return self


class Category(Strict):
    category: Literal["Access", "Billing", "Integration", "Onboarding", "Performance", "Other"]


class Import(Strict):
    csv: str = Field(min_length=1, max_length=100000)


@app.get("/healthz")
def ready(db: DB):
    db.execute(select(1))
    return {"status": "ok"}


@app.post("/auth/login")
def login(body: Login, request: Request, db: DB):
    gate(("login", request.client.host if request.client else "unknown"), 15)
    email = body.email.lower()
    user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password if user else dummy_hash, body.password)
    except VerificationError:
        raise HTTPException(401, "Invalid credentials") from None
    if user is None or (os.getenv("PUBLIC_DEMO") == "1" and user.email != "demo@retainiq.example"):
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    db.execute(delete(Session).where(Session.expires <= int(time.time())))
    db.add(Session(id=digest(token), user_id=user.id, expires=int(time.time()) + 8 * 3600))
    audit(db, user, "sign_in", user.id)
    db.commit()
    return {"token": token, "user": fields(user, "email role read_only")}


@app.post("/auth/logout")
def logout(user: Current, db: DB, credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]):
    db.execute(delete(Session).where(Session.id == digest(credentials.credentials)))
    db.commit()
    return {"signed_out": True}


@app.get("/overview")
def overview(user: Current, db: DB, month: str = MONTHS[-1], segment: str = "",
             model: Literal["", "subscription", "marketplace"] = ""):
    if month not in MONTHS:
        raise HTTPException(422, "Month outside the demo dataset")
    return dashboard(db, user.tenant, month, segment, config_for(db, user.tenant), model)


@app.get("/accounts")
def accounts(user: Current, db: DB, q: str = Query("", max_length=100), segment: str = "",
             band: str = "", min_mrr: float = Query(0, ge=0), min_risk: float = Query(0, ge=0, le=1),
             activation: Literal["", "complete", "incomplete"] = ""):
    config = config_for(db, user.tenant)
    query = select(Account, Snapshot).join(
        Snapshot, (Snapshot.account_id == Account.id) & (Snapshot.month == MONTHS[-1])
    ).where(Account.tenant == user.tenant, Snapshot.mrr >= min_mrr,
            Account.churn_probability >= min_risk)
    if q:
        query = query.where(Account.name.ilike(f"%{q}%") | Account.id.ilike(f"%{q}%"))
    if segment:
        query = query.where(Account.segment == segment)
    rows = []
    for account, snapshot in db.execute(query.order_by(Account.churn_probability.desc())):
        complete = account.features["onboarding"] >= .75
        if (activation == "complete" and not complete) or (activation == "incomplete" and complete):
            continue
        row = detail(db, user, account, config, snapshot)
        if not band or row["health"]["band"] == band:
            rows.append(row)
    return rows


@app.get("/accounts/{account_id}")
def customer(account_id: str, user: Current, db: DB):
    account = get_account(db, user, account_id)
    config = config_for(db, user.tenant)
    result = detail(db, user, account, config)
    events = account_events(db, user, account_id)
    snapshots = db.scalars(select(Snapshot).where(Snapshot.account_id == account_id).order_by(Snapshot.month))
    result["history"] = [fields(row, "month mrr purchases transaction_revenue active usage") for row in snapshots]
    result["events"] = [fields(event, "id kind occurred payload provider") for event in events]
    result["playbooks"] = playbook_matches(account, db.get(Snapshot, (account_id, MONTHS[-1])),
                                          events, config, result["health"])
    return result


@app.post("/accounts/{account_id}/notes", status_code=201)
def note(account_id: str, body: Notes, user: Writer, db: DB):
    get_account(db, user, account_id)
    row = Event(tenant=user.tenant, account_id=account_id, provider="internal",
                external_id=secrets.token_hex(16), kind="note", occurred=date.today().isoformat(),
                payload={"text": body.text, "author": user.email})
    db.add(row)
    audit(db, user, "note_created", account_id)
    db.commit()
    return {"id": row.id}


@lru_cache
def model_artifact():
    return joblib.load(MODEL)


@app.get("/accounts/{account_id}/prediction")
def prediction(account_id: str, user: Current, db: DB):
    account = get_account(db, user, account_id)
    artifact = model_artifact()
    base = {key: account.features[key] for key in FEATURES}
    scenarios = [base] + [{**base, key: artifact["reference"][key]} for key in FEATURES]
    estimates = artifact["model"].predict_proba(pd.DataFrame(scenarios, columns=FEATURES))[:, 1]
    drivers = sorted(({"factor": key, "delta": round(float(estimates[0] - alt), 4)}
                      for key, alt in zip(FEATURES, estimates[1:])), key=lambda row: abs(row["delta"]), reverse=True)
    return {"probability": float(estimates[0]), "window_days": 30, "as_of": AS_OF, "drivers": drivers[:5]}


@app.get("/playbooks")
def playbooks(user: Current, db: DB):
    config = config_for(db, user.tenant)
    tasks = db.scalars(select(Task).where(Task.tenant == user.tenant).order_by(Task.due, Task.id))
    return {"catalog": [
        {"key": key, "name": name, "action": action, "priority": priority,
         "enabled": config["playbooks"].get(key, True)}
        for key, (name, action, priority) in PLAYBOOKS.items()
    ], "tasks": [fields(task, "id account_id playbook owner due priority status outcome") for task in tasks]}


@app.post("/accounts/{account_id}/playbooks")
def launch(account_id: str, body: Launch, user: Writer, db: DB):
    account = get_account(db, user, account_id)
    if body.playbook not in customer(account_id, user, db)["playbooks"]:
        raise HTTPException(422, "Trigger does not match this account or is disabled")
    query = select(Task).where(Task.tenant == user.tenant, Task.account_id == account_id,
                               Task.playbook == body.playbook, Task.cycle == MONTHS[-1])
    existing = db.scalar(query)
    if existing:
        return {"id": existing.id, "duplicate": True}
    priority = PLAYBOOKS[body.playbook][2]
    row = Task(tenant=user.tenant, account_id=account.id, playbook=body.playbook, cycle=MONTHS[-1],
               owner=account.owner, priority=priority, status="open",
               due=(AS_OF + timedelta(days=2 if priority == "high" else 7)).isoformat())
    db.add(row)
    audit(db, user, "playbook_launched", account.id)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(query)
        if existing:
            return {"id": existing.id, "duplicate": True}
        raise
    return {"id": row.id, "duplicate": False}


@app.patch("/tasks/{task_id}")
def update_task(task_id: str, body: TaskUpdate, user: Writer, db: DB):
    task = db.scalar(select(Task).where(Task.id == task_id, Task.tenant == user.tenant))
    if not task:
        raise HTTPException(404, "Task not found")
    if body.status == "completed" and not body.outcome:
        raise HTTPException(422, "Record an outcome before completing a task")
    task.status, task.outcome = body.status, body.outcome
    audit(db, user, "task_updated", task.id)
    db.commit()
    return fields(task, "id status outcome")


@app.get("/feedback")
def feedback(user: Current, db: DB):
    query = select(Event, Account, Snapshot).join(Account, Account.id == Event.account_id).outerjoin(
        Snapshot, (Snapshot.account_id == Account.id) & (Snapshot.month == MONTHS[-1])
    ).where(Event.tenant == user.tenant, Account.tenant == user.tenant,
            Event.kind.in_(["ticket", "refund", "cancellation"])).order_by(Event.occurred.desc(), Event.id)
    categories = Counter()
    mrr_by_category = defaultdict(dict)
    sentiment = defaultdict(Counter)
    reasons = Counter()
    tickets = []
    for event, account, snapshot in db.execute(query):
        if event.kind != "ticket":
            reasons[event.payload["reason"]] += 1
            continue
        category = event.payload["category"]
        categories[category] += 1
        mrr_by_category[category][account.id] = snapshot.mrr if snapshot else 0
        sentiment[event.occurred[:7]][event.payload.get("sentiment", "unclassified")] += 1
        tickets.append({**fields(event, "id occurred payload"), "account": account.name})
    return {
        "issues": [{"category": category, "count": count, "associated_mrr": round(sum(mrr_by_category[category].values()), 2)}
                   for category, count in categories.most_common()],
        "reasons": dict(reasons), "sentiment": dict(sentiment), "tickets": tickets[:100],
        "recommendation": f"Review the top {categories.most_common(1)[0][0].lower()} issue patterns with Product."
                          if categories else "Collect additional customer feedback.",
    }


@app.patch("/feedback/{event_id}")
def edit_feedback(event_id: str, body: Category, user: Writer, db: DB):
    event = db.scalar(select(Event).where(Event.id == event_id, Event.tenant == user.tenant, Event.kind == "ticket"))
    if not event:
        raise HTTPException(404, "Ticket not found")
    event.payload = {**event.payload, "category": body.category, "classification": "staff-reviewed"}
    audit(db, user, "ticket_categorized", event.id)
    db.commit()
    return {"category": body.category}


@app.get("/settings")
def settings(user: Current, db: DB):
    return config_for(db, user.tenant)


@app.put("/settings")
def save_settings(body: Settings, user: Admin, db: DB):
    row = db.get(Setting, user.tenant)
    config = body.model_dump()
    if row:
        row.config = config
    else:
        db.add(Setting(tenant=user.tenant, config=config))
    audit(db, user, "settings_changed", user.tenant)
    db.commit()
    return config


@app.get("/audit")
def audit_log(user: Admin, db: DB):
    rows = db.scalars(select(Audit).where(Audit.tenant == user.tenant).order_by(Audit.occurred.desc()).limit(100))
    return [fields(row, "actor action target occurred") for row in rows]


def insert_event(db, user, body):
    account = get_account(db, user, body.account_id)
    if body.occurred.isoformat() < account.acquired:
        raise HTTPException(422, "Event date predates the account")
    duplicate = select(Event).where(Event.tenant == user.tenant, Event.provider == body.provider,
                                    Event.external_id == body.external_id)
    if db.scalar(duplicate):
        return False
    payload = {"text": body.message}
    if body.kind == "ticket":
        payload.update(category=classify(body.message), status="open", sentiment="unclassified",
                       classification="keyword rules")
    if body.kind in {"refund", "cancellation"}:
        payload["reason"] = body.message
    if body.kind == "milestone":
        payload["stage"] = body.message
    try:
        with db.begin_nested():
            db.add(Event(tenant=user.tenant, account_id=body.account_id, provider=body.provider,
                         external_id=body.external_id, kind=body.kind, occurred=body.occurred.isoformat(),
                         payload=payload))
            db.flush()
    except IntegrityError:
        if db.scalar(duplicate):
            return False
        raise
    audit(db, user, "mock_event_ingested", body.account_id)
    return True


@app.post("/integrations/events")
def webhook(body: Webhook, user: Writer, db: DB):
    created = insert_event(db, user, body)
    db.commit()
    return {"created": created, "duplicate": not created}


@app.post("/integrations/csv")
def import_csv(body: Import, user: Writer, db: DB):
    try:
        reader = csv.DictReader(io.StringIO(body.csv), strict=True)
        if sorted(reader.fieldnames or []) != sorted(Webhook.model_fields):
            raise ValueError("CSV headers must match the event fields")
        rows = [Webhook.model_validate(row) for row in reader]
        if not 1 <= len(rows) <= 100:
            raise ValueError("Import 1 to 100 events per file")
    except (ValueError, csv.Error):
        raise HTTPException(422, "Invalid CSV headers, event values or row count") from None
    created = sum(insert_event(db, user, row) for row in rows)
    db.commit()
    return {"created": created, "duplicates": len(rows) - created}


@app.post("/copilot/{account_id}")
def copilot(account_id: str, user: Current, db: DB):
    gate(("copilot", user.id), 15)
    account = customer(account_id, user, db)
    topics = Counter(event["payload"]["category"] for event in account["events"] if event["kind"] == "ticket")
    context = {
        "name": account["name"], "band": account["health"]["band"], "score": account["health"]["score"],
        "mrr": account["mrr"], "topics": [name for name, _ in topics.most_common()],
        "trend": account["features"]["trend"], "actions": [PLAYBOOKS[key][1] for key in account["playbooks"]],
    }
    selected = provider()
    if user.read_only and os.getenv("AI_PROVIDER") == "openai":
        from backend.copilot import DemoProvider
        selected = DemoProvider()
    try:
        return {"verified": context, "generated": selected.recommend(context),
                "provider": type(selected).__name__, "approval_required": True}
    except (httpx.HTTPError, ValueError, KeyError, IndexError):
        raise HTTPException(502, "The AI provider did not produce a valid draft") from None


@app.get("/reports/weekly")
def weekly_report(user: Current, db: DB):
    start = (AS_OF - timedelta(days=6)).isoformat()
    end = AS_OF.isoformat()
    events = list(db.scalars(select(Event).where(
        Event.tenant == user.tenant, Event.occurred.between(start, end),
        Event.kind.in_(["ticket", "cancellation", "milestone"])
    )))
    figures = Counter(event.kind for event in events)
    team_tasks = db.scalar(select(func.count(Task.id)).where(
        Task.tenant == user.tenant, Task.status.in_(["open", "in_progress"])
    ))
    category = Counter(event.payload["category"] for event in events if event.kind == "ticket")
    top = category.most_common(1)
    return {"from": start, "to": end, "tickets": figures["ticket"],
            "cancellations": figures["cancellation"], "milestones": figures["milestone"],
            "open_tasks": team_tasks, "top_theme": top[0][0] if top else None,
            "recommendation": f"Review the {top[0][0].lower()} theme with Support."
                              if top else "Review open retention tasks with their owners."}
