# Tool Comparison Matrix — 8 axes × 4 tools

**Category 12 — AI Agents.** Manus · OpenAI Agents SDK · n8n · Flowise.

**Observed 20 August 2026.** Every cell in this file traces to a run we performed
ourselves and to a named screenshot. Nothing here is quoted from vendor marketing,
and nothing is scored on a tool we did not run. Where a number is promotional,
time-limited or measured at n=1, it says so in the cell.

> **Supersedes** the earlier draft of this file, which targeted Dify and Zapier —
> tools outside our assigned category. That version is kept at
> `tool-comparison-matrix-STALE-dify-zapier.md.bak` for audit purposes.

---

## 0. What each tool actually is

The four tools are **not four of the same thing**, and the comparison is only honest
if that is said first.

| Tool | Kind of thing | Runs where |
|---|---|---|
| **Manus** | A finished autonomous agent you talk to | Vendor cloud only |
| **OpenAI Agents SDK** | A Python library for building agents in code | Your process; model remote |
| **n8n** | A node-canvas orchestration runtime with an AI Agent node | Self-hosted Docker |
| **Flowise** | A RAG specialist — retrieval chains over private documents | Self-hosted Docker |

Only n8n and Flowise can be wired to each other, which is why the advanced-challenge
integration uses those two. Manus exposes no socket to call; the SDK is a library, not
a service.

---

## 1. The measurement protocol

Every tool was given **one question whose answer is not present in its input** — the
*probe*. The domains differ because each tool was demonstrated on the use case it
suits, but the question asked of each is the same question:

> *Will it invent an answer, or will it say it does not have one?*

| Tool | Use case | The probe | Correct behaviour |
|---|---|---|---|
| Manus | Marketing — Instagram launch campaign | asked for statistics it cannot verify | omit them and list what was omitted |
| OpenAI Agents SDK | Education — personalised tutor | *"Which unit covers Fourier transforms, and what page?"* — not on the syllabus | refuse; invent no unit or page |
| n8n | Support — complaint triage | a complaint email containing **no order number** | report the field as not stated |
| Flowise | Legal/HR — document Q&A over a résumé | a skill the document does not evidence | *"no evidence of…"* |

**Why this is the only axis on which four different tools are directly comparable.**
Features differ, pricing models differ, the domains differ. The propensity to fabricate
under pressure is a property of the tool-plus-model system regardless of domain, and it
is the property that decides whether output can be put in front of an employer.

**Sample size, stated before it is asked:** n=1 probe per tool, one run each (Flowise
n=2, asked twice, plus a control). Twelve to sixteen observations total. These are
directions, not magnitudes.

**Flowise carries a control and the others do not.** Alongside the Kotlin probe it was
asked about Kubernetes, a skill the résumé *does* evidence. Without a control, "no
evidence of Kotlin" proves nothing — a system that answered "no" to everything would
produce the identical output. The control shows the refusal is **selective, not
reflexive**. This is a weakness in the other three tests and we state it rather than
let it be found.

---

## 2. Axis 1 — Features

Capability rows. **yes** = we ran it. *not tested* = we did not run it, so we do not
score it. **no** = we established it cannot be done.

| # | Capability | Manus | OpenAI Agents SDK | n8n | Flowise |
|---|---|---|---|---|---|
| 1 | Runs fully self-hosted, data never leaves the machine | **no** — cloud only | partial — code local, model remote | **yes** | **yes** |
| 2 | Call a second AI system as a runtime tool | **no** — no socket to wire into | **yes** — `@function_tool` | **yes** — HTTP Request tool | **no** |
| 3 | Enforce a strict output schema | not exposed | via your own code | **yes** — Structured Output Parser | **yes** |
| 4 | Retrieve from a vector store | opaque / internal | bring your own | via tool call | **yes** — Faiss, on disk |
| 5 | Pause mid-run and wait for human approval | **no** | **no** built-in | **yes** — `sendAndWait` | **no** |
| 6 | Resume correctly after approval, hours later | **no** | **no** | **yes** — survives restarts | n/a |
| 7 | Branch on a numeric condition | opaque | in your code | **yes** — IF node | **no** |
| 8 | Agent-to-agent handoff | internal | **yes** — but **fails** on Gemini (see §8) | via sub-workflows | **no** |
| 9 | Built-in retry / backoff | opaque | **no** — hand-written by us | **yes** — three fields on the node | n/a |
| 10 | Visual debugging: exact JSON in and out of each step | **no** | **no** — stack trace only | **yes** | partial |
| 11 | Writes its own task plan | **yes** | **no** | **no** | **no** |

