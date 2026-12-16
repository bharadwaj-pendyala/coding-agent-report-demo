import json
import os
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from db import connect
from worker import process_next_report

BASE_URL = os.environ.get("REPORT_API_URL", "http://127.0.0.1:8000")


def request(method, path, tenant="acme", month="2026-11", key=None):
    headers = {"Content-Type": "application/json", "X-Demo-Tenant": tenant}
    if key is not None:
        headers["Idempotency-Key"] = key
    data = json.dumps({"month": month}).encode() if method == "POST" else None
    req = Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        response = urlopen(req, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        return response.status, json.load(response)


def create(**kwargs):
    status, body = request("POST", "/reports", **kwargs)
    assert status == 201, (status, body)
    return body["job_id"]


def main():
    key = uuid4().hex
    with ThreadPoolExecutor(max_workers=12) as pool:
        jobs = list(pool.map(lambda _: create(key=key), range(24)))
    job_id = jobs[0]
    assert set(jobs) == {job_id}, jobs
    assert create(key=key) == job_id
    assert request("POST", "/reports", key=key, month="2026-12")[0] == 409
    assert request("GET", f"/reports/{job_id}", tenant="other")[0] == 404

    other_job = create(key=key, tenant="other")
    separate_jobs = [job_id, other_job, create(key=uuid4().hex), create(), create()]
    assert len(set(separate_jobs)) == len(separate_jobs)
    assert create(key="x" * 80) > 0
    for invalid_key in ("", "x" * 81):
        assert request("POST", "/reports", key=invalid_key)[0] == 422
    for invalid_month in ("2025-11", "2026-00", "2026-13", "2026-1"):
        assert request("POST", "/reports", key=key, month=invalid_month)[0] == 422

    race_key = uuid4().hex
    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(
            pool.map(
                lambda month: request("POST", "/reports", key=race_key, month=month),
                ["2026-11", "2026-12"] * 12,
            )
        )
    assert {status for status, _ in outcomes} == {201, 409}, outcomes
    assert len({body["job_id"] for status, body in outcomes if status == 201}) == 1
    with connect() as db:
        rows = db.execute(
            "SELECT id, status FROM reports WHERE tenant = %s AND idempotency_key = %s",
            ("acme", key),
        ).fetchall()
        assert rows == [{"id": job_id, "status": "pending"}], rows
        count = db.execute(
            "SELECT COUNT(*) AS count FROM reports WHERE idempotency_key = %s",
            (race_key,),
        ).fetchone()
        assert count["count"] == 1, count

    while process_next_report():
        pass
    status, completed = request("GET", f"/reports/{job_id}")
    assert status == 200 and completed["status"] == "complete", completed
    assert completed["result"] == {"total_cents": 4200}, completed
    status, other = request("GET", f"/reports/{other_job}", tenant="other")
    assert status == 200 and other["result"] == {"total_cents": 900}, other
    assert process_next_report() is False
    assert request("GET", f"/reports/{job_id}") == (200, completed)
    assert create(key=key) == job_id
    print(
        "PASS: concurrent retries, month conflicts, validation, tenant isolation, "
        "independent jobs, durable pending work, scoped totals and repeat draining"
    )


if __name__ == "__main__":
    main()
