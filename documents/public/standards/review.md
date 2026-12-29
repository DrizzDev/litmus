# Review standard

> **Every review checks every line below, in order.** A line that does not apply is marked "not applicable" with a
> reason, never skipped in silence. A rule no tool checks is checked here by reading the diff.

Review every change against [engineering](engineering.md), [evaluation](evaluation.md), [security](security.md),
[writing](writing.md).

---

## 1. Checklist

Inspect the full working tree, untracked files included.

| ID | Area | Verify | Rules |
| :--- | :--- | :--- | :--- |
| **R1.1** | Boundaries | Every import points inward. No vendor type in `core`. No adapter imports a sibling. | E1 |
| **R1.2** | Naming | One-word files, `__name` privates, `_id` and `_at` suffixes, dot-path events, no vague names. | E2 |
| **R1.3** | Python | Keyword-only calls, `exception` as the caught name, `:=`, no ladders, no None fallbacks. | E3 |
| **R1.4** | Unchecked rules | Every rule that ruff and pyright cannot check, which is most of the engineering standard. | Engineering |
| **R1.5** | Grader integrity | The agent cannot see graders, answer keys or planted-condition notes. Planted conditions use the provider's real messages. | V1, S2 |
| **R1.6** | Evidence | Every number in a report comes from stored records, with its count, interval, settings and cost. | V4, V5 |
| **R1.7** | Resources and spend | Every sandbox and world is closed on success, error and cancellation. No paid call ran without approval. | E6, S4 |
| **R1.8** | Observability | Structured events with `run.id` and `trial.id` on every new runtime path. No secret in any log. | E7, S3 |
| **R1.9** | Tests | Integration or end-to-end only, through a real entry point. No unit test, no mock of our own code, foils for every grader rule and check. | E9 |
| **R1.10** | Documents | `README.md`, the affected documents and `.env.example` match the change. The text follows the writing standard. | W |

---

## 2. Gates

Run focused checks while iterating, then the full gate before handoff.

```bash
make format    # apply the safe fixes first
make check     # the merge gate: ruff and pyright
```

| Area | Command or evidence |
| :--- | :--- |
| Lint and format | `ruff check` and `ruff format --check` |
| Types | `pyright` |
| Proof | `make verify` |
| Secrets | `gitleaks` through `pre-commit` |
| Grader proof | the task's foils pass on the real world |
| Paid run | smoke slice first, then the full run, with the spend recorded |

> Report a check you could not run, such as a paid call without approval, as **unverified**. Never assume it passed.

---

## 3. Report format

Every review or handoff states, in this order:

1. The outcome and the changed files, with full paths.
2. The exact commands run and their results, verified apart from unverified.
3. Findings, each with severity, file, cause and fix.
4. The remaining risks and gaps.

| Severity | Means |
| :--- | :--- |
| `Blocker` | Breaks isolation, grader integrity, data integrity or the gate. Stops the merge. |
| `Critical` | A wrong result or a lost record in a normal path. |
| `Major` | A rule violation or a missing test for new behavior. |
| `Minor` | A local style or clarity defect. |
| `Suggestion` | An optional improvement. |

---

## 4. Review checklist

- [ ] **R1** Every line of the checklist in section 1 is checked, or marked "not applicable" with a reason.
- [ ] **R2** `make format` and `make check` pass, and every check that could not run is reported as unverified.
- [ ] **R3** The report holds the outcome, the full paths, the exact commands and results, the findings and the gaps.
