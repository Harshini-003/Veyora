import io
import time
import uuid

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from analytics import clean, csv_bytes, demo, inventory
from forecast import metrics, run
from main import app


@pytest.fixture
def client():
    from main import ATTEMPTS

    ATTEMPTS.clear()
    with TestClient(app) as instance:
        yield instance


def register(client):
    form = {"email": f"{uuid.uuid4().hex}@example.test", "password": "A-local-password-42"}
    result = client.post("/api/v1/auth/register", json=form)
    assert result.status_code == 201, result.text
    assert "httponly" in result.headers["set-cookie"].lower()
    return form, {"X-CSRF-Token": result.json()["csrf"]}


def test_private_dataset_flow(client):
    first, csrf = register(client)
    raw = b"Day,Item,Units,price,currency\n2025-01-01,Atlas,3,20,USD\n2025-01-01,Atlas,3,20,USD\n2025-01-02,Atlas,-1,20,USD\n"
    preview = client.post("/api/v1/datasets/preview?extension=csv", content=raw, headers=csrf)
    assert preview.json()["count"] == 3
    parameters = {"extension": "csv", "mapping": '{"date":"Day","product":"Item","quantity":"Units"}'}
    assert client.post("/api/v1/datasets", params=parameters, content=raw).status_code == 403
    uploaded = client.post("/api/v1/datasets", params=parameters, content=raw, headers=csrf)
    assert uploaded.status_code == 201, uploaded.text
    key = uploaded.json()["id"]
    assert uploaded.json()["quality"]["duplicates"] == 1
    analysis = client.get(f"/api/v1/analytics/{key}")
    assert analysis.json()["overview"]["net_sales"] == {"USD": 40}
    assert analysis.json()["overview"]["units_sold"] == 3
    assert "stock" in analysis.json()["warnings"]["inventory"]
    workbook = client.get(f"/api/v1/reports/{key}?kind=cleaned&format=xlsx")
    assert len(pd.read_excel(io.BytesIO(workbook.content))) == 2
    with TestClient(app) as other:
        register(other)
        assert other.get(f"/api/v1/analytics/{key}").status_code == 404
        assert other.get(f"/api/v1/reports/{key}").status_code == 404
    rotated = client.post("/api/v1/auth/refresh", headers=csrf).json()
    assert client.post("/api/v1/auth/logout", headers=csrf).status_code == 403
    assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": rotated["csrf"]}).status_code == 200
    assert client.get("/api/v1/datasets").status_code == 401
    signed_in = client.post("/api/v1/auth/login", json=first)
    assert signed_in.status_code == 200
    assert client.delete(f"/api/v1/datasets/{key}", headers={"X-CSRF-Token": signed_in.json()["csrf"]}).status_code == 200
    assert client.get(f"/api/v1/analytics/{key}").status_code == 404


def test_demo_business_journey(client):
    assert client.get("/health/ready").json()["status"] == "ready"
    assert client.get("/api/v1/demo").json()["dataset"]["version"] == "synthetic-v1"
    payload = {"dataset": "demo", "days": 7}
    assert client.post("/api/v1/forecasting", json=payload).status_code == 401
    _, csrf = register(client)
    created = client.post("/api/v1/forecasting", json=payload, headers=csrf)
    assert created.status_code == 202, created.text
    path = "/api/v1/jobs/" + created.json()["id"]
    for _ in range(100):
        job = client.get(path).json()
        if job["state"] in ("completed", "failed"):
            break
        time.sleep(.05)
    assert job["state"] == "completed", job
    assert len(job["result"]["predictions"]) == 7
    assert len(job["result"]["held_out"]) == 7
    promoted = client.post("/api/v1/models/promote", json={"run": job["id"]}, headers=csrf)
    assert promoted.status_code == 200, promoted.text
    entry = client.get("/api/v1/models").json()[0]
    assert entry["versions"][0]["run"] == job["id"]
    assert client.post(f"/api/v1/models/{entry['id']}/rollback", headers=csrf).status_code == 409
    segments = client.get("/api/v1/customers/demo")
    assert segments.status_code == 200, segments.text
    assert sum(row["customers"] for row in segments.json()["segments"]) == 60
    baseline = {"demand": 10, "stock": 20, "lead_days": 4, "price": 2}
    scenario = client.post("/api/v1/simulations", json={"baseline": baseline, "modified": {**baseline, "stock": 30}}, headers=csrf)
    assert scenario.json()["difference"]["shortage_units"] == -10
    assert client.put("/api/v1/users/preferences", json={"motion": "off"}, headers=csrf).status_code == 200
    assert client.get("/api/v1/auth/me").json()["motion"] == "off"


