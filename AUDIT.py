"""Deep scan of the PlacementPilot project. Reports PASS / WARN / FAIL per check."""
import json
import re
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
WF = ROOT / "workflows" / "PlacementPilot-v2.json"
SCRATCH = Path(__file__).parent / ".audit-tmp"
SCRATCH.mkdir(exist_ok=True)

results = []


def check(name, ok, detail="", level="FAIL"):
    results.append((("PASS" if ok else level), name, detail))


def sh(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 1, str(e)


# =========================================================== 1. workflow JSONs
wf_dir = ROOT / "workflows"
bad_json = []
for f in sorted(wf_dir.glob("*.json")):
    try:
        json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:
        bad_json.append(f"{f.name}: {e}")
check("All workflow JSON files parse", not bad_json, "; ".join(bad_json))

d = json.loads(WF.read_text(encoding="utf-8"))
nodes = d["nodes"]
names = [n["name"] for n in nodes]
nameset = set(names)

check("Node names unique", len(names) == len(nameset),
      f"{len(names)} nodes, {len(nameset)} unique")

# ---- connections resolve
broken = []
for src, spec in d["connections"].items():
    if src not in nameset:
        broken.append(f"from unknown '{src}'")
    for _, outs in spec.items():
        for grp in outs:
            for c in grp:
                if c["node"] not in nameset:
                    broken.append(f"to unknown '{c['node']}'")
check("All connections resolve to real nodes", not broken, "; ".join(broken[:5]))

# ---- orphans (no inbound, not a trigger)
inbound = set()
for _, spec in d["connections"].items():
    for _, outs in spec.items():
        for grp in outs:
            for c in grp:
                inbound.add(c["node"])
orphans = [n["name"] for n in nodes
           if n["name"] not in inbound
           and "rigger" not in n["type"]
           and not n["type"].startswith("@n8n/n8n-nodes-langchain.lm")
           and not n["type"].startswith("@n8n/n8n-nodes-langchain.memory")
           and not n["type"].startswith("@n8n/n8n-nodes-langchain.outputParser")
           and "toolHttpRequest" not in n["type"]]
check("No orphaned nodes", not orphans, ", ".join(orphans), level="WARN")

# ---- $('Node Name') references point at existing nodes
raw = WF.read_text(encoding="utf-8")
refs = set(re.findall(r"\$\('([^']+)'\)", raw))
dangling = sorted(r for r in refs if r not in nameset)
check("All $('Node') references exist", not dangling,
      f"dangling: {dangling}" if dangling else f"checked {len(refs)}")

# ---- removed nodes not referenced anywhere
ghosts = [g for g in ("Approved?", "Human Rejected", "Telegram Approval", "Test Data",
                      "Below Threshold", "Fit Check")
          if g not in nameset and (f'"{g}"' in raw or f"$('{g}')" in raw)]
check("No references to deleted nodes", not ghosts, ", ".join(ghosts))

# ---- prompts are expressions
prompt_problems = []
for n in nodes:
    if "langchain.agent" in n["type"] or "chainLlm" in n["type"]:
        t = n["parameters"].get("text", "")
        if "{{" in t and not t.startswith("="):
            prompt_problems.append(n["name"])
check("Agent/chain prompts are expressions (leading '=')", not prompt_problems,
      ", ".join(prompt_problems))

# ---- output parser enabled where one is attached
parser_targets = set()
for src, spec in d["connections"].items():
    if "ai_outputParser" in spec:
        for grp in spec["ai_outputParser"]:
            for c in grp:
                parser_targets.add(c["node"])
not_enabled = [n["name"] for n in nodes
               if n["name"] in parser_targets and not n["parameters"].get("hasOutputParser")]
check("hasOutputParser set wherever a parser is wired", not not_enabled,
      ", ".join(not_enabled))

# ---- no placeholders
ph = [p for p in ("REPLACE_WITH", "PASTE_CHATFLOW", "YOUR_SHEET_ID",
                  "YOUR_CHAT_ID", "your-email@") if p in raw]
check("No placeholders left in FINAL workflow", not ph, ", ".join(ph))

# =========================================================== 2. credentials
n8n_db = SCRATCH / "audit_n8n.sqlite"
for f in SCRATCH.glob("audit_n8n.sqlite*"):
    f.unlink()
sh(f'docker cp placementpilot-n8n:/home/node/.n8n/database.sqlite "{n8n_db}"')
sh(f'docker cp placementpilot-n8n:/home/node/.n8n/database.sqlite-wal "{n8n_db}-wal"')

cred_ok, cred_detail = False, "could not read n8n database"
if n8n_db.exists():
    con = sqlite3.connect(str(n8n_db))
    have = {r[0]: r[1] for r in con.execute("select id, name from credentials_entity")}
    con.close()
    missing = []
    for n in nodes:
        for t, v in (n.get("credentials") or {}).items():
            if v.get("id") not in have:
                missing.append(f"{n['name']} -> {v.get('name')} ({v.get('id')})")
    cred_ok = not missing
    cred_detail = "; ".join(missing) if missing else f"{len(have)} credentials in n8n"
check("Every credential referenced exists in n8n", cred_ok, cred_detail)

# =========================================================== 3. Flowise
fw_db = SCRATCH / "audit_fw.sqlite"
for f in SCRATCH.glob("audit_fw.sqlite*"):
    f.unlink()
sh(f'docker cp placementpilot-flowise:/root/.flowise/database.sqlite "{fw_db}"')
sh(f'docker cp placementpilot-flowise:/root/.flowise/database.sqlite-wal "{fw_db}-wal"')

if fw_db.exists():
    con = sqlite3.connect(str(fw_db))
    cid, cname, fd = con.execute("select id,name,flowData from chat_flow").fetchone()
    con.close()
    flow = json.loads(fd)
    labels = [n["data"].get("label") for n in flow["nodes"]]

    m = re.search(r"prediction/([0-9a-fA-F-]{36})", raw)
    check("Workflow points at the real chatflow id", bool(m) and m.group(1) == cid,
          f"workflow={m.group(1) if m else 'none'} flowise={cid}")

    check("Vector store is persistent (Faiss, not In-Memory)",
          "Faiss" in labels and "In-Memory Vector Store" not in labels,
          f"nodes: {labels}")

    qa = next((n for n in flow["nodes"]
               if n["data"].get("label") == "Conversational Retrieval QA Chain"), None)
    rp = (qa["data"].get("inputs") or {}).get("responsePrompt", "") if qa else ""
    check("QA response prompt keeps {context}", "{context}" in rp,
          "missing {context} - retrieval would be discarded")
    check("QA response prompt is ASCII", all(ord(c) < 128 for c in rp),
          "non-ASCII characters can corrupt on save", level="WARN")

    fa = next((n for n in flow["nodes"] if n["data"].get("label") == "Faiss"), None)
    bp = (fa["data"].get("inputs") or {}).get("basePath", "") if fa else ""
    check("Faiss base path set", bp.startswith("/root/.flowise/"), f"basePath={bp!r}")

rc, out = sh("docker exec placementpilot-flowise ls /root/.flowise/faiss-resume")
check("Faiss index present on disk", "faiss.index" in out and "docstore.json" in out,
      out.strip().replace("\n", " "))

# =========================================================== 4. Code nodes
for n in nodes:
    if n["type"] == "n8n-nodes-base.code":
        js = SCRATCH / f"audit_{n['id']}.js"
        js.write_text(n["parameters"]["jsCode"], encoding="utf-8")
        sh(f'docker cp "{js}" placementpilot-n8n:/tmp/{js.name}')
        rc, out = sh(f"docker exec placementpilot-n8n node --check /tmp/{js.name}")
        check(f"Code node syntax: {n['name']}", rc == 0, out.strip()[:200])
        js.unlink()

# =========================================================== 5. containers
rc, out = sh('docker ps --filter "name=placementpilot" --format "{{.Names}}:{{.State}}"')
check("Both containers running", out.count("running") == 2, out.strip().replace("\n", " "))

rc, out = sh("docker exec placementpilot-n8n wget -q -O /dev/null http://flowise:3000")
check("n8n can reach Flowise by service name", rc == 0)

# =========================================================== 6. env / secrets
env = (ROOT / "infra" / ".env").read_text(encoding="utf-8")
keys = len(re.findall(r"^GEMINI_API_KEY", env, re.M))
check("Multiple API keys configured", keys >= 2, f"{keys} keys", level="WARN")

ip_env = re.search(r"WEBHOOK_URL=http://([\d.]+):", env)
rc, out = sh('powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 '
             '-InterfaceAlias \'Wi-Fi\' -ErrorAction SilentlyContinue).IPAddress"')
cur_ip = out.strip().split("\n")[0].strip() if out.strip() else ""
check("WEBHOOK_URL matches current Wi-Fi IP",
      bool(ip_env) and ip_env.group(1) == cur_ip,
      f"env={ip_env.group(1) if ip_env else '?'} actual={cur_ip}", level="WARN")

gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
check("Secrets gitignored", all(x in gi for x in (".env", "keys.txt")))

leaked = []
for f in list(ROOT.glob("*.md")) + list((ROOT / "workflows").glob("*.json")):
    txt = f.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"AQ\.Ab8RN6|GOCSPX-|\d{10}:AA[\w-]{30,}", txt):
        leaked.append(f.name)
