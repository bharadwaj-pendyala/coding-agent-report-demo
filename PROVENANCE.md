# Source and captured result

Extracted from [bharad-portfolio PR #197](https://github.com/bharadwaj-pendyala/bharad-portfolio/pull/197), commit `ab8fed0c221e09b565b542936ca768a6a71b6268`, directory `examples/coding-agents/`.

`starter/`, `reference/`, `presenter/`, `TICKET.md`, `requirements.txt` and the historical `verification/` transcripts retain their source bytes. `captured-candidate/` is an unchanged copy of `runs/2026-12-16-claude-opus/candidate/` from commit `e358637`. Verify its files with `CANDIDATE-SHA256.json`. README and standalone validation notes were written for this repository.

The prepared `reference/` and actual `captured-candidate/` are different artifacts. The starter lacks the requested feature by design. It is not an agent failure.

## Actual run

Claude Code 2.1.327 with `claude-opus-5-5` at medium effort completed this task in one uninterrupted session of 65 seconds. It changed `app.py` and `schema.sql` and added `check_idempotency.py`. The candidate passed the current presenter verifier without an acceptance-feedback repair. Five rounds of twenty synchronized requests each produced one ID and one total new durable job. Replay, conflict, tenancy, unkeyed behavior, key lengths, API restart and worker totals of 4200 and 900 cents passed.

The agent's first self-check reached an unrelated walkthrough API on port 8000, not its own. That was a rehearsal setup fault, not a patch fault. This single run establishes neither model superiority nor a demonstrated agent failure.

[Run explanation and evidence](https://github.com/bharadwaj-pendyala/bharad-portfolio/tree/e358637/examples/coding-agents/runs/2026-12-16-claude-opus) includes the prompt, raw trace, patch, frozen verifier, verifier output and API log. An [earlier Codex run](https://github.com/bharadwaj-pendyala/bharad-portfolio/tree/e358637/examples/coding-agents/runs/2026-12-15-codex) also passed after a usage-limit interruption and resume. Raw traces are not republished here. Historical transcripts in `verification/` describe source preparation checks, including deliberately mutated reference fixtures; their temporary machine paths are not portable.

## Permissions

The source repository did not supply a license file at extraction. No license is inferred or added here. Public availability does not itself grant an open-source license. This repository is published by the source owner's request; reuse permissions remain unspecified until the owner supplies a license.
