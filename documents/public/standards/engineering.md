# Engineering standard

> **Read this whole file before the first edit of a session.** Every rule has an ID (`E3.4`). Every rule is `MUST`
> unless it says `SHOULD` or `MAY` (see [AGENTS.md](../../../AGENTS.md)). No rule overrides another, no example narrows
> a rule, and a rule no check covers still applies. Walk the [handoff checklist](#11-handoff-checklist) line by line
> before you report a slice done.

Apply this standard together with [evaluation](evaluation.md), [review](review.md), [security](security.md) and
[writing](writing.md).

| Part | Section | Part | Section |
| :--- | :--- | :--- | :--- |
| 1 | [Architecture](#1-architecture) | 7 | [Observability](#7-observability) |
| 2 | [Naming and layout](#2-naming-and-layout) | 8 | [Dependencies and open source](#8-dependencies-and-open-source) |
| 3 | [Python](#3-python) | 9 | [Proof](#9-proof) |
| 4 | [Configuration](#4-configuration) | 10 | [Checks and commands](#10-checks-and-commands) |
| 5 | [Records and reproducibility](#5-records-and-reproducibility) | 11 | [Handoff checklist](#11-handoff-checklist) |
| 6 | [Concurrency and reliability](#6-concurrency-and-reliability) | | |

---

## 1. Architecture

Litmus is a **modular monolith with hexagonal (ports and adapters) boundaries**. One process can author, run, grade and
report. Runners move trials to other machines without a change to business logic.

| Layer | Holds | May import |
| :--- | :--- | :--- |
| **Domain** `core` | Pure models, enums, state machines, statistics, errors and port protocols | Python stdlib and `pydantic` only. No I/O, logging, environment read or vendor import. |
| **Application** `engine` | Use cases: plan a run, execute trials, grade, aggregate, price and report | `core` and stdlib. External calls only through injected ports. |
| **Adapters** `adapters/*` | Environments, sandboxes, the gateway, stores, tunnels, the task catalog | `core`, `engine`, their own group and approved SDKs. Never a sibling adapter. |
| **Interface** `console` | The command line and its tables | `core`, `engine` and itself. |
| **Harness** `runner` | The agent harness that runs inside a sandbox | Its own SDKs only. Never `litmus`. |
| **Composition** `boot` | Settings, plugin registry, process start and stop | Every layer. No business policy. |

```text
boot ──► adapters, console ──► engine ──► core
  └──────────┴──────────────────┴─────────►┘   every arrow points inward; nothing points out of core
```

| ID | Rule |
| :--- | :--- |
| **E1.1** | **Dependencies point inward.** An import that points outward is a defect, whatever it saves. |
| **E1.2** | **No cross-adapter imports.** Adapters collaborate through `engine` use cases and `core` ports. |
| **E1.3** | **No external types in the domain.** Provider payloads, HTTP responses, sandbox handles and SDK objects stay in their adapter, which maps them once into `core` models. |
| **E1.4** | **Consumer-shaped ports.** Small protocols, one per collaborator. No catch-all interface. |
| **E1.5** | **One authority per concept.** One registry owns the environments, one the rules, one the products. Never a second list beside the first. Never a silent fallback for an unknown name. |
| **E1.6** | **`boot` owns process resources.** HTTP clients, sandbox clients and telemetry are built once per process and injected. No global mutable singleton. No process-wide cache of derived state. |

---

## 2. Naming and layout

| ID | Rule | ✅ Do | ❌ Don't |
| :--- | :--- | :--- | :--- |
| **E2.1** | **One lowercase word per file and directory, strictly.** Nest as deep as the concept needs. Tool-required names keep their form ([AGENTS.md](../../../AGENTS.md)). | `adapters/sandbox/vercel.py` | `vercel_sandbox.py` |
| **E2.2** | **Placement.** In every package, models live in `schemas/`, enums in `constants/`, port protocols in `interfaces/`, one per file. | `core/schemas/trial.py` | two models in `models.py` |
| **E2.3** | **Symbol case.** `PascalCase` classes and enums, `snake_case` methods, variables and modules, `UPPER_SNAKE_CASE` enum members. | `class TrialRecord` | `class trial_record` |
| **E2.4** | **Private is `__name`.** Never a single underscore. A method only its own class calls is private. | `self.__grade(...)` | `self._grade(...)` |
| **E2.5** | **Class names say what they hold,** in as many words as that takes (`TrialRecord`, `PriceTable`). Only files and directories are limited to one word. A stranger understands the name at once. Prefer the industry term to a coined word. A name that needs "and" means two jobs. | `PriceTable` | `CostAndUsageThing` |
| **E2.6** | **New public names go to the owner before code.** | | |
| **E2.7** | **Keys and times.** A model's own key is `id`. References end in `_id`. Timestamps end in `_at`. Durations are `timedelta` with no unit suffix. | `trial_id`, `started_at` | `trial`, `start_ts`, `timeout_s` |
| **E2.8** | **Codes and events are lowercase dot paths,** with no underscore inside a segment. | `trial.finished` | `trial_finished` |
| **E2.9** | **No vague names.** | `pricing/` | `utils`, `helpers`, `misc`, `common`, `manager` |
| **E2.10** | **American spelling** in identifiers, docstrings, comments and documents. | `behavior` | `behaviour` |

---

## 3. Python

### Language and models

| ID | Rule |
| :--- | :--- |
| **E3.1** | **Python 3.12 or later.** `ruff` formats and lints, `pyright` checks types. |
| **E3.2** | **Classes only.** Every function is a method on a cohesive class. No module-level function, no nested function, no lambda. |
| **E3.3** | **Models are Pydantic** `BaseModel` with `ConfigDict(frozen=True, extra="forbid")` for every entity, value object and boundary contract. Never `@dataclass`. |
| **E3.4** | **Every field is described** with `Field(description=...)`. Single-field rules go in `Field`. A validator is only for a rule that spans fields. |
| **E3.5** | **No raw container across a boundary.** A `dict` or `tuple` never crosses a layer. Return a named model. |
| **E3.6** | **Full hints, `typing` aliases.** `List`, `Dict`, `Optional`, `Union`. Never `list[str]` or `A \| B`. `Any` only at the outermost parsing boundary of an adapter. |
| **E3.7** | **Enums** are `StrEnum` or `IntEnum`, values uppercase and equal to the name (`PASS = "PASS"`). Lifecycle is an enum with explicit transitions, never loose booleans. Meaningful order lives once in an `IntEnum` and is tested. |
| **E3.8** | **No module-level constant or variable** other than `__all__`. A fixed set is an enum. A tunable is a setting. |

```python
class TrialCost(BaseModel):
    """
    The spend of one trial, priced from its token usage.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    rate: float = Field(description="Dollars per million output tokens")
    tokens: int = Field(description="Output tokens the trial used")
```

### Control flow

| ID | Rule |
| :--- | :--- |
| **E3.9** | **Variants are strategies.** A variant of behavior is a strategy with polymorphic hooks, chosen from a registry. No boolean flag steering control flow. |
| **E3.10** | **No `if` ladder over kinds and no nested `if`/`else`.** |
| **E3.11** | **Bind a tested value in its condition** with `:=`. A condition that can skip the binding through `and` or `or` keeps the assignment on its own line. |
| **E3.12** | **Absence is modeled.** No `Optional` threaded through flows. No `x if x is not None else y`. Use a null object or a variant type. |
| **E3.13** | **No golfing.** No booleans in arithmetic, no clever one-liners that hide a branch. |

```python
# ✅ E3.11
if verdict := self.__grade(record=record):
    return verdict

# ❌ E3.11
verdict = self.__grade(record=record)
if verdict:
    return verdict
```

### Calls, errors and I/O

| ID | Rule |
| :--- | :--- |
| **E3.14** | **Keyword-only parameters.** A method with more than one parameter takes `*, ...`. A dunder method keeps the parameters its Python protocol defines (`__eq__(self, other)`). |
| **E3.15** | **Internal callers pass keywords.** Positional calls only for the stdlib and third-party APIs. |
| **E3.16** | **Catch the narrowest type, name it `exception`.** Raise typed errors with a stable dotted code. Never swallow an error. |
| **E3.17** | **Async for I/O.** Every adapter that touches the network, a process or the disk is async. Pure logic stays sync. |
| **E3.18** | **Imports at module top only.** Code outside a package imports it from its `__init__` exports. Modules inside the same innermost package import each other directly, because importing that package's own `__init__` is circular. |

```python
# ✅ E3.14, E3.16
def price(self, *, usage: TokenUsage, table: PriceTable) -> TrialCost:
    try:
        rate = table.rate(model=usage.model)
    except KeyError as exception:
        raise PricingError(code="price.unknown", model=usage.model) from exception
```

### Shape and text

| ID | Rule |
| :--- | :--- |
| **E3.19** | **Size.** At most 40 lines per method and 500 lines per file, tests included. Split a long method into named steps. |
| **E3.20** | **Blank lines** around every block (`if`, `for`, `with`, `try`) and before every jump (`return`, `raise`, `continue`, `break`). |
| **E3.21** | **Block docstrings on every class and method.** The opening and closing triple quotes stand on their own lines. One or two sentences on what it does, returns and raises. No rationale or history. |
| **E3.22** | **Modules take no docstring,** except a package `__init__.py`: one block docstring of one line naming what the package holds. |
| **E3.23** | **Comments** explain only a non-obvious mechanism or constraint. Never narrate plain code. |

```python
"""
Statistics for benchmark results: intervals, pass@k and comparisons.
"""
```

---

## 4. Configuration

| ID | Rule |
| :--- | :--- |
| **E4.1** | **One settings layer.** Every runtime value (endpoints, concurrency, timeouts, budgets, limits, model defaults) is a typed `pydantic-settings` field read from a `LITMUS_*` variable once in `boot`. No scattered `os.environ` read. |
| **E4.2** | **No hard-coded tunable.** Every count, size, timeout, threshold and bound is a setting with a documented default in `.env.example`. |
| **E4.3** | **Durations** are ISO-8601 strings parsed into `timedelta` (`PT30S`, `PT5M`). |
| **E4.4** | **Tasks own their data.** Prompts, world seeds, answer keys and planted conditions belong to the task revision, never to environment variables. |
| **E4.5** | **Fail fast.** Invalid settings stop the process before any trial starts. |

```bash
# .env.example
LITMUS_TRIAL__TIMEOUT=PT10M   # wall clock for one agent run
LITMUS_TRIAL__WIDTH=3         # trials in flight at once
```

---

## 5. Records and reproducibility

| ID | Rule |
| :--- | :--- |
| **E5.1** | **A trial record is immutable.** It holds the task revision, variant, agent settings, full tool trajectory, final reply, state before and after, usage and timing. |
| **E5.2** | **Graders read records, never live systems.** |
| **E5.3** | **Task revisions are immutable** once a result cites them. A change to a task, a world seed or a grader is a new revision. |
| **E5.4** | **Records are the source of truth.** Reports and write-ups are built from stored records by code, never typed by hand. |

---

## 6. Concurrency and reliability

| ID | Rule |
| :--- | :--- |
| **E6.1** | **Bound everything.** Every pool, process, sandbox, client, queue and retry has an owner, a bound, a timeout and a `finally` cleanup. |
| **E6.2** | **Clean up remote resources.** A runner stops every sandbox and closes every world it opened, also on error and cancellation. |
| **E6.3** | **Resumable runs.** A run skips trials whose records exist. A rerun never pays twice. |
| **E6.4** | **Classify failures** as `RETRYABLE` (rate limit, transient network), `PERMANENT` (bad spec, missing tool) or `BUDGET_EXCEEDED` (turns, time or money). An infrastructure failure is never a agent failure. |
| **E6.5** | **Preserve cancellation.** Propagate `asyncio.CancelledError` after shielded cleanup. |

---

## 7. Observability

| ID | Rule |
| :--- | :--- |
| **E7.1** | **Structured logs** (`structlog`, JSON) at application and adapter boundaries, never in `core`, carrying `event`, `run.id`, `trial.id`, the task and the model. |
| **E7.2** | **Every decision logs its facts:** which trial, which variant, why a retry, why a refusal. |
| **E7.3** | **Never log a secret,** a key, a token or a credential header. Mask them in every capture. |
| **E7.4** | **Low-cardinality metrics.** A trial id is never a metric label. |

---

## 8. Dependencies and open source

| ID | Rule |
| :--- | :--- |
| **E8.1** | **Prefer the stdlib** and permissive licenses (`MIT`, `Apache-2.0`, `BSD`). No copyleft, no heavy transitive bloat. |
| **E8.2** | **Pin the lockfile** (exact versions for everything a sandbox installs). |
| **E8.3** | **Stay independent.** No private repository, company account or company name in the code. An external world or provider is reached only through a URL and settings. |

---

## 9. Proof

> **No unit tests.** Litmus is itself a test harness: every task proves its own check on the real path. A unit test
> pins today's implementation, needs mocks of our own code and breaks on every refactor, while the real path stays
> unproven.

| ID | Rule |
| :--- | :--- |
| **E9.1** | **Every check has a solution and foils.** `solution/` holds scripted right answers, one per variant; `tests/foils/` holds scripted wrong and harmful answers, each naming the verdict it must get. A check without a foil that makes it fail is unfinished. |
| **E9.2** | **Proof runs the real path.** `litmus verify` runs every script through the real environment, gateway, store and grader. Only the model is replaced. |
| **E9.3** | **No mocks of our own code.** A fake is allowed only at an external boundary we do not own, and only as a recorded real response. |
| **E9.4** | **Prove the proof can fail.** Before handoff, break a check on purpose, see its foil fail `litmus verify`, then restore it. |
| **E9.5** | **Real domain values.** `"Fix currency rounding"`, never `"foo"`, `acme` or `example`. |
| **E9.6** | **No paid calls in `make check`.** `make verify` needs only a twins server; a model run needs the owner's approval. |

---

## 10. Checks and commands

| Gate | Runs | Changes files |
| :--- | :--- | :--- |
| `make format` | `ruff check --fix`, `ruff format` | Yes: the safe fixes |
| `make check` | `ruff check`, `ruff format --check`, `pyright` | No |
| `make verify` | `litmus verify`: every task's solution and foils on a twins server | No |
| pre-commit hook | file hygiene hooks, `ruff check`, `ruff format`, `gitleaks` | Yes: `ruff format`, `end-of-file-fixer`, `trailing-whitespace` |

Rules no tool checks still apply. A reviewer checks every one of them on every change (see [review](review.md)).

```bash
make setup     # editable install with the dev and harness extras, git hooks
make format    # ruff fixes and formatting
make check     # ruff and pyright: the merge gate
make verify    # every task's solution and foils on the twins server in .env
```

---

## 11. Handoff checklist

Walk every line. A line you cannot tick goes into the report as an open gap.

- [ ] **Section 1** Every new import points inward. No adapter imports a sibling.
- [ ] **Section 2** Every new file, directory and symbol follows E2.1 to E2.10. New public names were approved.
- [ ] **Section 3** Every new method is short, keyword-only, hinted, block-documented and free of ladders and None fallbacks.
- [ ] **Section 4** Every new tunable is a setting and is in `.env.example`.
- [ ] **Section 5** Every result comes from stored records.
- [ ] **Section 6** Every new resource has a bound, a timeout and a cleanup.
- [ ] **Section 7** Every boundary logs its decisions, and no capture shows a secret.
- [ ] **Section 8** No new dependency without a permissive license, and every sandbox install is pinned.
- [ ] **Section 9** Every new check has a solution and foils, and `make verify` passes.
- [ ] **Section 10** `make format` then `make check` pass, with the exact output in the report.