check("No API keys or tokens in committed files", not leaked, ", ".join(leaked))

# =========================================================== 7. data & evidence
jds = list((ROOT / "data" / "jds").glob("*.pdf"))
check("Demo JD PDFs present", len(jds) >= 1, f"{len(jds)} in data/jds", level="WARN")

res = ROOT / "benchmark" / "results.csv"
if res.exists():
    rows = res.read_text(encoding="utf-8").strip().split("\n")
    hdr = rows[0].split(",")
    check("results.csv has key_index provenance column", "key_index" in hdr)
    versions = {r.split(",")[1] for r in rows[1:]}
    check("results.csv covers all five prompt versions",
          versions >= {"v1", "v2", "v3", "v4", "v5"}, f"{sorted(versions)}, {len(rows)-1} rows")

# consistency: does the README quote the same n as the CSV?
readme = (ROOT / "prompts" / "README.md").read_text(encoding="utf-8")
n_csv = len({r.split(",")[0] for r in res.read_text(encoding="utf-8").strip().split("\n")[1:]})
check("prompts/README sample size matches results.csv",
      f"n={n_csv}" in readme or f"{n_csv} synthetic JDs" in readme,
      f"csv has {n_csv} distinct JDs", level="WARN")

for f in ("chart_waffle_outcomes.png", "chart_token_waterfall.png", "chart_cost_vs_accuracy.png"):
    p = ROOT / "benchmark" / f
    check(f"Chart present: {f}", p.exists() and p.stat().st_size > 5000, level="WARN")

# =========================================================== report
print()
w = max(len(n) for _, n, _ in results)
counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
for status, name, detail in results:
    counts[status] += 1
    mark = {"PASS": "[ok]  ", "WARN": "[warn]", "FAIL": "[FAIL]"}[status]
    line = f"{mark} {name.ljust(w)}"
    if detail and status != "PASS":
        line += f"   {detail}"
    elif detail:
        line += f"   ({detail})"
    print(line)

print()
print(f"  {counts['PASS']} passed, {counts['WARN']} warnings, {counts['FAIL']} failures")
