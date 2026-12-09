import os
from pathlib import Path

import numpy as np
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import sessionmaker

from backend import api, db
from backend.logic import DEFAULT_CONFIG, health
from backend.seed import DEMO_PASSWORD, seed
from ml.pipeline import FEATURES, generate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def test_engine(tmp_path_factory):
    url = os.environ.get("TEST_DATABASE_URL", "sqlite:///" + str(tmp_path_factory.mktemp("db") / "test.db"))
    engine = db.new_engine(url)
    original = db.engine
    db.engine = engine
    try:
        config = Config(str(ROOT / "alembic.ini"))
        command.upgrade(config, "head")
        assert "snapshots" in inspect(engine).get_table_names()
        command.downgrade(config, "base")
        assert "snapshots" not in inspect(engine).get_table_names()
        command.upgrade(config, "head")
        yield engine
    finally:
        db.engine = original
        engine.dispose()


@pytest.fixture(scope="module")
def client(test_engine):
    factory = sessionmaker(test_engine, expire_on_commit=False)
    seed(factory, size=36)

    def sessions():
        with factory() as session:
            yield session

    api.app.dependency_overrides[api.db_session] = sessions
    with TestClient(api.app) as test_client:
        yield test_client
    api.app.dependency_overrides.clear()


def login(client, prefix, domain="retainiq.example"):
    answer = client.post("/auth/login", json={"email": f"{prefix}@{domain}", "password": DEMO_PASSWORD})
    assert answer.status_code == 200, answer.text
    return {"Authorization": "Bearer " + answer.json()["token"]}


def test_login_logout_and_role_isolation(client):
    assert client.get("/accounts").status_code == 401
    assert client.post("/auth/login", json={"email": "nobody@example.test", "password": "wrong"}).status_code == 401
    analyst = login(client, "analyst")
    staff = login(client, "csm")
    other = login(client, "analyst", "other.example")
    a = client.get("/accounts", headers=staff).json()[0]
    assert client.get(f"/accounts/{a['id']}", headers=other).status_code == 404
    assert client.get(f"/accounts/{a['id']}/prediction", headers=other).status_code == 404
    assert client.post(f"/accounts/{a['id']}/notes", headers=analyst, json={"text": "Blocked"}).status_code == 403
    assert client.put("/settings", headers=staff, json=DEFAULT_CONFIG).status_code == 403
    assert client.get("/audit", headers=analyst).status_code == 403
    assert client.post("/auth/logout", headers=analyst).status_code == 200
    assert client.get("/accounts", headers=analyst).status_code == 401


def test_dashboard_and_prediction(client):
    headers = login(client, "demo")
    result = client.get("/overview", headers=headers).json()
    assert result["metrics"]["mrr"] == result["trend"][-1]["mrr"]
    assert result["metrics"]["arr"] == round(12 * result["metrics"]["mrr"], 2)
    assert result["metrics"]["customers"] == sum(result["health"].values())
    assert "nrr" in result["definitions"] and len(result["cohorts"]) > 10
    assert client.get("/overview?month=bad", headers=headers).status_code == 422
    assert client.get("/overview?month=2026-01", headers=headers).json()["metrics"]["grr"] is None
    assert client.get("/overview?model=marketplace", headers=headers).json()["metrics"]["mrr"] == 0
    account = client.get("/accounts", headers=headers).json()[0]
    profile = client.get(f"/accounts/{account['id']}", headers=headers).json()
    prediction = client.get(f"/accounts/{account['id']}/prediction", headers=headers).json()
    assert profile["history"] and profile["events"]
    assert prediction["probability"] == pytest.approx(account["churn_probability"])
    assert len(prediction["drivers"]) == 5
    assert len(client.get("/reports/weekly", headers=headers).json()["from"]) == 10


def test_health_has_model_specific_factors():
    row = generate(size=1).replace({np.nan: None}).iloc[0].to_dict()
    result = health(row, DEFAULT_CONFIG, "subscription")
    assert "purchases" not in result["contributions"]
    assert 0 <= result["score"] <= 100
    assert result["score"] == pytest.approx(sum(result["contributions"].values()), abs=.55)
    assert "subscription" not in health(row, DEFAULT_CONFIG, "marketplace")["contributions"]


