from typing import Annotated

from db import connect
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()


class ReportRequest(BaseModel):
    month: str = Field(pattern=r"^2026-(0[1-9]|1[0-2])$")


Tenant = Annotated[str, Header(alias="X-Demo-Tenant", min_length=1, max_length=40)]


@app.post("/reports", status_code=201)
def create_report(body: ReportRequest, tenant: Tenant):
    with connect() as db:
        job = db.execute(
            "INSERT INTO reports (tenant, month) VALUES (%s, %s) RETURNING id",
            (tenant, body.month),
        ).fetchone()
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