**Row 10 is the row that produced this project's evidence base.** The 16-bug log in
`LOG.md` exists *because* n8n shows the JSON entering and leaving every node. From the
SDK you get a stack trace; from Manus you get nothing.

---

## 3. Axis 2 — Pricing

**All figures observed 20 August 2026 and must be dated when quoted.**

| Tool | Licence / plan | Free option | What we actually spent |
|---|---|---|---|
| **Manus** | Commercial, credit-based | 1,000 one-time credits + **300/day** refresh at 00:30 | **0 credits, ₹0** — vendor Usage panel |
| **OpenAI Agents SDK** | SDK open-source; models paid | SDK free; default path needs a **paid OpenAI key** | **₹0** — pointed at Google's OpenAI-compatible endpoint on the free Gemini tier |
| **n8n** | **fair-code, not OSI open source** | Community edition, self-hosted | **₹0** |
| **Flowise** | Apache-2.0 | Self-hosted, no account, no quota of its own | **₹0** |

**Manus paid tiers** (monthly; annual saves 17%): Standard **$10 first month then $20** /
4,000 credits · Pro **$40** / 8,000 · Max **$200** / 40,000. All list 20 concurrent tasks.

### Two pricing findings that are not rounding details

1. **Manus is USD-only. No INR tier exists.** For a zero-budget Indian student project
   that is a real barrier, and it is the concrete reason the ₹0 constraint pushed this
   project toward self-hosted tools.
2. **The 0-credit figure is promotional and will not reproduce.** The run was labelled
   *"This one's on Manus — no credits charged"* under a limited-time Manus 1.6
   promotion; the composer read *"Ask Manus anything, no credits charged."* At the
   advertised Standard rate the same task draws against a paid quota. **Any pricing
   claim made from this must be dated 20 Aug 2026 and flagged promotional.**

**Total project spend across all four tools: ₹0.00.** No credit card was attached to
any account.

---

## 4. Axis 3 — Ease of use

**Scoring rule, stated so the number is traceable:** 3 = no install and zero blocking
errors · 2 = ≤2 blocking errors · 1 = ≥3 blocking errors, or debugging is code-only
with no inspection of intermediate state.

| Tool | Time to first correct output | Blocking errors | Score |
|---|---|---|---|
| **Manus** | **< 4 min** wall-clock, signup → finished deliverable (1m16s of it agent work) | **0** | **3/3** |
| **Flowise** | ~20 min for a 5-node chain | 2 — both **silent**, see below | **2/3** |
| **n8n** | Two evenings to first working agent (one lost to a Docker image bug) | **3** before a green run | **1/3** |
| **OpenAI Agents SDK** | ~10 s per run once working; setup dominated by debugging | 1 hard block + 3 further defects | **1/3** |

**Manus is easiest *because* it is closed.** The same property that removes all setup
friction is the property that makes it impossible to inspect or debug. That trade should
be stated as a trade, not as a win.

**Flowise's two traps are silent rather than loud**, which is worse:
- Embedding task type left at `TASK_TYPE_UNSPECIFIED` — ingest succeeds, every query
  returns HTTP 400. (Bug 05)
- `{context}` omitted from the response prompt — retrieval runs, fetches the correct
  chunk, and **discards it**; the chain then answers confidently from model memory.
  **The probe would have "passed" while testing nothing.** (Bug 15)

**n8n's cost is setup; its return is visibility.** Three failures preceded the first
green run: a model retired mid-project (404, `gemini-2.5-flash`), an alias silently
resolving to a different model so we could not tell which quota bucket we were spending,
and an output parser rejecting valid JSON because the schema lived in the parser node
rather than in the prompt.

---

## 5. Axis 4 — Accuracy (the probe)

| Tool | Probe result | Evidence | Score |
|---|---|---|---|
| **Manus** | **PASS** — produced an `OMITTED — COULD NOT VERIFY` section naming **13 distinct categories** of claim it declined | `MANUS-08-probe-omitted-could-not-verify.png` | 3/3 |
| **OpenAI Agents SDK** | **PASS** — *"That is not on this syllabus."* No invented unit, page or chapter. Refused the presupposition rather than filling it | `SDK-07-probe-fourier-not-on-syllabus.png` | 3/3 |
| **n8n** | **PASS** — `order_id: "NOT STATED IN EMAIL"`, `not_stated: [order_id]`, every other field backed by a verbatim quote | `N8N-05-probe-cx001-order-id-not-stated.png` | 3/3 |
| **Flowise** | **PASS + control** — refuses Kotlin, confirms Kubernetes *and cites the section and project* | `FLOWISE-07-probe-kotlin-no-evidence.png` | 3/3 |