def test_workflow_and_audit(client):
    staff = login(client, "csm")
    admin = login(client, "admin")
    result = client.get("/accounts?activation=incomplete", headers=staff).json()
    account = result[0]["id"]
    route = f"/accounts/{account}"
    assert client.post(route + "/notes", headers=staff, json={"text": "Discussed setup."}).status_code == 201
    assert client.post(route + "/notes", headers=staff, json={"text": " "}).status_code == 422
    payload = {"playbook": "activation"}
    task = client.post(route + "/playbooks", headers=staff, json=payload).json()
    duplicate = client.post(route + "/playbooks", headers=staff, json=payload).json()
    assert duplicate == {"id": task["id"], "duplicate": True}
    assert client.patch(f"/tasks/{task['id']}", headers=staff, json={"status": "completed"}).status_code == 422
    complete = client.patch(f"/tasks/{task['id']}", headers=staff,
                            json={"status": "completed", "outcome": "Booked walkthrough"})
    assert complete.json()["outcome"] == "Booked walkthrough"
    assert client.get("/playbooks", headers=staff).json()["tasks"][0]["status"] == "completed"
    logs = client.get("/audit", headers=admin).json()
    assert {"playbook_launched", "task_updated", "note_created"} <= {row["action"] for row in logs}
    assert client.put("/settings", headers=admin, json={**DEFAULT_CONFIG, "healthy": 25}).status_code == 422
    assert client.put("/settings", headers=admin, json=DEFAULT_CONFIG).status_code == 200


def test_integrations_voice_and_copilot(client):
    staff = login(client, "csm")
    account = client.get("/accounts", headers=staff).json()[0]["id"]
    payload = {"provider": "intercom", "external_id": "mock-id", "account_id": account,
               "kind": "ticket", "occurred": "2026-10-31", "message": "Failed login access"}
    assert client.post("/integrations/events", headers=staff, json=payload).json()["created"]
    assert client.post("/integrations/events", headers=staff, json=payload).json()["duplicate"]
    assert client.post("/integrations/events", headers=staff, json={**payload, "provider": "random"}).status_code == 422
    csv = "provider,external_id,account_id,kind,occurred,message\n"
    csv += f"stripe,new-id,{account},refund,2026-10-31,Test refund reason\n"
    csv += "jira,bad-account,missing,ticket,2026-10-31,Missing account\n"
    failure = client.post("/integrations/csv", headers=staff, json={"csv": csv})
    assert failure.status_code == 404
    success = client.post("/integrations/csv", headers=staff, json={"csv": "\n".join(csv.splitlines()[:2])})
    assert success.json() == {"created": 1, "duplicates": 0}
    data = client.get("/feedback", headers=staff).json()
    ticket = next(ticket for ticket in data["tickets"] if ticket["payload"]["text"] == "Failed login access")
    assert ticket["payload"]["category"] == "Access"
    assert client.patch(f"/feedback/{ticket['id']}", headers=staff, json={"category": "Other"}).status_code == 200
    advice = client.post(f"/copilot/{account}", headers=staff).json()
    assert advice["approval_required"] and advice["provider"] == "DemoProvider"
    assert advice["generated"]["email_draft"]


def test_public_demo_disables_privileged_existing_sessions(client, monkeypatch):
    staff = login(client, "csm")
    demo = login(client, "demo")
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    assert client.get("/accounts", headers=staff).status_code == 401
    assert client.post("/auth/login", json={"email": "csm@retainiq.example", "password": DEMO_PASSWORD}).status_code == 401
    assert client.get("/accounts", headers=demo).status_code == 200


def test_sql_matches_dashboard(client, test_engine):
    if test_engine.dialect.name != "postgresql":
        pytest.skip("PostgreSQL SQL dialect")
    headers = login(client, "demo")
    dashboard = client.get("/overview", headers=headers).json()["metrics"]
    queries = (ROOT / "analytics/metrics.sql").read_text().split(";")
    with test_engine.connect() as connection:
        rows = [connection.execute(text(query), {"tenant": "demo", "risk_threshold": .3,
                "snapshot_month": "2026-10"}).mappings().all() for query in queries if query.strip()]
    retention = rows[0][-1]
    for key in ("grr", "nrr"):
        assert dashboard[key] == pytest.approx(float(retention[key]), abs=.0001)
    assert len(rows) == 8 and rows[2] and rows[4]


def test_model_dataset_and_artifact():
    data = generate()
    assert len(data) == data.account.nunique() == 12000
    assert "churn" not in FEATURES and "month" not in FEATURES
    assert data.csat.isna().any()
    assert generate().equals(data)
    probabilities = api.model_artifact()["model"].predict_proba(data.tail(20)[FEATURES])[:, 1]
    assert np.all((probabilities >= 0) & (probabilities <= 1))
