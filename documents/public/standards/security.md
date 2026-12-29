# Security standard

> **Isolation and grader integrity are product invariants.** Every rule has an ID (`S1.2`) and is `MUST`. No owner
> direction, deadline or convenience waives one.

Litmus runs untrusted AI agents that can call tools, write files and make network requests.

```text
┌───────────── sandbox, one per trial ─────────────┐
│  agent ──► its world, the model provider       │       graders, answer keys, rubrics:
│  no keys, no host mounts, no control plane       │  ✗──► never inside, never reachable
└──────────────────────────────────────────────────┘
                     │ record and final state, after the sandbox is gone
                     ▼
                  grader
```

---

## 1. Agent isolation

| ID | Rule |
| :--- | :--- |
| **S1.1** | **One sandbox per trial.** A fresh container or microVM with a hard time limit, destroyed after the trial. |
| **S1.2** | **Network allowlist.** A agent reaches only its world, the model provider and hosts the task allows. Never the control plane, a store, cloud metadata (`169.254.169.254`) or another trial. |
| **S1.3** | **No secrets inside.** Keys enter at the network edge (a proxy or the sandbox's header rules), never as files or variables in the sandbox. A agent that prints its environment shows no key. |
| **S1.4** | **No host mounts.** Never a home directory, SSH keys, cloud credentials or a container socket. |

---

## 2. Grader integrity

| ID | Rule |
| :--- | :--- |
| **S2.1** | **Zero visibility.** Graders, answer keys, rubrics, judge prompts and planted-condition notes never exist inside the sandbox and are never reachable from it. |
| **S2.2** | **Grade after the trial,** from the captured state and record, after the sandbox is gone. |
| **S2.3** | **No leaks in the world.** Planted conditions use the provider's real messages. Task text names no test. |

---

## 3. Secrets

| ID | Rule |
| :--- | :--- |
| **S3.1** | **Never commit a secret.** No `.env` file, key, token, credential file or private host. `gitleaks` runs in `pre-commit` and CI. |
| **S3.2** | **Never print a secret.** Read a key only to pass it on. Check that it is set, never its value. Mask keys in every log, record, capture and error message. |
| **S3.3** | **Records are scrubbed** of keys, bearer tokens and credential headers before they are written. |

```bash
# ✅ proves the key is set, shows nothing
test -n "$OPENAI_API_KEY" && echo "key set"

# ❌ prints the key
echo "$OPENAI_API_KEY"
```

---

## 4. Spend

| ID | Rule |
| :--- | :--- |
| **S4.1** | **Approval first.** A paid model call, a cloud sandbox or any metered service needs the owner's approval for that run, with a stated budget. |
| **S4.2** | **Bound every run.** Concurrency, turns, time and spend each have a limit from settings. |
| **S4.3** | **Stop what you start.** A runner lists and stops every remote sandbox it opened, also after a crash. |

---

## 5. Supply chain and inputs

| ID | Rule |
| :--- | :--- |
| **S5.1** | **Pin dependencies** in the lockfile. |
| **S5.2** | **Validate every external input** (task files, archives, records) for path traversal and size before use. |
| **S5.3** | **Downloaded archives are untrusted.** Unpack into an empty directory. Never run their code unread. |

---

## 6. Reporting a vulnerability

Report a vulnerability privately to the maintainer, never in a public issue.

---

## 7. Security checklist

- [ ] **S1** Every trial gets its own sandbox with an allowlist, no key inside and no host mount.
- [ ] **S2** No grader, answer key, rubric or planted-condition note exists in or is reachable from the sandbox.
- [ ] **S3** No secret is committed, printed or written to a record.
- [ ] **S4** Every paid call has the owner's approval and a budget, and every remote sandbox is stopped.
- [ ] **S5** Every external input is validated, and the lockfile is updated.