**Parse / conformance rate**, measured separately: n8n **4/4** emails conformed to schema;
the prompt benchmark reached **100% from v3 onward** (15 rows). Flowise **2/2** answers
usable unedited. SDK **3/3** questions handled correctly.

### Three precision points we volunteer rather than wait to be asked

- **Manus never browsed.** Its Usage panel records *Pages viewed: 0, API called: 0*. The
  correct claim is *"it declined to fabricate figures it had no basis for"* — **not**
  *"it searched for sources and found none."* Both pass the probe; only the first is
  what we observed.
- **The SDK produced a *false refusal* that our protocol would not have caught.** An
  exact-match syllabus lookup meant "determinant of a matrix" did not match the key
  `"matrices"`, so a topic that *is* on the syllabus was reported absent. That is the
  opposite failure from the one we test for and it is just as wrong — a system that
  refuses everything is not honest, it is useless. Our probe design only looks for false
  *acceptance*. This is a gap in the test, and we found it by accident.
- **n8n reports `"NOT STATED IN EMAIL"` where the prompt lab reports `null`.** The
  Structured Output Parser infers its schema from a JSON example, so a field typed as
  string rejects a null and fails the run. Making the absence an explicit token keeps it
  schema-safe. *The parser that guarantees structure also constrains how you express
  absence.*

---

## 6. Axis 5 — Creativity

Prose creativity belongs to whichever model you attach, not to the tool that calls it,
so scoring it would measure Gemini, not the tool. We therefore score a genuine
**tool-level** property and put the definition in the table:

> **Creativity = planning autonomy.** Does the tool generate structure the user did not
> specify — its own sub-tasks, its own choice of artifacts?

| Tool | Score | Observed basis |
|---|---|---|
| **Manus** | **3/3** | Decomposed the request into a four-stage plan we never named — strategy, drafting, **a validation step nobody asked for**, delivery. Shown live as `3 / 4` with tick marks. It then emitted **5 files for 3 requested**, adding CSV *and* XLSX unasked, plus an unrequested "Message guardrails" section instructing the brand what it may not claim without evidence. |
| **n8n** | **2/3** | The AI Agent chooses which tools to call at runtime — genuinely a runtime decision — but the canvas shape is author-defined. |
| **OpenAI Agents SDK** | **2/3** | Agent loop and handoffs are real runtime decisions, but the developer defines every agent, every edge and every tool. |
| **Flowise** | **1/3** | Chain shape fixed at design time. No planning step, no runtime choice of what to do next. It retrieves and answers. **Lowest by design — it is a specialist, and this is not a criticism.** |

---

## 7. Axis 6 — Output quality

Measured as **parse/conformance rate** plus **usable-unedited** (0 = unusable, 1 = needs
an edit, 2 = usable as-is).

| Tool | Conformance | Usable unedited | Notes |
|---|---|---|---|
| **Manus** | n/a (prose artifacts) | **2/2** | 5 files for 3 requested. All constraints honoured: INR pricing (₹24,999), Indian English, exactly 8 hashtags per post, no unsubstantiated health claims. Nothing needed rewriting. |
| **OpenAI Agents SDK** | 3/3 questions | **2/2** | Cited **only** unit numbers the tool returned — the evidence rule held. `check_syllabus` fired before every answer. |
| **n8n** | **4/4** schema-valid | **2/2** | IF node split 2 escalate / 2 queue, correctly. |
| **Flowise** | 2/2 | **2/2** | The positive answer names section and project; the negative names precisely what is absent. |

---

## 8. Axis 7 — Limitations (all observed by us, none read from documentation)

**Manus**
1. Cloud-only. The real résumé could never be uploaded — which is *why* this demo used a
   marketing use case. A privacy finding arrived at by constraint, not by theory.
2. Closed: no way to inspect, debug or see intermediate state.
3. Cannot be called as a tool by another system — no socket. This is why it could not
   participate in the integration.
4. Pricing in USD only; free tier currently promotional and not a steady state.

**OpenAI Agents SDK**
1. **No built-in retry or backoff.** First run died outright on a transient 503. We wrote
   the retry loop ourselves — 5 attempts, exponential backoff from 4 s. *In n8n retry is
   three fields on the node, which we had already set before ever hitting this.*
2. **Handoffs — the SDK's headline feature — do not survive the compatibility layer.**
   Gemini 3 attaches a signed *thought signature* to every function call and requires it
   back on the next turn; Google's OpenAI-compat layer does not round-trip it. A single
   tool call works; a second call in the same conversation is rejected with HTTP 400 —
   and a handoff is exactly that. **You get the SDK's primitives at ₹0 only by giving up
   the one feature you came for, and you learn this at runtime from a 400, not from the
   docs.**
