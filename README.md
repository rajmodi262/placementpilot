<h1 align="center">PlacementPilot</h1>
<p align="center"><b>Reads placement job descriptions, checks them against your resume, and asks you before it does anything.</b></p>
<p align="center">
<img alt="n8n" src="https://img.shields.io/badge/n8n-orchestrator-EA4B71?logo=n8n&logoColor=white">
<img alt="Flowise" src="https://img.shields.io/badge/Flowise-RAG-4B32C3">
<img alt="Gemini" src="https://img.shields.io/badge/Google-Gemini-4285F4?logo=google&logoColor=white">
<img alt="Telegram" src="https://img.shields.io/badge/Telegram-approval-26A5E4?logo=telegram&logoColor=white">
</p>

![The n8n workflow](screenshots/BONUS-02-setup-canvas-full-workflow.png)


> A multi-agent AI workflow that reads campus placement job descriptions, scores how well they fit your profile, drafts tailored application bullets, and asks you on Telegram to approve before anything is sent.

Built with **n8n** (orchestrator), **Flowise** (RAG over résumé), **Google Gemini** (LLM), and **Telegram** (human-in-the-loop).

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     n8n (port 5678)                      │
│                                                          │
│  ┌─────────┐   ┌────────────┐   ┌──────────────┐       │
│  │  Scout   │──▶│ Strategist │──▶│ Broadcaster  │       │
│  │  Agent   │   │   Agent    │   │    Agent     │       │
│  └─────────┘   └─────┬──────┘   └──────┬───────┘       │
│                       │                  │               │
│                       ▼                  ▼               │
│              ┌────────────────┐  ┌─────────────┐        │
│              │ HTTP Tool Call │  │  Telegram    │        │
│              │ to Flowise     │  │  Approval    │        │
│              └───────┬────────┘  └──────┬──────┘        │
│                      │                  │                │
└──────────────────────┼──────────────────┼────────────────┘
                       │                  │
                       ▼                  ▼
              ┌────────────────┐   ┌───────────┐
              │ Flowise (3000) │   │ Your Phone│
              │ RAG over CV    │   └───────────┘
              └────────────────┘
