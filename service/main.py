"""The production-style service: the same decision engine behind FastAPI, with an audit log in SQLite.

Every decision is stored with the inputs, the score and the reasons, so a customer query or an audit
can be answered later. Run:  uvicorn service.main:app --reload
"""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from decisioning.engine import decide_application

DB_PATH = os.environ.get("DECISIONS_DB", "decisions.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    currency TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('approve','refer','decline')),
    score INTEGER NOT NULL,
    pd REAL NOT NULL,
    model_version TEXT NOT NULL,
    request_json TEXT NOT NULL,
    response_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_decisions_created ON decisions(created_at);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    with connect() as conn:
        conn.executescript(SCHEMA)
    yield


app = FastAPI(title="Credit Decisioning Service", version="1.0", lifespan=lifespan)


class Application(BaseModel):
    currency: str = "GBP"
    annual_income: float = Field(gt=0)
    loan_amount: float = Field(gt=0)
    term_months: int = Field(ge=6, le=84)
    credit_score: int = Field(ge=300, le=850)
    credit_utilisation: float | None = Field(default=None, ge=0, le=1.5)
    missed_payments_12m: int = Field(ge=0, le=24)
    employment_years: float | None = Field(default=None, ge=0, le=60)
    home_ownership: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/decisions", status_code=201)
def create_decision(app_in: Application):
    request = app_in.model_dump()
    result = decide_application(request)
    if not result["ok"]:
        raise HTTPException(status_code=422, detail=result["errors"])
    decision_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute(
            "INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?)",
            (decision_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), result["currency"],
             result["decision"], result["score"], result["probability_of_default"], result["model_version"],
             json.dumps(request), json.dumps(result)))
    return {"id": decision_id, **result}


@app.get("/decisions/{decision_id}")
def get_decision(decision_id: str):
    with connect() as conn:
        row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="decision not found")
    return {"id": row["id"], "created_at": row["created_at"], **json.loads(row["response_json"])}


@app.get("/reports/summary")
def summary():
    """Portfolio view straight from SQL: outcome mix and average score by currency."""
    with connect() as conn:
        mix = conn.execute(
            "SELECT decision, COUNT(*) AS n, ROUND(AVG(score),1) AS avg_score, ROUND(AVG(pd),4) AS avg_pd "
            "FROM decisions GROUP BY decision ORDER BY n DESC").fetchall()
        by_ccy = conn.execute(
            "SELECT currency, COUNT(*) AS n, "
            "ROUND(100.0 * SUM(decision = 'approve') / COUNT(*), 1) AS approval_pct "
            "FROM decisions GROUP BY currency ORDER BY n DESC").fetchall()
    return {"by_decision": [dict(r) for r in mix], "by_currency": [dict(r) for r in by_ccy]}
