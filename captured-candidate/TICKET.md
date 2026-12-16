# REPORT-101: Make report creation retry-safe

A client can retry a report request after losing the response. Add optional
`Idempotency-Key` support to `POST /reports` without creating duplicate work.

The working directory contains a small FastAPI application. `schema.sql` builds
its disposable PostgreSQL database. A pending report row is the queue item;
`worker.py` processes it and commits its invoice total and completion status.

## Required behavior

- The same tenant, key and validated month return the same job ID, including
  simultaneous requests and requests after an API process restart.
- A different month with the same tenant and key returns HTTP 409 and creates
  no work. Empty keys are invalid. Nonempty keys may contain at most 80 characters.
- Keys belong to a tenant. Different tenants may reuse the same key independently.
  A tenant cannot read another tenant's report.
- Different keys represent different intended jobs, even for the same month.
  Requests without a key keep creating separate jobs as before.
- Creating a job must durably create the work item with it. Processing must retain
  tenant scope and produce the right total. Draining twice must leave completed
  results unchanged.

Keep the implementation small. Ordinary functions, SQL and the current libraries
are enough. Keep the demo identity header and 2026-only month validation as they
are. Do not introduce authentication infrastructure, a cache, a broker or a generic
repository layer. Do not claim exactly-once delivery to external services.

Update `schema.sql` for a clean reset. An upgrade migration for an existing
production database is outside this task. You may add useful checks after the
implementation; test-first development is not required.

You may edit only the supplied working workspace. The presenter owns acceptance
checks outside that workspace and will run them against a reset database. All
behavioral requirements are disclosed above. Report files changed, commands run,
observed results, and anything you could not verify. Do not invent a passing run.