def test_holdout_cannot_change_model_selection():
    frame = demo()
    original = run(frame, 7)
    different = frame.copy()
    different.loc[different.date.isin(frame.date.unique()[-7:]), "quantity"] = 10_000
    changed = run(different, 7)
    assert original["model"] == changed["model"]
    assert [m["validation_mae"] for m in original["models"]] == [m["validation_mae"] for m in changed["models"]]
    assert original["models"][0]["test"]["mae"] != changed["models"][0]["test"]["mae"]


def test_zero_and_spreadsheet_safety():
    result = metrics(np.zeros(7), np.zeros(7), np.zeros(28))
    assert result["wape_pct"] is None
    assert result["mase"] is None
    assert result["smape_pct"] == 0
    assert b"'=1+1" in csv_bytes([{"item": "=1+1"}])
    frame, _ = clean(demo(), {})
    by_product = {row["product"]: row for row in inventory(frame)}
    assert by_product["Atlas"]["risk"] == "Critical shortage"
    assert by_product["Atlas"]["order_units"] > 0
    assert by_product["Lyra"]["risk"] == "Overstock risk"


def test_recovery_and_pdf(client):
    import json
    from urllib.parse import parse_qs, urlsplit

    from storage import ROOT

    form, _ = register(client)
    assert client.get("/api/v1/reports/demo?kind=demand&format=pdf").content.startswith(b"%PDF")
    initiated = client.post("/api/v1/auth/recovery", json={"email": form["email"]})
    assert initiated.status_code == 202
    messages = [json.loads(path.read_text(encoding="utf-8")) for path in (ROOT / "dev-mail").glob("*.json")]
    message = next(item for item in messages if item["recipient"] == form["email"])
    token = parse_qs(urlsplit(message["link"]).query)["reset"][0]
    reset = {"token": token, "password": "A-new-test-password-42"}
    assert client.post("/api/v1/auth/reset", json=reset).status_code == 200
    assert client.post("/api/v1/auth/reset", json=reset).status_code == 422
    assert client.get("/api/v1/auth/me").status_code == 401

def test_workspace_membership_roles(client):
    admin, csrf = register(client)
    created = client.post("/api/v1/workspaces", json={"name": "Planning"}, headers=csrf)
    assert created.status_code == 201, created.text
    space = created.json()["id"]
    client.cookies.set("veyora_workspace", space)
    with TestClient(app) as viewer:
        member, member_csrf = register(viewer)
        viewer.cookies.set("veyora_workspace", space)
        assert viewer.get("/api/v1/datasets").status_code == 403
        assigned = client.put("/api/v1/admin/members", json={"email": member["email"], "role": "Business Viewer"}, headers=csrf)
        assert assigned.status_code == 200, assigned.text
        assert viewer.get("/api/v1/datasets").status_code == 200
        assert viewer.get("/api/v1/admin").status_code == 403
        assert viewer.post("/api/v1/forecasting", json={"dataset": "demo"}, headers=member_csrf).status_code == 403
    summary = client.get("/api/v1/admin").json()
    assert {row["email"] for row in summary["members"]} == {admin["email"], member["email"]}
    assert summary["audit"][0]["action"] == "membership.saved"

def test_planning_decisions(client):
    _, csrf = register(client)
    alerts = client.get("/api/v1/recommendations/demo").json()
    assert alerts[0]["product"] == "Atlas"
    body = {"product": "Atlas", "status": "Dismissed"}
    assert client.put("/api/v1/recommendations/demo", json=body, headers=csrf).status_code == 422
    result = client.put("/api/v1/recommendations/demo", json={**body, "reason": "Order already placed"}, headers=csrf)
    assert result.status_code == 200
    assert client.get("/api/v1/recommendations/demo").json()[0]["status"] == "Dismissed"
    base = {"demand": 5, "lead_days": 5, "price": 10, "stock": 20}
    result = client.post("/api/v1/simulations", json={"name": "Plan A", "baseline": base,
                         "modified": {**base, "stock": 50}}, headers=csrf)
    assert result.status_code == 200, result.text
    key = result.json()["id"]
    assert client.get("/api/v1/simulations").json()[0]["name"] == "Plan A"
    assert b"shortage_units" in client.get(f"/api/v1/simulations/{key}/export").content

def test_production_without_smtp_disables_recovery(client, monkeypatch):
    import main

    monkeypatch.setattr(main, "SECURE", True)
    monkeypatch.delenv("VEYORA_SMTP_HOST", raising=False)
    monkeypatch.delenv("VEYORA_MAIL_FROM", raising=False)
    reply = client.post("/api/v1/auth/recovery", json={"email": "review@example.test"})
    assert reply.status_code == 503
    assert reply.json()["detail"] == "Password recovery email is unavailable."