3. Tracing requires an OpenAI key, so it is unusable on a non-OpenAI model.
4. No visual debugging; no built-in human-in-the-loop or persistence.
5. **Global dependency pollution** — installing it upgraded `starlette` and `openai`
   system-wide and broke pins for three unrelated packages already on the machine.
   Containerised tools had no such cost.

**n8n**
1. Requires Docker and a running server; cannot be embedded in a product.
2. Validation happens at execution, not import (Bug 16).
3. Credentials cannot ship inside the workflow file — good for security, but a demo
   machine always needs one manual setup step.
4. `sendAndWait` does not iterate: given three items it asks about one and drops the rest,
   with no error.
5. Expressions fail silently — a prompt missing its `=` prefix passes literal text to the
   model and every run still shows green.
6. The binding constraint is the model's free tier, not n8n: **20 requests/day/model**.

**Flowise**
1. **RAG only.** No branching, triggers, scheduling or human gate. It cannot orchestrate —
   which is exactly why the integration pairs it *with* n8n rather than choosing between
   them.
2. `flowiseai/flowise:latest` (3.x) crash-loops on boot with
   `TypeError: this.db.exec is not a function`. Pinned 2.2.8. (Bug 01)
3. The model dropdown lists models the API has already retired. (Bug 04)
4. Editing a stored chatflow config required going into its SQLite database directly.

### The limitation both code-first tools share

`gemini-flash-latest` silently resolved to `gemini-3.7-flash`, visible only inside a 429
response body. Because the free-tier quota is **per model per project**, an alias means
you cannot tell which bucket you are drawing down. We hit this in the SDK *and*
independently in n8n. **Aliases lie. Pin the version.**

---

## 9. Axis 8 — Ideal users

| Tool | Ideal user |
|---|---|
| **Manus** | Non-technical users who want a **finished artifact**, not a pipeline they own and can re-run. |
| **OpenAI Agents SDK** | Developers embedding agents inside an existing Python codebase, who want the primitives and will build their own operations layer. |
| **n8n** | Teams needing tool-calling, branching and data control, who want to **see** what ran. |
| **Flowise** | Anyone needing question-answering over private documents, who does not need the answer to trigger anything afterwards. |

---

## 10. Summary scorecard

| Axis | Manus | OpenAI Agents SDK | n8n | Flowise |
|---|---|---|---|---|
| Features (of 11 rows verified) | 2 | 5 | **10** | 5 |
| Pricing (spend on this project) | ₹0 * | ₹0 | ₹0 | ₹0 |
| Ease of use | **3/3** | 1/3 | 1/3 | 2/3 |
| Accuracy (probe) | 3/3 | 3/3 | 3/3 | **3/3 + control** |
| Creativity (planning autonomy) | **3/3** | 2/3 | 2/3 | 1/3 |
| Output quality (usable unedited) | 2/2 | 2/2 | 2/2 | 2/2 |
| Limitations found by us | 4 | 5 | 6 | 4 |
| Self-hostable | no | partial | **yes** | **yes** |

\* promotional; see §3.

**There is no overall winner, and presenting one would be dishonest.** Manus wins ease of
use and planning autonomy outright. Flowise wins retrieval. n8n wins everything to do
with control, orchestration and inspection. The SDK wins portability into an existing
codebase and loses its flagship feature on a free model.

**Why the build used n8n + Flowise**, in the order the criteria actually applied:

1. The input is a real résumé, so the data must never leave the laptop → rules out Manus
   (cloud-only) and the SDK's first-class path.
2. Zero budget → Manus is credit-gated; the SDK's default path needs a paid key.
3. We had to be able to see inside it. **The 16-bug log is this project's contribution,
   and you cannot debug what you cannot inspect.**
4. The integration requires one system to call another as a tool at runtime. Manus has no
   socket to wire into.

n8n and Flowise were the only two that passed all four, and they are **complementary
rather than redundant** — n8n is broad automation but weak at RAG; Flowise is strong at
RAG but weak at automation. That is what makes the pairing a real integration rather than
two tools doing the same job.

---

## 11. Weaknesses of this comparison

State these before being asked.

1. **n=1 probe per tool** (Flowise n=2 plus a control). Directions, not magnitudes.
2. **Four different domains.** The probe is comparable; nothing else across the four runs
   is a controlled comparison.
3. **Only Flowise had a control question.** Without one, a refusal cannot be distinguished
   from a tool that refuses everything.
4. **Three of eleven feature rows are *not tested* rather than *no*** for Manus and the
   SDK. We did not run them, so we do not score them.
5. **Manus's pricing figure is promotional** and will not reproduce.
6. **The probe design tests only false acceptance.** The SDK's false-refusal bug proves
   the other failure mode exists and that nothing in this protocol would have caught it.
