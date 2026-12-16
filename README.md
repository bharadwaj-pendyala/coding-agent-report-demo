# Coding agent report demo

A report request can succeed even when its response gets lost. Retrying it should return the original job, without creating another job for the same intent. This small FastAPI and PostgreSQL app gives a coding agent that task, then checks the result through real HTTP requests and durable database rows.

Use it to follow the request, review an agent's patch, and decide whether the application meets the ticket. It accompanies Bharad's talk, **Why Coding Agents Finish the Wrong Job**. The captured agent run in this example passed. The title is a question to examine through acceptance criteria, not a claim that this run failed.

## Project skeleton

```text
starter/               Existing API without retry support
working/               Your editable copy, created by prepare.py and ignored by Git
TICKET.md              Complete agent task, REPORT-101
presenter/prepare.py   Copies a fixture and resets the disposable database
presenter/verify.py    External acceptance check, owns its API process
reference/             Separately prepared fallback solution
captured-candidate/    Exact delivered code from the recorded agent run
verification/          Historical source-preparation transcripts
PROVENANCE.md          Pinned source, evidence links and scope of the result
CANDIDATE-SHA256.json  Hashes of the captured candidate's unchanged files
requirements.txt       Pinned runtime dependencies
```

## Set up locally

Use Python 3.13 and PostgreSQL 17. PostgreSQL's `initdb`, `pg_ctl` and `createdb` must be on PATH. On Homebrew installations they may need the versioned PostgreSQL `bin` directory added to PATH. Keep ports 55439, 8000 and 8019 free. Commands below use a POSIX shell and run from the repository root unless stated otherwise.

```bash
git clone https://github.com/bharadwaj-pendyala/coding-agent-report-demo.git
cd coding-agent-report-demo
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
initdb -D /tmp/coding-agent-report-pg -A trust --no-locale -E UTF8
pg_ctl -D /tmp/coding-agent-report-pg -l /tmp/coding-agent-report-pg.log -o '-p 55439 -h 127.0.0.1 -k /tmp' start
createdb -h 127.0.0.1 -p 55439 coding_agents_demo
export DATABASE_URL=postgresql://127.0.0.1:55439/coding_agents_demo
python presenter/prepare.py starter
cd working
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

This cluster uses local trust authentication for a disposable demo. Do not expose it to a network. If the cluster already exists, start it rather than repeating `initdb` or `createdb`.

Both presenter scripts replace the database's entire `public` schema. They require the database name `coding_agents_demo`, but that name check does not protect useful data placed there. Use only a dedicated disposable database. Stop other demo APIs and workers before a reset.

## Follow one request

In another terminal, activate the same environment and export the same `DATABASE_URL`. Run from `working/`:

```bash
source ../.venv/bin/activate
export DATABASE_URL=postgresql://127.0.0.1:55439/coding_agents_demo
python smoke.py
curl -s http://127.0.0.1:8000/reports/1 -H 'X-Demo-Tenant: acme'
python worker.py
curl -s http://127.0.0.1:8000/reports/1 -H 'X-Demo-Tenant: acme'
```

`smoke.py` uses only the standard library, so it passes in any Python environment. `worker.py` needs the installed requirements. If it fails with `ModuleNotFoundError: No module named 'psycopg'`, this terminal has a different environment active. Activate `.venv` and run it again.

On a fresh starter database the smoke request creates job 1. Before the worker runs its status is `pending`; afterward it is `complete` with `{"total_cents":4200}`. The seeded acme invoices are 1200 and 3000 cents. The other tenant has 900 cents.

`app.py` inserts a report row. That same row is durable pending work, so there is no separate enqueue operation. `worker.py` locks the next pending row, sums invoices for its tenant and month, and commits the result with its status in one transaction. A crash before commit leaves the row pending. `db.py` supplies the database connection; `schema.sql` defines and seeds the clean database.

## Give the agent the ticket

Open `working/` as the agent's editable project. Supply the full [TICKET.md](TICKET.md) and ask the agent to implement it and report its evidence. Any coding agent can try the exercise; no agent SDK or API key is needed by the application itself.

The ticket requires optional `Idempotency-Key` support. Matching tenant, key and validated month must return the same ID under concurrent requests and after API restart. A changed month with the same tenant and key must return 409 without new work. Keys must contain 1 to 80 characters. Tenants, different keys and requests without keys must remain independent.

For a fair rehearsal, configure your agent's write permissions so only the supplied working workspace is editable. The presenter, reference and captured candidate should stay outside those permissions. Sibling folders alone do not enforce a sandbox. This repository does not install a runtime completion hook or prevent the agent from reading solutions.

Save the initial state, model settings, final patch, agent commands and observed results before resetting. A normal smoke check covers the existing request path; it does not establish the concurrent retry contract.

## Run acceptance

Stop the walkthrough API with Ctrl-C. From the repository root, with the environment active and `DATABASE_URL` exported:

```bash
python presenter/verify.py working --reset
```

Exit 0 with `ACCEPTED` means the demonstrated contract passed. The verifier starts its own API on port 8019, sends five rounds of twenty synchronized requests, checks both returned IDs and new durable rows, and exercises replay, conflict, tenant isolation, independent requests and key-length validation. It restarts the API, drains work twice and checks both tenant totals. A startup error is an infrastructure problem; inspect the printed API log path before calling it a contract failure.

You can establish the baseline and compare both solutions directly:

```bash
python presenter/verify.py starter --reset
python presenter/verify.py reference --reset
python presenter/verify.py captured-candidate --reset
```

Run these commands individually. The starter intentionally exits 1 because concurrent retries create multiple IDs. Both solutions should exit 0 with one ID and one new row per round. The presenter verifier is external acceptance, not an installed agent completion gate. Enforcing its decision requires integration with your runtime's completion mechanism and protection of the verifier and its execution environment.

## Reset and stage fallback

Save the agent's patch before replacing `working/`. Stop all demo processes, then run:

```bash
python presenter/prepare.py starter --reset
```

For a prepared fallback, substitute `reference` for `starter`, then run acceptance against `working`. Label it as the prepared reference. To inspect the actual observed solution, run acceptance against `captured-candidate` and review that folder. Do not present the starter as an agent mistake or manufacture a failure when a candidate passes.

Rehearse dependency installation before going on stage. If the live agent cannot start, use the captured candidate and its [original evidence](PROVENANCE.md). If a check fails, show its actual output and allow a bounded repair with the same ticket and acceptance checks. Report incomplete if it remains incomplete.

When finished, stop all demo processes and the temporary cluster:

```bash
pg_ctl -D /tmp/coding-agent-report-pg stop
```

## What this example establishes

The solutions use `UNIQUE(tenant, idempotency_key)`, `INSERT ... ON CONFLICT DO NOTHING RETURNING`, and a separate lookup of the winner followed by a month comparison. The lookup assumes PostgreSQL's default READ COMMITTED isolation and no concurrent report deletion. NULL keys retain unkeyed behavior.

`X-Demo-Tenant` is a demo identity input, not authentication. Months are limited to 2026. Keys are retained indefinitely. Schema reset replaces production migration work. Results remain in PostgreSQL, so this does not demonstrate exactly-once external delivery, every crash schedule, or production security. Five synchronized rounds do not prove every possible interleaving.

See [PROVENANCE.md](PROVENANCE.md) for the distinction between the prepared reference and the interrupted then resumed actual run, and [VALIDATION.md](VALIDATION.md) for this standalone extraction's checks. No source license was supplied; no reuse license is inferred here.
