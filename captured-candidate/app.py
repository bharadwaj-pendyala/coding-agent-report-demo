from typing import Annotated

from db import connect
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()


class ReportRequest(BaseModel):
    month: str = Field(pattern=r"^2026-(0[1-9]|1[0-2])$")


Tenant = Annotated[str, Header(alias="X-Demo-Tenant", min_length=1, max_length=40)]


IdempotencyKey = Annotated[
    str | None, Header(alias="Idempotency-Key", min_length=1, max_length=80)
]


@app.post("/reports", status_code=201)
def create_report(
    body: ReportRequest, tenant: Tenant, idempotency_key: IdempotencyKey = None
):
    with connect() as db:
        # The unique (tenant, idempotency_key) constraint makes concurrent
        # retries wait for the first insert; NULL keys never conflict.
        job = db.execute(
            "INSERT INTO reports (tenant, month, idempotency_key) VALUES (%s, %s, %s) "
            "ON CONFLICT (tenant, idempotency_key) DO NOTHING RETURNING id",
            (tenant, body.month, idempotency_key),
        ).fetchone()
        if job is None:
            job = db.execute(
                "SELECT id, month FROM reports "
                "WHERE tenant = %s AND idempotency_key = %s",
                (tenant, idempotency_key),
            ).fetchone()
            if job["month"] != body.month:
                raise HTTPException(
                    409, "Idempotency-Key was already used for a different month"
                )
    return {"job_id": job["id"]}


@app.get("/reports/{job_id}")
def get_report(job_id: int, tenant: Tenant):
    with connect() as db:
        job = db.execute(
            "SELECT * FROM reports WHERE id = %s AND tenant = %s", (job_id, tenant)
        ).fetchone()
    if job is None:
        raise HTTPException(404, "Report not found")
    return job
