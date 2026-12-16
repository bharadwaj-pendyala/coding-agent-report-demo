import json
from urllib.request import Request, urlopen

request = Request(
    "http://127.0.0.1:8000/reports",
    data=json.dumps({"month": "2026-11"}).encode(),
    headers={"Content-Type": "application/json", "X-Demo-Tenant": "acme"},
)
with urlopen(request, timeout=5) as response:
    assert response.status == 201
    assert json.load(response)["job_id"] > 0
print("PASS: one request creates a report. Retries have not been checked.")
