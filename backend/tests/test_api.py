import os
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import services
from app.config import Settings
from app.db import Base, make_engine, make_sessionmaker
from app.main import create_app
from app.models import StablecoinSnapshot
from app.seed import seed


@pytest.fixture
def client(tmp_path):
    s = Settings(database_url=f"sqlite:///{tmp_path}/t.db", app_env="test")
    with TestClient(create_app(s)) as c:
        yield c


@pytest.fixture
def session(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path}/s.db")
    Base.metadata.create_all(engine)
    S = make_sessionmaker(engine)
    with S() as s:
        seed(s, today=date(2026, 6, 1))
        yield s


def test_health(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    r = client.get("/health/ready")
    assert r.status_code == 200 and r.json()["database"] is True
    assert "x-request-id" in r.headers


def test_positions_and_summary(client):
    pos = client.get("/api/positions").json()
    assert len(pos["accounts"]) == 8
    assert pos["total_usd"] == pytest.approx(sum(a["balance_usd"] for a in pos["accounts"]), rel=1e-9)
    summ = client.get("/api/summary").json()
    assert summ["currencies"] == 6 and summ["usdl_reserve_ratio"] > 1


def test_liquidity_has_every_currency(client):
    rows = client.get("/api/liquidity").json()
    assert {r["currency"] for r in rows} == {"USD", "EUR", "GBP", "INR", "SGD", "MXN"}
    assert all(r["status"] in {"ok", "watch", "breach"} for r in rows)


def test_metrics_endpoint(client):
    client.get("/health/live")
    assert "treasury_requests_total" in client.get("/metrics").text


def test_reserve_shortfall_raises_alert(session):
    snap = session.query(StablecoinSnapshot).order_by(StablecoinSnapshot.day.desc()).first()
    snap.reserves_tbills = snap.supply * 0.30  # 62% cash + 30% bills = 92% backing
    session.commit()
    al = services.alerts(session, Settings(), today=date(2026, 6, 1))
    assert any(a["area"] == "stablecoin" and a["severity"] == "high" for a in al)


def test_stale_attestation_alert(session):
    al = services.alerts(session, Settings(max_attestation_age_days=10), today=date(2026, 6, 1))
    assert any("attestation" in a["message"] for a in al)


def test_tight_policy_flags_liquidity(session):
    al = services.alerts(session, Settings(min_liquidity_days=30), today=date(2026, 6, 1))
    assert any(a["area"] == "liquidity" for a in al)


def test_database_url_from_parts(monkeypatch):
    from app.config import database_url_from_env

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_HOST", "db.internal")
    monkeypatch.setenv("DB_PASSWORD", "p@ss/word")
    assert database_url_from_env() == "postgresql+psycopg://treasury:p%40ss%2Fword@db.internal:5432/treasury"


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="set TEST_DATABASE_URL to run against Postgres")
def test_full_api_on_postgres():
    s = Settings(database_url=os.environ["TEST_DATABASE_URL"], app_env="ci")
    with TestClient(create_app(s)) as c:
        assert c.get("/health/ready").status_code == 200
        assert c.get("/api/summary").json()["currencies"] == 6
