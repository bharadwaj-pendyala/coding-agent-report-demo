# Source and captured result

Extracted from [bharad-portfolio PR #197](https://github.com/bharadwaj-pendyala/bharad-portfolio/pull/197), commit `ab8fed0c221e09b565b542936ca768a6a71b6268`, directory `examples/coding-agents/`.

`starter/`, `reference/`, `presenter/`, `TICKET.md`, `requirements.txt` and the historical `verification/` transcripts retain their source bytes. `captured-candidate/` is an unchanged copy of `runs/2026-12-15-codex/completed-candidate/`. Verify its files with `CANDIDATE-SHA256.json`. README and standalone validation notes were written for this repository.

The prepared `reference/` and actual `captured-candidate/` are different artifacts. The starter lacks the requested feature by design. It is not an agent failure.

## Actual run

Codex CLI 0.166.0, configured model `gpt-6.1-sol`, medium reasoning, completed this task after a usage-limit interruption. The environment was restored and the same conversation resumed. The completed candidate passed the frozen independent verifier without an acceptance-feedback repair. Five rounds of twenty synchronized requests each produced one ID and one total new durable job. Restart, conflict, tenancy, unkeyed behavior and worker totals of 4200 and 900 cents passed.

Active segments lasted 76.060 and 56.282 seconds. These durations exclude the interruption and restoration; they are not uninterrupted latency. This single run establishes neither model superiority nor a demonstrated agent failure.

[Original run explanation and evidence](https://github.com/bharadwaj-pendyala/bharad-portfolio/tree/ab8fed0c221e09b565b542936ca768a6a71b6268/examples/coding-agents/runs/2026-12-15-codex) includes the prompts, raw traces, patches, frozen verifier, logs and hashes. Raw traces are not republished here. Historical transcripts in `verification/` describe source preparation checks, including deliberately mutated reference fixtures; their temporary machine paths are not portable. The current presenter verifier additionally checks key lengths 80 and 81.

## Permissions

The source repository did not supply a license file at extraction. No license is inferred or added here. Public availability does not itself grant an open-source license. This repository is published by the source owner's request; reuse permissions remain unspecified until the owner supplies a license.
