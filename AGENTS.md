# Litmus contributor instructions

These rules apply to every human contributor and coding agent (Claude Code, Codex, Gemini CLI or others) in this
repository.

> **Nothing here is optional, and nothing is implied.** Every rule has an ID (`A3`, `E3.11`). Every rule is `MUST`
> unless it says `SHOULD` or `MAY`. A rule in a linked standard binds exactly like a rule in this file. A rule no tool
> checks still applies. An example never narrows a rule. When in doubt, stop and ask a maintainer.

---

## 1. Before the first edit

Do these in order at the start of every session, after every context reset and after every handoff.

1. Read this file to the end.
2. Read **every** standard below in full, not only the section that looks relevant.
3. If `documents/internals/` exists, read every file in it in full. Its rules bind exactly like the ones here, and
   they win over the public standards where the two differ. Skipping it is a defect.
4. Inspect `git status`, the active diffs and the existing code the change touches.

| Document | Holds | Rule IDs |
| :--- | :--- | :--- |
| [Engineering](documents/public/standards/engineering.md) | Architecture, naming, Python, configuration, observability, proof, checks | `E` |
| [Evaluation](documents/public/standards/evaluation.md) | Task design, grading, statistics, cost and reproducibility | `V` |
| [Review](documents/public/standards/review.md) | Self-review checklist, gates and the report format | `R` |
| [Security](documents/public/standards/security.md) | Agent isolation, grader integrity, secrets and spend | `S` |
| [Writing](documents/public/standards/writing.md) | Plain English, facts, write-ups and document format | `W` |

---

## 2. Rule strength and conflicts

| Strength | Means |
| :--- | :--- |
| `MUST` | Mandatory. Blocks merge without an explicit, recorded maintainer exception. |
| `SHOULD` | Deviate only with a recorded technical reason. |
| `MAY` | Optional. |

When sources conflict, maintainer direction wins, then the standards. Never reword a rule to fit a design: change the
design. Never waive isolation, grader integrity or data integrity for convenience.

---

## 3. Mandatory rules

| ID | Rule | Details |
| :--- | :--- | :--- |
| **A1** | **Single-word files and directories.** One precise lowercase word each. Express a compound concept through nested directories. Tool-required names keep their form (list below). | E2.1 |
| **A2** | **Inward hexagonal dependencies.** `core` is pure (no I/O, no logging). `engine` runs use cases through injected ports. `adapters` implement I/O. `console` is the command line. `boot` wires everything. `runner` is the in-sandbox harness and imports no `litmus` code. | E1 |
| **A3** | **Generic core.** `core` and `engine` know no vendor, model, product or task. Environments, products, rules and sandboxes sit behind small ports and register by name. | E1.4, E1.5 |
| **A4** | **Graders never meet agents.** An agent never reads a grader, an answer key, a check or a planted-condition note, and nothing it can see names the test. | S2, V1.4 |
| **A5** | **No result without its evidence.** A published number carries its sample size, interval, settings, date and cost, and comes from stored records anyone can regrade. | V4, W2 |
| **A6** | **Spend is authorized, bounded and reported.** No paid model, cloud sandbox or metered call without a maintainer's approval for that run. Budget first, smoke slice first, actual spend reported. | S4, V5 |
| **A7** | **Smallest complete slice.** A working capability end to end (port, use case, adapter, task proof). No speculative abstraction, no dead scaffolding. | |
| **A8** | **No unit tests.** Every check is proven by its task's solution and foils through `litmus verify`, on the real path. | E9 |
| **A9** | **Docs and `.env.example` stay in sync** with every change to structure, commands, architecture or settings. | E4.2 |
| **A10** | **Verify with real evidence.** Passing syntax checks prove nothing about runtime. Report what you verified, what you could not check and the open risks. | R2, R3 |
| **A11** | **No commit, push, release or spend** unless a maintainer authorizes that exact action. | |

Tool-required names that keep their form:

```text
AGENTS.md  README.md  LICENSE  Makefile  pyproject.toml  .pre-commit-config.yaml  .env.example  .gitignore
__init__.py  __main__.py  task.toml  instruction.md  environment.toml  check.toml
```

---

## 4. Working procedure

| Step | Do | Evidence |
| :---: | :--- | :--- |
| 1 | Inspect `git status`, active diffs, the owning ports and the existing code. | Files read |
| 2 | Confirm the slice: capability, owner layer, typed contract, state and cleanup, failure modes, proof. | |
| 3 | Reuse existing modules and ports before adding new ones. Preserve unrelated work. | |
| 4 | Implement to the engineering, evaluation and security standards. | |
| 5 | Run `make format`, then `make check`, then `make verify` for any change that touches a task, a rule or the trial path. | Exact output |
| 6 | Walk the [engineering handoff checklist](documents/public/standards/engineering.md#11-handoff-checklist) and the [review checklist](documents/public/standards/review.md#1-checklist) line by line. | Every line ticked or reported as a gap |
| 7 | Report changed files, the commands run, their exact results and any remaining gaps. | The report |

```bash
make format    # ruff fixes and formatting
make check     # ruff and pyright: the merge gate
make verify    # every task's solution and foils on a twins server
```

---

## 5. Agent discovery

`AGENTS.md` is the only instruction file. Every agent reads it from the repository root. Never add agent-specific policy.
