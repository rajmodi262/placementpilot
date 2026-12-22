# PlacementPilot — Flowise RAG Setup Guide

> **What this does:** You'll build a chatbot that can answer questions about YOUR résumé using Retrieval-Augmented Generation (RAG). n8n will call this chatbot automatically to verify skill claims.

---

## Prerequisites

- Flowise is running at `http://localhost:3000` (started via `docker compose up -d`)
- Your résumé as a **PDF file** (not Word, not image)
- Your Google Gemini API key

---

## Step-by-Step Setup

### Step 1 — Open Flowise

1. Go to `http://localhost:3000` in your browser
2. You should see the Flowise dashboard with a sidebar

> 📸 **Screenshot:** The empty Flowise dashboard → `screenshots/flowise-01-dashboard.png`

---

### Step 2 — Create a New Chatflow

1. Click **Chatflows** in the left sidebar
2. Click **+ Add New** (top right)
3. You'll see an empty canvas — similar to n8n but different nodes

> 📸 **Screenshot:** The empty chatflow canvas → `screenshots/flowise-02-empty-canvas.png`

---

### Step 3 — Add the Conversational Retrieval QA Chain

1. Click **+** or drag from the left panel
2. Search for **Conversational Retrieval QA Chain**
3. Drag it onto the canvas
4. This is the "brain" — it takes a question, searches your documents, and generates an answer

> 📸 **Screenshot:** The chain node on canvas → `screenshots/flowise-03-qa-chain.png`

---

### Step 4 — Add the Chat Model (Google Gemini)

1. Search for **ChatGoogleGenerativeAI**
2. Drag it onto the canvas
3. Connect it to the **Language Model** input of the QA Chain
4. Configure it:
   - **Model Name:** select **`gemini-3-flash-preview`** from the dropdown
   - **Google API Key:** Click **Create New** → paste your Gemini API key → **Save**
   - **Temperature:** `0.2` (for consistent, factual answers)

> ⚠️ **Model choice matters because of quota.** The free tier allows **20 requests
> per day, per model, per project** — and that budget is separate for each model
> name. `gemini-2.0-flash` and `gemini-2.5-flash` were both exhausted by the
> benchmark run on 2026-08-10. If you pick an exhausted model here, every chat
> test returns HTTP 429 and it looks like the chatflow is broken.
>
> If you get a 429, you are not misconfigured — you are out of quota. Either
> switch the Model Name to another one, or wait for the daily reset
> (midnight US Pacific ≈ 12:30 PM IST).
>
> **Model status on this project's key, verified 2026-08-10 01:25 IST.** Because
> the daily allowance is per model *name*, switching names buys a fresh 20 calls:
>
> | Dropdown option | Status |
> |---|---|
> | `gemini-3-flash-preview` | ✅ works, untouched quota — **use this** |
> | `gemini-3.1-flash-lite-preview` | ✅ works — backup |
> | `gemini-flash-latest` | ✅ works, nearly spent |
> | `gemini-2.5-flash`, `gemini-2.5-flash-lite` | ❌ 429, spent by the benchmark and bias audit |
> | `gemini-2.0-flash`, `gemini-2.0-flash-lite` | ❌ 429 |
> | `gemini-1.5-flash`, `gemini-1.5-pro` | ❌ **404 — retired by Google.** Still listed in Flowise 2.2.8's dropdown, but dead. Selecting one of these produces a confusing "model not found" rather than a quota error. |
>
> The Model Name field is an editable combobox — you can type a name that is not
> in the list, which is how you reach newer models than Flowise 2.2.8 knows about.

> 📸 **Screenshot:** Gemini model connected to QA chain → `screenshots/flowise-04-gemini-model.png`

---

### Step 5 — Add the Vector Store (In-Memory)

1. Search for **In-Memory Vector Store**
2. Drag it onto the canvas
3. Connect it to the **Vector Store Retriever** input of the QA Chain

> This stores your résumé as searchable embeddings. "In-Memory" means it resets when Flowise restarts, but that's fine for this project — you'll re-upsert if needed.

> 📸 **Screenshot:** Vector store connected → `screenshots/flowise-05-vector-store.png`

---

## Step 5b — Make the index survive restarts (do this)

The In-Memory Vector Store in Step 5 keeps everything in RAM. **Every Flowise
restart empties it**, and the failure is silent: retrieval returns nothing, the
chatflow answers "I don't know", and the n8n agent then honestly refuses to claim
any skill — producing fit scores of 1/10 with no error anywhere.

Swap it for **Faiss**, which writes the index to disk.

### The swap

