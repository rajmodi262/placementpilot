# PlacementPilot — Infrastructure Setup Guide

## Prerequisites

- **Docker Desktop** installed and running (whale icon in taskbar should be still/green)
- Verify with: `docker --version` and `docker compose version`

---

## Step 1 — Create Your `.env` File

```bash
cd PlacementPilot/infra
cp .env.example .env
```

Open `.env` in a text editor and fill in:

| Variable | Where to get it |
|---|---|
| `N8N_ENCRYPTION_KEY` | Run `openssl rand -hex 32` or type 32+ random characters |
| `GEMINI_API_KEY` | [aistudio.google.com](https://aistudio.google.com) → Get API key |
| `TELEGRAM_BOT_TOKEN` | Telegram → @BotFather → /newbot |
| `TELEGRAM_CHAT_ID` | See Step 6 below |
| `FLOWISE_PREDICTION_URL` | See Step 5 below (fill in after Flowise is configured) |

---

## Step 2 — Start Both Services

```bash
cd PlacementPilot/infra
docker compose up -d
```

This downloads the images (~500 MB each, first time only) and starts both containers.

**What you should see:**

```
[+] Running 3/3
 ✔ Network infra_placementpilot-net  Created
 ✔ Container placementpilot-flowise  Started
 ✔ Container placementpilot-n8n      Started
```

---

## Step 3 — Verify Each Service

### n8n (port 5678)

1. Open your browser to: **http://localhost:5678**
2. You should see the n8n setup screen
3. Create an owner account (email + password — it's local, only you can reach it)
4. Save the password in your `keys.txt`

### Flowise (port 3000)

1. Open a second tab: **http://localhost:3000**
2. You should see the Flowise dashboard
3. No login required unless you set `FLOWISE_USERNAME`/`FLOWISE_PASSWORD`

> 📸 **Screenshot both tabs side-by-side** — this image goes in your presentation deck.

---

## Step 4 — Verify Containers Are Healthy

```bash
docker ps
```

You should see two containers running:

```
CONTAINER ID   IMAGE                           STATUS         PORTS
xxxxxxxxxxxx   docker.n8n.io/n8nio/n8n         Up X minutes   0.0.0.0:5678->5678/tcp
xxxxxxxxxxxx   flowiseai/flowise               Up X minutes   0.0.0.0:3000->3000/tcp
```

Check logs if something is wrong:

```bash
docker logs placementpilot-n8n
docker logs placementpilot-flowise
```

---

## Step 5 — The Flowise URL That n8n Uses

### Why "localhost" Won't Work

When n8n runs inside a Docker container, `localhost` refers to **the n8n container itself**, not your laptop. So `http://localhost:3000` from inside n8n means "port 3000 on the n8n container" — which has nothing listening there.

### The Solution: Use the Service Name

Because both containers are on the same Docker network (`placementpilot-net`), n8n can reach Flowise using the **service name** as the hostname:

```
http://flowise:3000/api/v1/prediction/<your-chatflow-id>
```

Docker's internal DNS resolves `flowise` to the Flowise container's IP address automatically.

### Alternative (if not using Docker Compose)

If you started n8n and Flowise with separate `docker run` commands (not `docker compose`), use:

```
http://host.docker.internal:3000/api/v1/prediction/<your-chatflow-id>
```

`host.docker.internal` is a special Docker hostname that means "the host machine" (your laptop).

---

## Step 6 — Get Your Telegram Chat ID

1. Message your bot anything (say "hi") in Telegram
2. Open in browser:
   ```
   https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
   ```
3. Look for `"chat":{"id":123456789`
4. That number is your chat ID — save it in `.env`

---

## Stopping the Services

```bash
cd PlacementPilot/infra
docker compose down
```

This stops the containers but **keeps your data** (workflows, credentials, uploaded files).

## Full Reset (Deletes Everything)

```bash
cd PlacementPilot/infra
docker compose down -v
```

> ⚠️ The `-v` flag deletes the named volumes. You will lose all workflows, credentials, and uploaded résumé data. Only use this if you want a completely fresh start.

## Restarting After a Reboot

```bash
cd PlacementPilot/infra
docker compose up -d
```

Same command as the first time, but it starts instantly (no download needed).

---

## Troubleshooting

### "Port 5678 is already in use"
Another process is using that port. Find it with:
```bash
# Windows
netstat -ano | findstr :5678
# Mac/Linux
lsof -i :5678
```
Then kill the process or change the port in `docker-compose.yml` (e.g., `5679:5678`).

### "Cannot connect to the Docker daemon"
Docker Desktop isn't running. Open it and wait for the whale icon to stabilize.

### n8n shows "Bad encryption key"
You changed `N8N_ENCRYPTION_KEY` after creating credentials. Either:
- Change it back to the original value, or
- Do a full reset (`docker compose down -v`) and re-create credentials