```

---

## It says no when the proof is missing

| No evidence for Kotlin | Evidence found for Kubernetes |
|---|---|
| ![No evidence](screenshots/BONUS-06-probe-kotlin-no-evidence.png) | ![Evidence found](screenshots/BONUS-07-output-kubernetes-yes-with-evidence.png) |

## Data passed between the agents

```mermaid
erDiagram
  JOB_DESCRIPTION ||--|| TRIAGE : "read by Scout"
  TRIAGE ||--o| STRATEGY : "if eligible"
  STRATEGY ||--|{ EVIDENCE : "checked in Flowise"
  STRATEGY ||--|| APPROVAL : "sent on Telegram"
  APPROVAL ||--o| GMAIL_DRAFT : "only if approved"
  TRIAGE { bool eligible
    int score
    date deadline }
  EVIDENCE { string skill
    string answer "yes or no evidence" }
  APPROVAL { string choice "Skip or Draft this" }
```

It only ever creates a **draft**. Nothing is sent.

## Benchmark charts

| Cost against accuracy | Tokens used |
|---|---|
| ![Cost](benchmark/chart_cost_vs_accuracy.png) | ![Tokens](benchmark/chart_token_waterfall.png) |

## Quick Start Checklist

Follow these steps in order. Steps marked **[MANUAL]** require clicking in a browser or app — they can't be automated.

### Phase 0 — Prerequisites

- [ ] Install **Docker Desktop** and verify: `docker --version`
- [ ] Install **VS Code** or your preferred editor
- [ ] Install **Telegram** on phone and desktop
- [ ] **[MANUAL]** Get a Gemini API key from [aistudio.google.com](https://aistudio.google.com)

### Phase 1 — Infrastructure

- [ ] Copy `infra/.env.example` to `infra/.env` and fill in your values
- [ ] Run `docker compose up -d` from the `infra/` directory
- [ ] Open http://localhost:5678 — verify n8n is running
- [ ] **[MANUAL]** Create an n8n owner account (email + password)
- [ ] Open http://localhost:3000 — verify Flowise is running
- [ ] 📸 Screenshot both tabs side-by-side

### Phase 2 — Flowise RAG Setup

- [ ] **[MANUAL]** Follow `flowise/FLOWISE-SETUP.md` step by step
- [ ] **[MANUAL]** Upload your résumé PDF to Flowise
- [ ] **[MANUAL]** Click Upsert to index your résumé
- [ ] Test the chatbot: ask "Does this candidate have Python experience?"
- [ ] Copy the Flowise API endpoint URL

### Phase 3 — n8n Workflows

- [ ] **[MANUAL]** In n8n, go to Settings → Credentials → Create:
  - `Gemini Free` (Google Gemini API, paste your key)
  - `PlacementPilot Bot` (Telegram API, paste bot token)
  - `Google Sheets OAuth` (optional)
  - `Gmail OAuth` (optional)
- [ ] **[MANUAL]** Import `workflows/00-error-handler.json` via Import from File
- [ ] **[MANUAL]** Import `workflows/01-scout.json`
- [ ] Fix credential references (click each red node → select credential from dropdown)
- [ ] Execute `01-scout` — verify structured JSON output
- [ ] 📸 Screenshot the output
- [ ] **[MANUAL]** Import `workflows/02-strategist.json`
- [ ] **[MANUAL]** Update the `resume_evidence` tool URL to your Flowise endpoint
- [ ] Execute `02-strategist` — verify the agent calls the Flowise tool
- [ ] 📸 Screenshot the execution log showing the tool call
- [ ] **[MANUAL]** Import `workflows/03-broadcaster.json`
- [ ] **[MANUAL]** Update `YOUR_CHAT_ID` in the Telegram node
- [ ] Execute `03-broadcaster` — your phone should buzz
- [ ] **[MANUAL]** Press Approve on Telegram
- [ ] 📸 Screenshot / record the approval flow

### Phase 4 — Telegram Bot Setup

- [ ] **[MANUAL]** Open Telegram → message @BotFather → `/newbot`
- [ ] **[MANUAL]** Save the bot token to `keys.txt`
- [ ] **[MANUAL]** Message your bot "hi" so it can reply to you
- [ ] **[MANUAL]** Get your chat ID from `https://api.telegram.org/bot<TOKEN>/getUpdates`

### Phase 5 — Benchmark

- [ ] Install Python dependencies: `pip install -r benchmark/requirements.txt`
- [ ] Set `GEMINI_API_KEY` environment variable
- [ ] Run benchmark: `python benchmark/run_benchmark.py`
- [ ] Generate charts: `python benchmark/make_charts.py`
- [ ] Review `benchmark/results.csv` and chart PNGs

### Phase 6 — Google OAuth (Optional)

- [ ] **[MANUAL]** Go to Google Cloud Console → APIs & Services → Credentials
- [ ] **[MANUAL]** Create OAuth 2.0 Client ID (Desktop application)
- [ ] **[MANUAL]** Enable Google Sheets API and Gmail API
- [ ] **[MANUAL]** In n8n, create Google Sheets and Gmail credentials
- [ ] **[MANUAL]** Import `workflows/99-batch-runner.json` and configure Sheet IDs

---

## Project Structure

```
PlacementPilot/
├── .gitignore
├── .env.example
├── README.md               ← you are here
├── infra/
│   ├── docker-compose.yml  ← runs n8n + Flowise
│   ├── .env.example        ← environment variables template
│   └── SETUP.md            ← infrastructure setup guide
├── workflows/
│   ├── README.md           ← credential setup + import guide
│   ├── 00-error-handler.json
│   ├── 01-scout.json
│   ├── 02-strategist.json
│   ├── 03-broadcaster.json
│   └── 99-batch-runner.json
├── prompts/
│   ├── README.md           ← technique comparison table
│   ├── v1.txt … v5.txt     ← progressive prompt versions
├── flowise/
│   └── FLOWISE-SETUP.md    ← click-by-click RAG setup
├── benchmark/
│   ├── requirements.txt
│   ├── sample-jds/         ← 20 synthetic JDs (jd-synthetic-01 … -20)
│   ├── run_benchmark.py    ← 20 JDs × 5 prompt versions via Gemini API
│   ├── run_bias_audit.py   ← ethics experiment (tasks 3.13–3.14)
│   └── make_charts.py      ← generates PNG visualizations
├── evidence/               ← experiment results and templates
│   ├── orchestration-comparison.md   ← Experiment B template [MANUAL]
│   ├── tool-comparison-matrix.md     ← Experiment C template [MANUAL]
│   └── bias-audit-summary.md         ← generated by run_bias_audit.py
├── screenshots/            ← every screenshot for the report
└── data/                   ← put your real JDs here
```

---

## Two things to know about the results

1. **The 20 JDs in `benchmark/sample-jds/` are synthetic** — invented for
   testing, not collected from real postings. Dropping 20 real JDs into the same
   folder and re-running `run_benchmark.py` is a single command.
2. **The Gemini free tier allows 20 requests per day, per model, per project** —
   not merely 15 per minute. A 100-call benchmark exhausts one model's daily
   budget immediately. The benchmark therefore runs on `gemini-2.5-flash-lite`.
   All prompt versions use the same model, so the v1→v5 comparison holds, but the
   absolute numbers are model-specific.

---

## Key Academic Point

> **n8n ORCHESTRATES another AI system rather than chaining to it.**

In `02-strategist`, the AI Agent has a tool called `resume_evidence` that POSTs to the Flowise RAG endpoint. The agent **decides at runtime** whether to call this tool — it's not a hardcoded chain. This is agentic orchestration: one AI system autonomously invoking another based on the task at hand.

---

## What's Free

| Tool | Tier | Limit |
|------|------|-------|
| n8n Community Edition | Self-hosted (Docker) | Unlimited |
| Flowise | Self-hosted (Docker) | Unlimited |
| Google Gemini | Free tier | 15 RPM, 1M TPM |
| Telegram Bot API | Free | Unlimited |
| Google Sheets/Gmail | Free (with OAuth) | Standard quotas |

---

## Security Notes

- ⚠️ Never commit `.env` or `keys.txt` to Git
- ⚠️ Blur API keys in all screenshots
- ⚠️ Rotate all keys after the presentation
- ⚠️ `keys.txt` is for local reference only — delete after project submission
