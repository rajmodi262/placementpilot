# PlacementPilot — n8n Workflow Files

## Overview

Five importable n8n workflow JSON files. Import each via **Import from File** in the n8n UI.

| File | Purpose | Trigger |
|------|---------|---------|
| `00-error-handler.json` | Catches errors from all workflows, logs to file | Error Trigger |
| `01-scout.json` | Analyses a JD and produces structured JSON assessment | Manual Trigger |
| `02-strategist.json` | Verifies skills against résumé via Flowise, then filters | Manual Trigger |
| `03-broadcaster.json` | Sends Telegram approval, logs to Sheets + Gmail draft | Manual Trigger |
| `99-batch-runner.json` | Loops 20 JDs from a Sheet through the agent | Manual Trigger |

---

## Credentials You Must Create in n8n UI

Before executing any workflow, create these credentials in n8n (Settings → Credentials → Add Credential):

### 1. Google Gemini API (**required**)
- **Type:** Google Gemini API
- **Name:** `Gemini Free`
- **API Key:** Your Gemini key from [aistudio.google.com](https://aistudio.google.com)
- **Used by:** 01-scout, 02-strategist, 99-batch-runner

### 2. Telegram API (**required for 03-broadcaster**)
- **Type:** Telegram API
- **Name:** `PlacementPilot Bot`
- **Bot Token:** Get from @BotFather in Telegram → `/newbot`
- **Used by:** 03-broadcaster

### 3. Google Sheets OAuth2 (**optional**)
- **Type:** Google Sheets OAuth2 API
- **Name:** `Google Sheets OAuth`
- **Setup:** Google Cloud Console → APIs & Services → Credentials → OAuth 2.0
- **Used by:** 03-broadcaster, 99-batch-runner
- **Fallback:** If you skip this, the file-write fallback in 03-broadcaster still works

### 4. Gmail OAuth2 (**optional**)
- **Type:** Gmail OAuth2 API
- **Name:** `Gmail OAuth`
- **Setup:** Same Google Cloud Console project as Sheets
- **Used by:** 03-broadcaster
- **Fallback:** Skip Gmail entirely — the Telegram + file-write path is sufficient

---

## Import Order

1. Import `00-error-handler.json` first
2. In each other workflow's **Settings** (gear icon), set **Error Workflow** to `00-error-handler`
3. Import `01-scout.json` — test it alone first (just hit Execute)
4. Import `02-strategist.json` — requires Flowise to be running and configured
5. Import `03-broadcaster.json` — requires Telegram bot token
6. Import `99-batch-runner.json` — requires Google Sheets with JD data

---

## After Importing: Things to Fix

> n8n may show red warnings on some nodes after import. This is normal — the JSON references credential IDs that don't exist in your instance yet.

### For Every Workflow:
1. Open each node with a red warning
2. Click the credential dropdown and select the credential you created
3. Save the workflow

### For 02-strategist specifically:
1. Open the **resume_evidence** tool node
2. Replace the URL with your actual Flowise prediction endpoint:
   ```
   http://flowise:3000/api/v1/prediction/<your-chatflow-id>
   ```
3. If you started Flowise with a separate `docker run` (not via docker-compose), use:
   ```
   http://host.docker.internal:3000/api/v1/prediction/<your-chatflow-id>
   ```

### For 03-broadcaster:
1. Open the **Telegram Approval** node
2. Chat ID is already set to `1194708960` — no change needed unless you switch Telegram accounts

### For 99-batch-runner:
1. Replace `YOUR_INPUT_SHEET_ID` and `YOUR_OUTPUT_SHEET_ID` with your Google Sheet IDs
2. The input sheet should have columns: `jd_id`, `jd_text`

---

## Testing Order

1. **01-scout** → Execute. You should see structured JSON output with company, role, fit_score, etc.
2. **02-strategist** → Execute. Check the execution log — the agent should call `resume_evidence` tool. This is the key screenshot for your bonus marks.
3. **03-broadcaster** → Execute. Your phone should buzz with a Telegram message. Press Approve.
4. **99-batch-runner** → Execute after populating the Google Sheet with 20 JDs.
