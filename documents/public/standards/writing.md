# Writing standard

> **Applies to every document, report and public write-up.** Every rule has an ID (`W2.1`) and is `MUST`. Check every
> rule against the final text, not the draft.

---

## 1. Plain technical English

| ID | Rule |
| :--- | :--- |
| **W1.1** | **Simplified Technical English** (ASD-STE100) for most text: one idea per sentence, about 20 words at most, active voice, present tense. |
| **W1.2** | **Plain verbs:** read, write, open, close, return, refuse, pass, fail. |
| **W1.3** | **Explain a term** where it first appears, or do not use it. |
| **W1.4** | **American spelling.** |
| **W1.5** | **Fill lines** to about 120 characters before wrapping. |

---

## 2. Facts and numbers

| ID | Rule | ✅ Do | ❌ Don't |
| :--- | :--- | :--- | :--- |
| **W2.1** | **Every number has its base.** Rates carry their count and interval. | "3 of 12 (25%, 95% CI 9–53%)" | "25%" |
| **W2.2** | **Every claim comes from a record.** Quote replies word for word. Name the run, the date and the settings. | | |
| **W2.3** | **Say only what ran.** Never a run that did not happen, a model that was not tested or a hoped-for result. | | |
| **W2.4** | **Name the limits.** Small samples, planted conditions and anything the agent could not observe. | | |

---

## 3. Public write-ups

| ID | Rule |
| :--- | :--- |
| **W3.1** | **Open with what we did and what happened,** in numbers. |
| **W3.2** | **One finding per section,** with one concrete example from a trial. |
| **W3.3** | **No internal details:** no private hosts, accounts, keys, internal tools, spend disputes or run bookkeeping. |
| **W3.4** | **Name sources in the sentence** ("the Next.js evals page reports …"), never as vague attribution. |

---

## 4. Patterns to avoid

These patterns make prose read as machine-written. Remove every one in review.

| ID | Pattern | Example to delete |
| :--- | :--- | :--- |
| **W4.1** | One-line verdicts that restate the paragraph | "That's the whole story." |
| **W4.2** | Framing openers | "Here's the thing:", "The worst one:" |
| **W4.3** | Justification asides | "which is what made it practical to …" |
| **W4.4** | Lists of three where two items say the same thing | "fast, quick and efficient" |
| **W4.5** | Bold lead words on every bullet of a prose section | |
| **W4.6** | Rhetorical questions, cute lines, moral closing sections | "So what does this mean for us?" |
| **W4.7** | Em dashes | use a period, a comma or parentheses |

> Reference documents (standards, the technical contract) use IDs, tables and checklists so no rule is missed. Public
> write-ups are prose and follow sections 3 and 4.

---

## 5. Document format

| ID | Rule |
| :--- | :--- |
| **W5.1** | **Headings are numbered** in standards and contracts (`## 3. Python`). A `---` divider separates top-level sections. |
| **W5.2** | **Rules live in tables** with an ID column, one rule per row, so a reader can cite and tick each one. |
| **W5.3** | **Commands, paths, names and examples are code:** inline `` `make check` `` or a fenced block with its language. |
| **W5.4** | **Show a ✅ and a ❌ example** wherever a rule is easy to misread. |
| **W5.5** | **A document that gates work ends with a checklist** that covers every section. |
| **W5.6** | **Every link resolves.** Relative links for repository files. |

---

## 6. Writing checklist

- [ ] **W1** Short active sentences, plain verbs, every term explained where it first appears, American spelling.
- [ ] **W2** Every number has its base, every claim comes from a record, and the limits are named.
- [ ] **W3** A public write-up opens with what happened in numbers and holds no internal detail.
- [ ] **W4** None of the patterns to avoid, and no em dash.
- [ ] **W5** Numbered sections, rules in tables with IDs, code in code formatting, a closing checklist, links that resolve.