1. Open the `resume-rag` chatflow
2. Click the **In-Memory Vector Store** node and press **Delete**
3. Click **+** → search `Faiss` → drag the **Faiss** node onto the canvas
4. Reconnect three things:
   - **Pdf File** output → Faiss **Document**
   - **GoogleGenerativeAI Embeddings** output → Faiss **Embeddings**
   - Faiss output (**Faiss Retriever**) → the QA Chain's **Vector Store Retriever**
5. In the Faiss node set **Base Path to load/save index** to exactly:

```
/root/.flowise/faiss-resume
```

6. **Save** the chatflow (floppy icon)
7. Click the **green database icon → Upsert**
8. Ask a test question and confirm it answers from the résumé

> The directory already exists and is writable — it sits on the `flowise_data`
> named volume, which is what makes it survive `docker compose down` and restarts.

### Prove it persists

After upserting, check the index actually landed on disk:

```bash
docker exec placementpilot-flowise ls -la /root/.flowise/faiss-resume
```

You should see `faiss.index` and `docstore.json`. Then restart Flowise and ask
the question again — it should still answer, with no re-upsert:

```bash
docker restart placementpilot-flowise
```

**That test is worth doing once.** It converts "we think it persists" into
"we restarted it and it still worked", which is the difference between a claim
and a demonstration.

### Why not just remember to upsert?

Because the failure is invisible. Nothing goes red, and the only symptom is that
every candidate suddenly looks unqualified. On demo day you would not spot it
until the scores came back wrong in front of the panel.


---

### Step 6 — Add Embeddings (Google Generative AI)

1. Search for **Google Generative AI Embeddings**
2. Drag it onto the canvas
3. Connect it to the **Embeddings** input of the In-Memory Vector Store
4. Configure it:
   - **Model Name:** type **`gemini-embedding-001`** manually
   - **Google API Key:** Select the same credential you created in Step 4

   - **Task Type:** change it to **`RETRIEVAL_DOCUMENT`**

> ⚠️ **Task Type must NOT be left as `TASK_TYPE_UNSPECIFIED`.** `gemini-embedding-001`
> rejects it with:
>
> ```
> [400 Bad Request] TASK_TYPE_UNSPECIFIED cannot be parsed as a valid
> embedding task type.
> ```
>
> The trap is that **Upsert still succeeds** — the indexing path supplies its own
> task type — so the flow looks correctly built. The failure only appears later,
> at the first chat question, which makes it look like the chat model or the
> vector store is at fault. It isn't.
>
> The **API** accepts: `CLASSIFICATION`, `CLUSTERING`, `CODE_RETRIEVAL_QUERY`,
> `DEFAULT`, `FACT_VERIFICATION`, `QUESTION_ANSWERING`, `RETRIEVAL_DOCUMENT`,
> `RETRIEVAL_QUERY`, `SEMANTIC_SIMILARITY`.
>
> But **Flowise 2.2.8's dropdown only offers six**: `TASK_TYPE_UNSPECIFIED`,
> `RETRIEVAL_QUERY`, `RETRIEVAL_DOCUMENT`, `SEMANTIC_SIMILARITY`,
> `CLASSIFICATION`, `CLUSTERING`. `DEFAULT` is **not** among them, so do not go
> looking for it.
>
> Use **`RETRIEVAL_DOCUMENT`**. This single node embeds **both** the résumé and
> the incoming questions, so the value must suit both. The textbook split would
> be `RETRIEVAL_DOCUMENT` for documents and `RETRIEVAL_QUERY` for queries, but
> Flowise exposes only one setting — and consistency matters more than precision
> here. Document and query vectors must live in the same space or retrieval
> silently returns irrelevant chunks instead of erroring.
>
> **After changing Task Type, Save and re-run Upsert** so the résumé is
> re-embedded with the same setting the queries will use.

> ⚠️ **Do not accept the default model name.** Flowise 2.2.8 ships defaults of
> `embedding-001` / `text-embedding-004`. Google has **retired both** — they now
> return HTTP 404. If you leave the default, Upsert in Step 8 fails with an
> unhelpful error and it looks like your PDF or API key is broken. It isn't.
> Verified working as of 2026-08-10: `gemini-embedding-001`.

> 📸 **Screenshot:** Embeddings connected → `screenshots/flowise-06-embeddings.png`

---

### Step 7 — Add the Document Loader (PDF)

1. Search for **PDF File**
2. Drag it onto the canvas
3. Connect it to the **Document** input of the In-Memory Vector Store
4. Click on the PDF File node
5. Click **Upload File** → select your résumé PDF
6. **Text Splitter** (optional but recommended):
   - Search for **Recursive Character Text Splitter**
   - Connect it to the **Text Splitter** input of the PDF File node
   - Chunk Size: `1000`, Chunk Overlap: `200`

