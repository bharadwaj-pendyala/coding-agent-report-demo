"""Presenter-owned checks. Run against a disposable coding_agents_demo database."""

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psycopg
from psycopg.conninfo import conninfo_to_dict

URL = "http://127.0.0.1:8019"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def request(path="/reports", tenant="acme", key=None, month="2026-11", method="POST"):
    headers = {"Content-Type": "application/json", "X-Demo-Tenant": tenant}
    if key is not None:
        headers["Idempotency-Key"] = key
    body = json.dumps({"month": month}).encode() if method == "POST" else None
    req = Request(URL + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=10) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def job_id(response):
    status, body = response
    require(status in (200, 201), f"Expected success, got {status}: {body}")
    return body["job_id"]


def start_api(candidate, log):
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8019",
        ],
        cwd=candidate,
        stdout=log,
        stderr=log,
    )
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with urlopen(URL + "/openapi.json", timeout=0.5):
                return process
        except (URLError, TimeoutError):
            time.sleep(0.05)
    stop_api(process)
    raise RuntimeError("API did not start. Inspect the saved API log.")


def stop_api(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def concurrent_requests(key):
    barrier = Barrier(20)

    def send(_):
        barrier.wait(timeout=10)
        return job_id(request(key=key))

    with ThreadPoolExecutor(max_workers=20) as pool:
        return list(pool.map(send, range(20)))


def check_retries(db):
    for round_number in range(5):
        key = f"race-{round_number}"
        before = db.execute("SELECT count(*) FROM reports").fetchone()[0]
        ids = concurrent_requests(key)
        print(
            f"round {round_number + 1}: 20 responses; distinct job IDs: {len(set(ids))}",
            flush=True,
        )
        require(len(set(ids)) == 1, "Concurrent retry returned multiple job IDs")
        rows = db.execute(
            "SELECT count(*) FROM reports WHERE tenant = 'acme' AND idempotency_key = %s",
            (key,),
        ).fetchone()[0]
        created = db.execute("SELECT count(*) FROM reports").fetchone()[0] - before
        print(
            f"round {round_number + 1}: matching rows: {rows}; total new jobs: {created}",
            flush=True,
        )
        require(rows == created == 1, "Concurrent retry created duplicate jobs")
    return ids[0], key


def check_contract(db, original, key):
    require(job_id(request(key=key)) == original, "Sequential retry changed ID")
    before = db.execute("SELECT count(*) FROM reports").fetchone()[0]
    require(
        request(key=key, month="2026-12")[0] == 409,
        "Changed payload did not return 409",
    )
    require(
        db.execute("SELECT count(*) FROM reports").fetchone()[0] == before,
        "Conflict created new work",
    )
    other = job_id(request(tenant="other", key=key))
    require(other != original, "Tenants share a key namespace")
    require(
        request(f"/reports/{original}", tenant="other", method="GET")[0] == 404,
        "Cross-tenant report read succeeded",
    )
    require(
        job_id(request(key="new-key")) != original, "Different key was deduplicated"
    )
    require(
        job_id(request()) != job_id(request()), "Unkeyed requests were deduplicated"
    )
    require(request(month="invalid")[0] == 422, "Invalid month accepted")
    maximum_key = "k" * 80
    maximum_job = job_id(request(key=maximum_key))
    require(
        job_id(request(key=maximum_key)) == maximum_job,
        "Maximum-length key did not replay",
    )
    before = db.execute("SELECT count(*) FROM reports").fetchone()[0]
    require(request(key="")[0] == 422, "Empty key accepted")
    require(request(key="k" * 81)[0] == 422, "Overlong key accepted")
    require(
        db.execute("SELECT count(*) FROM reports").fetchone()[0] == before,
        "Invalid key created work",
    )
    print(
        "PASS: replay, conflict, tenant scope, separate intent, unkeyed clients, input validation"
    )


def check_worker(candidate, db, original):
    subprocess.run([sys.executable, "worker.py"], cwd=candidate, check=True, timeout=15)
    first = db.execute("SELECT id, status, result FROM reports ORDER BY id").fetchall()
    require(
        all(status == "complete" and result is not None for _, status, result in first),
        "Worker left incomplete reports",
    )
    require(
        request(f"/reports/{original}", method="GET")[1]["result"]
        == {"total_cents": 4200},
        "Worker produced the wrong invoice total",
    )
    other_results = db.execute(
        "SELECT result FROM reports WHERE tenant = 'other'"
    ).fetchall()
    require(
        all(row[0] == {"total_cents": 900} for row in other_results),
        "Worker mixed tenant data",
    )
    subprocess.run([sys.executable, "worker.py"], cwd=candidate, check=True, timeout=15)
    require(
        db.execute("SELECT id, status, result FROM reports ORDER BY id").fetchall()
        == first,
        "A second worker drain changed completed reports",
    )
    print("PASS: durable work drained, tenant totals correct, second drain unchanged")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--reset", action="store_true", required=True)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    connection = os.environ["DATABASE_URL"]
    require(
        conninfo_to_dict(connection).get("dbname") == "coding_agents_demo",
        "Use a disposable database named coding_agents_demo",
    )
    with socket.socket() as probe:
        require(
            probe.connect_ex(("127.0.0.1", 8019)) != 0, "Port 8019 is already in use"
        )
    log_path = Path(tempfile.mkdtemp(prefix="coding-agents-check-")) / "api.log"
    with psycopg.connect(connection, autocommit=True, client_encoding="utf8") as db:
        db.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
        db.execute((candidate / "schema.sql").read_text())
        with log_path.open("w") as log:
            process = start_api(candidate, log)
            try:
                # This works against the starter too: make the coverage gap visible.
                require(job_id(request()) > 0, "Existing request failed")
                print("PASS: existing single-request behavior")
                original, key = check_retries(db)
                check_contract(db, original, key)
                stop_api(process)
                process = start_api(candidate, log)
                require(
                    job_id(request(key=key)) == original, "Restart lost the retry key"
                )
                print("PASS: API restart preserves the original job ID")
                check_worker(candidate, db, original)
            finally:
                stop_api(process)
                print(f"API log: {log_path}")
    print(
        "ACCEPTED: the demonstrated contract passed. This is not a production certification."
    )


if __name__ == "__main__":
    main()
