"""Retry checks for REPORT-101. Run against a freshly reset DB and a live API on :8000."""
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from worker import process_next_report

BASE = "http://127.0.0.1:8000"


def call(method, path, tenant, body=None, key=None):
    headers = {"Content-Type": "application/json", "X-Demo-Tenant": tenant}
    if key is not None:
        headers["Idempotency-Key"] = key
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urlopen(Request(BASE + path, data, headers, method=method), timeout=5) as r:
            return r.status, json.load(r)
    except HTTPError as e:
        return e.code, json.load(e)


def post(tenant, month, key=None):
    return call("POST", "/reports", tenant, {"month": month}, key)


with ThreadPoolExecutor(10) as pool:
    results = list(pool.map(lambda _: post("acme", "2026-11", "k1"), range(10)))
ids = {body["job_id"] for status, body in results if status == 201}
assert len(ids) == 1 and all(s == 201 for s, _ in results), results
job_id = ids.pop()

assert post("acme", "2026-11", "k1") == (201, {"job_id": job_id})
assert post("acme", "2026-10", "k1")[0] == 409
assert post("acme", "2026-11", "")[0] == 422
assert post("acme", "2026-11", "x" * 81)[0] == 422
assert post("acme", "2026-11", "x" * 80)[0] == 201
assert post("acme", "2027-01", "k2")[0] == 422

other_status, other = post("other", "2026-11", "k1")
assert other_status == 201 and other["job_id"] != job_id
assert post("acme", "2026-11", "k3")[1]["job_id"] != job_id
assert post("acme", "2026-11")[1] != post("acme", "2026-11")[1]
assert call("GET", f"/reports/{job_id}", "other")[0] == 404

while process_next_report():
    pass
first = call("GET", f"/reports/{job_id}", "acme")[1]
assert first["status"] == "complete" and first["result"] == {"total_cents": 4200}, first
assert call("GET", f"/reports/{other['job_id']}", "other")[1]["result"] == {"total_cents": 900}
while process_next_report():
    pass
assert call("GET", f"/reports/{job_id}", "acme")[1] == first
print("PASS: idempotency, conflicts, tenant isolation and worker totals")
