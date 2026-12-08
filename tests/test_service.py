import pytest
from fastapi.testclient import TestClient

GOOD = dict(currency="GBP", annual_income=42000, loan_amount=9000, term_months=36, credit_score=720,
            credit_utilisation=0.2, missed_payments_12m=0, employment_years=6, home_ownership="mortgage")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DECISIONS_DB", str(tmp_path / "test.db"))
    import importlib

    import service.main as main
    importlib.reload(main)
    with TestClient(main.app) as c:
        yield c


def test_decision_is_stored_and_can_be_fetched(client):
    r = client.post("/decisions", json=GOOD)
    assert r.status_code == 201
    got = client.get(f"/decisions/{r.json()['id']}")
    assert got.status_code == 200 and got.json()["score"] == r.json()["score"]


def test_unknown_decision_is_404(client):
    assert client.get("/decisions/nope").status_code == 404


def test_validation_error_is_422(client):
    assert client.post("/decisions", json=dict(GOOD, credit_score=1000)).status_code == 422
    assert client.post("/decisions", json=dict(GOOD, home_ownership="castle")).status_code == 422


def test_summary_groups_by_decision_and_currency(client):
    client.post("/decisions", json=GOOD)
    client.post("/decisions", json=dict(GOOD, credit_score=540, credit_utilisation=0.9, missed_payments_12m=4))
    s = client.get("/reports/summary").json()
    assert sum(r["n"] for r in s["by_decision"]) == 2
    assert s["by_currency"][0]["currency"] == "GBP"