> 📸 **Screenshot:** PDF loader with your file uploaded → `screenshots/flowise-07-pdf-loader.png`

---

### Step 8 — Upsert (Index Your Résumé)

1. Click the **database icon** (🗄️) in the top toolbar — it says "Upsert"
2. Click **Upsert** in the dialog
3. Wait for the green success message
4. This converts your résumé into searchable vectors

> 📸 **Screenshot:** Successful upsert message → `screenshots/flowise-08-upsert-success.png`

---

### Step 9 — Test the Chatbot

1. Click the **chat icon** (💬) in the bottom right
2. Ask a question the résumé **can** answer:
   **"Does this candidate have Kubernetes experience?"**
   → Expect **yes**, citing the Verita project / DevOps skills. This proves
   retrieval is working.
3. Now ask one the résumé **cannot** answer:
   **"Does the candidate have Kotlin or Android development experience?"**
   → Expect **no**. Raj's résumé lists Java, Python, C++, JS/TS — no Kotlin, no
   Android.

> 🎯 **Step 3 is the screenshot that matters.** A "yes" only proves the retrieval
> plumbing works. The **"no"** proves the system refuses to invent a skill — which
> is the entire ethical claim of this project, and the thing an examiner will
> push on. Capture both, side by side.
>
> Other honest "no" questions for this résumé: Swift/iOS, Go, Rust, .NET/C#,
> Salesforce, Terraform, Power BI/Tableau.

> 📸 **Screenshot:** Chat window with a question and answer → `screenshots/flowise-09-chat-test.png`

---

### Step 10 — Get the API Endpoint URL

1. Click the **`</>`** icon in the top right of the chatflow
2. You'll see the API endpoint URL. It looks like:
   ```
   http://localhost:3000/api/v1/prediction/abc123-def456-ghi789
   ```
3. **Copy this URL** — you need it for n8n
4. Save it in your `keys.txt`

> 📸 **Screenshot:** The API endpoint dialog → `screenshots/flowise-10-api-endpoint.png`

---

### Step 11 — Save the Chatflow

1. Click **Save** (top right)
2. Name it: **PlacementPilot Resume RAG**

> 📸 **Screenshot:** The complete chatflow with all nodes connected → `screenshots/flowise-11-complete-flow.png`

---

## Connecting to n8n

Now go to n8n and update `02-strategist`:

1. Open the **resume_evidence** tool node
2. Replace the URL with your Flowise endpoint, **but change the hostname**:
   - If using Docker Compose: `http://flowise:3000/api/v1/prediction/<your-id>`
   - If using separate Docker runs: `http://host.docker.internal:3000/api/v1/prediction/<your-id>`
3. Test by executing the strategist workflow and checking the execution log for tool calls

---

## The Complete Node Layout

Your finished chatflow should look like this (left to right):

```
[PDF File] ──→ [Recursive Text Splitter] ──→ [In-Memory Vector Store]
                                                        │
[Google GenAI Embeddings] ──────────────────────────────┘
                                                        │
                                    [Conversational Retrieval QA Chain]
                                                        │
[ChatGoogleGenerativeAI] ──────────────────────────────┘
```

---

## Screenshot Checklist for Report

| # | What to capture | Filename |
|---|-----------------|----------|
| 1 | Empty Flowise dashboard | `flowise-01-dashboard.png` |
| 2 | Empty chatflow canvas | `flowise-02-empty-canvas.png` |
| 3 | QA Chain node added | `flowise-03-qa-chain.png` |
| 4 | Gemini model connected | `flowise-04-gemini-model.png` |
| 5 | Vector store connected | `flowise-05-vector-store.png` |
| 6 | Embeddings connected | `flowise-06-embeddings.png` |
| 7 | PDF uploaded | `flowise-07-pdf-loader.png` |
| 8 | Upsert success | `flowise-08-upsert-success.png` |
| 9 | Chat test with answer | `flowise-09-chat-test.png` |
| 10 | API endpoint URL | `flowise-10-api-endpoint.png` |
| 11 | Complete chatflow | `flowise-11-complete-flow.png` |

---

## Troubleshooting

### "Error: Cannot read property 'embeddings'" 
→ You forgot to click Upsert. Click the database icon and upsert again.

### "Error: Google API key not valid"
→ Check the API key in the ChatGoogleGenerativeAI node. Copy-paste it fresh from aistudio.google.com.

### Chat returns generic answers, not from your résumé
→ The upsert may have failed silently. Re-upload the PDF and upsert again. Check that the PDF has selectable text (not a scanned image).

### Flowise crashed after restart, chat doesn't work
→ In-Memory Vector Store is ephemeral — it resets on restart. Re-click Upsert to re-index your résumé.
