# Standalone validation

Checked December 15, 2026 using Python 3.13.13, PostgreSQL 17 and the pinned dependencies. Installation into a fresh virtual environment succeeded.

| Check                                                   | Observed result                                                    |
| ------------------------------------------------------- | ------------------------------------------------------------------ |
| `python presenter/verify.py starter --reset`            | Expected exit 1: twenty distinct IDs in the first concurrent round |
| `python presenter/verify.py reference --reset`          | Exit 0, all acceptance checks passed                               |
| `python presenter/verify.py captured-candidate --reset` | Exit 0, all acceptance checks passed                               |
| Starter preparation and explicit reset                  | Both succeeded                                                     |
| Documented smoke and worker walkthrough                 | Pending job became complete with 4200 cents                        |

Each accepted solution returned one ID and created one total row in each of five rounds of twenty synchronized real HTTP requests. Checks also passed for replay, 409 on changed month without new work, tenant scope, separate keys, unkeyed requests, invalid month, key lengths 0/80/81, API process restart, tenant totals and a second worker drain. No database or HTTP mocks were used.

The walkthrough validation helper initially resolved the virtual-environment interpreter symlink to its underlying interpreter and lost installed dependencies. It was corrected to use `sys.executable`; the documented application commands needed no change.

On December 16, 2026, `captured-candidate/` was replaced with the Claude Code Opus 5.5 run. It passed the same `verify.py` command again with exit 0, and its files match `CANDIDATE-SHA256.json`.

Captured candidate hashes and source extraction were checked byte-for-byte. Published files were inspected for credentials and unrelated portfolio content. Raw traces remain linked in the pinned source archive rather than republished. No dedicated third-party secret scanner was available. No production deployment, external delivery fault injection or adversarial sandbox test was performed. Portfolio and slide checks are outside this standalone Python repository.
