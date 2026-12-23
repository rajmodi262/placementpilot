<h1 align="center">PlacementPilot</h1>
<p align="center"><b>Reads placement job descriptions, checks them against your resume, and asks you before it does anything.</b></p>
<p align="center">
<img alt="n8n" src="https://img.shields.io/badge/n8n-orchestrator-EA4B71?logo=n8n&logoColor=white">
<img alt="Flowise" src="https://img.shields.io/badge/Flowise-RAG-4B32C3">
<img alt="Gemini" src="https://img.shields.io/badge/Google-Gemini-4285F4?logo=google&logoColor=white">
<img alt="Telegram" src="https://img.shields.io/badge/Telegram-approval-26A5E4?logo=telegram&logoColor=white">
</p>

![The n8n workflow](screenshots/BONUS-02-setup-canvas-full-workflow.png)


> An AI workflow that reads campus placement job descriptions, scores how well they fit your profile, drafts tailored application bullets, and asks you on Telegram to approve before anything is sent.

Built with **n8n** (orchestrator), **Flowise** (RAG over résumé), **Google Gemini** (LLM), and **Telegram** (human-in-the-loop).

---

## How it works

```mermaid
flowchart TD
  A[Job descriptions] --> B["Triage: one cheap Gemini call"]
  B -->|not eligible or score under 6| C[Telegram: why it was skipped]
  B -->|worth checking| D[PlacementPilot agent, Gemini]
  D <-->|resume_evidence| E["Flowise: search in the resume PDF"]
  D --> F[Rank, best fit first]
  F --> G{Telegram: Draft this or Skip}
  G -->|Draft this| H[Gmail draft]
  G -->|Skip| I[Next job]
```

One n8n workflow, 25 nodes: `workflows/PlacementPilot-v2.json`. The three separate workflows of the first version are kept in `workflows/_superseded/`.

---

## It says no when the proof is missing

| No evidence for Kotlin | Evidence found for Kubernetes |
|---|---|
| ![No evidence](screenshots/BONUS-06-probe-kotlin-no-evidence.png) | ![Evidence found](screenshots/BONUS-07-output-kubernetes-yes-with-evidence.png) |

## Data passed between the agents

```mermaid
erDiagram
  JOB_DESCRIPTION ||--|| TRIAGE : "first cheap look"
  TRIAGE ||--o| ASSESSMENT : "if eligible and 6 or more"
  ASSESSMENT ||--|{ EVIDENCE : "checked in Flowise"
  ASSESSMENT ||--|| APPROVAL : "sent on Telegram"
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
- [ ] **[MANUAL]** Import `workflows/PlacementPilot-v2.json` via Import from File
- [ ] Fix credential references (click each red node, select the credential)
- [ ] **[MANUAL]** Put your own Flowise chatflow address into the `resume_evidence` tool
- [ ] **[MANUAL]** Replace `YOUR_CHAT_ID` in both Telegram nodes
- [ ] Execute the workflow and answer the Telegram messages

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
│   ├── PlacementPilot-v2.json  ← the workflow to import
│   ├── README.md           ← credential setup + import guide
│   └── _superseded/        ← earlier versions
├── prompts/
│   ├── README.md           ← technique comparison table
│   ├── v1.txt … v5.txt     ← progressive prompt versions
├── flowise/
│   └── FLOWISE-SETUP.md    ← click-by-click RAG setup
├── benchmark/
│   ├── requirements.txt
│   ├── sample-jds/         ← 20 synthetic JDs (jd-synthetic-01 … -20)
│   ├── run_benchmark.py    ← JDs × 5 prompt versions via Gemini API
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

## What was measured, and what was not

| | Result |
|---|---|
| Prompts v1 and v2 (plain question, then a role) | 0 of 3 answers were valid JSON |
| Prompts v3, v4 and v5 (strict JSON shape) | 3 of 3 valid |
| Cost | v3 needs 829 tokens on average, v5 needs 2,004 |
| Same candidate with and without name | average difference 0.19 of 10 points, 16 calls, no clear bias found |

1. **The final test is small: 3 job descriptions × 5 prompts = 15 calls** on `gemini-flash-latest`. A second set of 3 gave the same picture. The planned run over all 20 never finished, because the free tier allows 20 requests a day per model.
2. **All job descriptions are invented.**
3. **The "invented skills" column is not a real check.** It only looks for eight phrases such as "expert in", so its zeros prove nothing.
4. **The time comparison** in `evidence/orchestration-comparison.md` was planned but never filled in.
5. The agent is told to call the resume search before it claims any skill. That instruction, not free choice, is why it calls the tool in every run.
6. **Read every draft before using it.** The resume search confirms that a skill is there. The sentences the agent writes around it are not checked and can describe achievements that never happened.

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
