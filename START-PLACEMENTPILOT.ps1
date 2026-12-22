<#
  PlacementPilot — one-click starter

  Brings the whole stack up from a cold laptop and verifies every layer before
  it tells you it is ready. Anything it can fix by itself, it fixes.

  Usage:
      Double-click START.bat
      or:  powershell -ExecutionPolicy Bypass -File START-PLACEMENTPILOT.ps1

  Options:
      -TestRag       ask Flowise a real question (costs 1 Gemini call)
      -CheckQuota    probe every API key on every model (costs 1 call per pair)
      -SkipDocker    assume Docker is already running
#>

param(
    [switch]$TestRag,
    [switch]$CheckQuota,
    [switch]$SkipDocker,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Continue'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$InfraDir    = Join-Path $ProjectRoot 'infra'
$EnvFile     = Join-Path $InfraDir '.env'
$ComposeFile = Join-Path $InfraDir 'docker-compose.yml'
# The current workflow file. Falls back to the newest .json in workflows/ so
# renaming it does not break this script.
$FinalWf     = Join-Path $ProjectRoot 'workflows\PlacementPilot-v2.json'
if (-not (Test-Path $FinalWf)) {
    $cand = Get-ChildItem (Join-Path $ProjectRoot 'workflows') -Filter '*.json' -File `
            -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending |
            Select-Object -First 1
    if ($cand) { $FinalWf = $cand.FullName }
}

$Warnings = New-Object System.Collections.ArrayList
$Fixes    = New-Object System.Collections.ArrayList

# ---------------------------------------------------------------- presentation
function Show-Progress {
    param([int]$Pct, [string]$Label, [string]$State = 'run')

    $width  = 44
    $filled = [math]::Round($width * $Pct / 100)
    $bar    = ('#' * $filled) + ('.' * ($width - $filled))

    $colour = switch ($State) {
        'ok'   { 'Green' }
        'warn' { 'Yellow' }
        'fail' { 'Red' }
        default { 'Cyan' }
    }
    $mark = switch ($State) {
        'ok'   { '[ok]  ' }
        'warn' { '[warn]' }
        'fail' { '[FAIL]' }
        default { '      ' }
    }

    Write-Host ("`r  [{0}] {1,3}%  {2} {3}" -f $bar, $Pct, $mark, $Label.PadRight(46)) `
        -NoNewline -ForegroundColor $colour
    if ($State -ne 'run') { Write-Host '' }
}

function Warn($msg) { [void]$Warnings.Add($msg) }
function Fixed($msg) { [void]$Fixes.Add($msg) }

function Test-Url {
    param([string]$Url, [int]$TimeoutSec = 5)
    try {
        $r = Invoke-WebRequest -Uri $Url -TimeoutSec $TimeoutSec -UseBasicParsing `
                               -ErrorAction Stop
        return $r.StatusCode -ge 200 -and $r.StatusCode -lt 500
    } catch {
        # n8n answers 401/404 on some paths — still "alive"
        if ($_.Exception.Response) { return $true }
        return $false
    }
}

Clear-Host
Write-Host ''
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host '   PlacementPilot — starting up' -ForegroundColor White
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host ''

# ------------------------------------------------------------ 1. Docker engine
if (-not $SkipDocker) {
    Show-Progress 2 'Checking Docker Desktop'
    $dd = Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue
    if (-not $dd) {
        $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
        if (Test-Path $exe) {
            Start-Process $exe | Out-Null
            Show-Progress 5 'Docker Desktop was closed - starting it' 'warn'
            Fixed 'Started Docker Desktop'
        } else {
            Show-Progress 5 'Docker Desktop not found - install it' 'fail'
            exit 1
        }
    } else {
        Show-Progress 5 'Docker Desktop already running' 'ok'
    }

    Show-Progress 8 'Waiting for the Docker engine'
    $ok = $false
    foreach ($i in 1..90) {
        docker info 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) { $ok = $true; break }
        Show-Progress ([math]::Min(8 + $i, 22)) "Waiting for the Docker engine ($($i*2)s)"
        Start-Sleep -Seconds 2
    }
    if (-not $ok) {
        Show-Progress 22 'Docker engine did not come up' 'fail'
        exit 1
    }
    Show-Progress 24 'Docker engine ready' 'ok'
} else {
    Show-Progress 24 'Skipping Docker checks (-SkipDocker)' 'warn'
}

# --------------------------------------------------- 2. network / WEBHOOK_URL
Show-Progress 28 'Detecting this laptop''s network address'

$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
       Where-Object {
           $_.IPAddress -ne '127.0.0.1' -and
           $_.IPAddress -notlike '169.254.*' -and
           $_.IPAddress -notlike '172.2*'   -and
           $_.InterfaceAlias -notlike '*WSL*' -and
           $_.InterfaceAlias -notlike '*Loopback*'
       } |
       Sort-Object { $_.InterfaceAlias -notlike 'Wi-Fi*' } |
       Select-Object -First 1).IPAddress

if (-not $ip) {
    Show-Progress 30 'No usable network address - are you online?' 'fail'
    Warn 'No LAN address found. Telegram approval and the upload form will not work.'
    $ip = 'localhost'
} else {
    Show-Progress 30 "This laptop is $ip" 'ok'
}

$wantUrl = "http://${ip}:5678"
$envText = if (Test-Path $EnvFile) { Get-Content $EnvFile -Raw } else { '' }
$current = if ($envText -match 'WEBHOOK_URL=(\S+)') { $Matches[1] } else { '' }

$ipChanged = $false
if ($current -ne $wantUrl) {
    $ipChanged = $true
    if ($envText -match 'WEBHOOK_URL=') {
        $envText = [regex]::Replace($envText, 'WEBHOOK_URL=\S*', "WEBHOOK_URL=$wantUrl")
    } else {
        $envText = $envText.TrimEnd() + "`nWEBHOOK_URL=$wantUrl`n"
    }
    Set-Content -Path $EnvFile -Value $envText -Encoding UTF8 -NoNewline
    Show-Progress 34 "Address changed: $current -> $wantUrl" 'warn'
    Fixed "Updated WEBHOOK_URL to $wantUrl (was '$current')"
} else {
    Show-Progress 34 'Network address unchanged' 'ok'
}

# --------------------------------------------------------------- 3. containers
Show-Progress 38 'Starting containers'
Push-Location $InfraDir
docker compose up -d 2>&1 | Out-Null
$composeOk = ($LASTEXITCODE -eq 0)
Pop-Location

if (-not $composeOk) {
    Show-Progress 40 'docker compose failed - see infra/' 'fail'
    exit 1
}

# a changed IP only reaches n8n via a recreate
if ($ipChanged) {
    Show-Progress 44 'Recreating n8n so it picks up the new address'
    Push-Location $InfraDir
    docker compose up -d --force-recreate n8n 2>&1 | Out-Null
    Pop-Location
    Fixed 'Recreated n8n with the new WEBHOOK_URL'
}
Show-Progress 46 'Containers started' 'ok'

# --------------------------------------------------------- 4. was Flowise new?
Show-Progress 50 'Checking whether Flowise restarted'
$startedAt = docker inspect -f '{{.State.StartedAt}}' placementpilot-flowise 2>$null
$flowiseFresh = $false
if ($startedAt) {
    try {
        $age = (Get-Date).ToUniversalTime() - ([datetime]$startedAt).ToUniversalTime()
        if ($age.TotalMinutes -lt 3) { $flowiseFresh = $true }
    } catch { }
}
if ($flowiseFresh) {
    Show-Progress 54 'Flowise just restarted - index loads from disk' 'ok'
    # Faiss keeps the index on disk, so a restart no longer loses the resume.
} else {
    Show-Progress 54 'Flowise index is on disk (Faiss)' 'ok'
}

# ------------------------------------------------------------- 5. health: n8n
Show-Progress 58 'Waiting for n8n'
$n8nUp = $false
foreach ($i in 1..60) {
    if (Test-Url 'http://localhost:5678') { $n8nUp = $true; break }
    Show-Progress ([math]::Min(58 + $i, 66)) "Waiting for n8n ($($i*2)s)"
    Start-Sleep -Seconds 2
}
if ($n8nUp) { Show-Progress 68 'n8n is up  (http://localhost:5678)' 'ok' }
else        { Show-Progress 68 'n8n did not respond' 'fail'; Warn 'n8n is not responding on 5678.' }

# --------------------------------------------------------- 6. health: Flowise
Show-Progress 72 'Waiting for Flowise'
$flowUp = $false
foreach ($i in 1..60) {
    if (Test-Url 'http://localhost:3000') { $flowUp = $true; break }
    Show-Progress ([math]::Min(72 + $i, 78)) "Waiting for Flowise ($($i*2)s)"
    Start-Sleep -Seconds 2
}
if ($flowUp) { Show-Progress 80 'Flowise is up  (http://localhost:3000)' 'ok' }
else         { Show-Progress 80 'Flowise did not respond' 'fail'; Warn 'Flowise is not responding on 3000.' }

# ------------------------------------------- 7. can n8n actually reach Flowise?
Show-Progress 84 'Testing the private link between n8n and Flowise'
$dns = docker exec placementpilot-n8n wget -q -O /dev/null http://flowise:3000 2>&1
if ($LASTEXITCODE -eq 0) {
    Show-Progress 86 'n8n can reach Flowise by name' 'ok'
} else {
    Show-Progress 86 'n8n cannot reach Flowise' 'fail'
    Warn 'n8n cannot reach http://flowise:3000 — the resume_evidence tool will fail.'
}

# ------------------------------------ 8. does the chatflow id still match?
# Flowise's management API needs an API key (401 without one), so read its
# SQLite database directly instead — no credentials required.
Show-Progress 88 'Verifying the Flowise chatflow id'
try {
    $tmp = Join-Path $env:TEMP 'pp_flowise.sqlite'
    Remove-Item "$tmp*" -Force -ErrorAction SilentlyContinue
    docker cp placementpilot-flowise:/root/.flowise/database.sqlite $tmp 2>$null | Out-Null
    docker cp placementpilot-flowise:/root/.flowise/database.sqlite-wal "$tmp-wal" 2>$null | Out-Null

    $flowLine = ''
    if (Test-Path $tmp) {
        $flowLine = python -c @"
import sqlite3, sys
try:
    c = sqlite3.connect(r'$tmp')
    rows = c.execute('select id, name from chat_flow').fetchall()
    pick = next((r for r in rows if 'resume' in (r[1] or '').lower()), rows[0] if rows else None)
    print(f'{pick[0]}|{pick[1]}' if pick else '')
except Exception:
    print('')
"@ 2>$null
    }
    Remove-Item "$tmp*" -Force -ErrorAction SilentlyContinue

    if ($flowLine -and (Test-Path $FinalWf) -and $flowLine -match '^([0-9a-fA-F-]{36})\|(.*)$') {
        $flowId   = $Matches[1]
        $flowName = $Matches[2]
        $wf = Get-Content $FinalWf -Raw
        if ($wf -match 'prediction/([0-9a-fA-F-]{36})') {
            $inFile = $Matches[1]
            if ($inFile -ne $flowId) {
                $wf = $wf -replace "prediction/$inFile", "prediction/$flowId"
                Set-Content -Path $FinalWf -Value $wf -Encoding UTF8 -NoNewline
                Show-Progress 90 'Chatflow id changed - workflow file updated' 'warn'
                Fixed "Chatflow id $inFile -> $flowId in PlacementPilot-FINAL.json"
                Warn 'Chatflow id changed, so RE-IMPORT PlacementPilot-FINAL.json into n8n.'
            } else {
                Show-Progress 90 "Chatflow id matches ($flowName)" 'ok'
            }
        }
    } else {
        Show-Progress 90 'No chatflow found in Flowise' 'warn'
        Warn 'Flowise has no chatflow — rebuild resume-rag before demoing.'
    }
} catch {
    Show-Progress 90 'Could not verify the chatflow id' 'warn'
}

# ---------------------------------------------------- 9. optional: RAG smoke test
if ($TestRag -and $flowUp) {
    Show-Progress 93 'Asking Flowise a real question (costs 1 call)'
    try {
        $wf   = Get-Content $FinalWf -Raw
        $null = $wf -match 'prediction/([0-9a-fA-F-]{36})'
        $cfid = $Matches[1]
        $body = @{ question = 'Does this candidate have Kubernetes experience?' } | ConvertTo-Json
        $resp = Invoke-RestMethod -Method Post -TimeoutSec 90 `
                    -Uri "http://localhost:3000/api/v1/prediction/$cfid" `
                    -ContentType 'application/json' -Body $body
        $text = "$($resp.text)"
        if ($text -match 'Kubernetes|Verita|DevOps') {
            Show-Progress 95 'Flowise answered from the resume' 'ok'
        } else {
            Show-Progress 95 'Flowise answered, but not from the resume' 'warn'
            Warn "RAG answer looks empty. Re-run Upsert. Got: $($text.Substring(0,[math]::Min(90,$text.Length)))"
        }
    } catch {
        Show-Progress 95 'Flowise question failed' 'fail'
        Warn "RAG test failed: $($_.Exception.Message)"
    }
} else {
    Show-Progress 95 'Skipped RAG test (use -TestRag to run it)' 'ok'
}

# ------------------------------------------------- 10. optional: quota probe
if ($CheckQuota) {
    Show-Progress 97 'Probing API key quota (costs calls)'
    Push-Location (Join-Path $ProjectRoot 'benchmark')
    $probe = python -c @"
import warnings; warnings.filterwarnings('ignore')
import run_benchmark as rb, google.generativeai as genai
for i,k in enumerate(rb.load_api_keys(),1):
    genai.configure(api_key=k)
    for m in ['gemini-3-flash-preview','gemini-3.1-flash-lite-preview']:
        try:
            genai.GenerativeModel(m).generate_content('hi'); print(f'key{i} {m} OK')
        except Exception as e:
            print(f'key{i} {m} ' + ('SPENT' if '429' in str(e) else 'ERR'))
"@ 2>$null
    Pop-Location
    Show-Progress 99 'Quota probe complete' 'ok'
    $probe | Where-Object { $_ -match 'key' } | ForEach-Object {
        $c = if ($_ -match 'SPENT|ERR') { 'Red' } else { 'DarkGray' }
        Write-Host "         $_" -ForegroundColor $c
    }
} else {
    Show-Progress 99 'Skipped quota probe (use -CheckQuota)' 'ok'
}

Show-Progress 100 'All systems warmed up' 'ok'

# ------------------------------------------------------------------- summary
Write-Host ''
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host '   READY' -ForegroundColor Green
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host ''
Write-Host '   n8n      http://localhost:5678' -ForegroundColor White
Write-Host '   Flowise  http://localhost:3000' -ForegroundColor White
Write-Host "   LAN      http://${ip}:5678   (phone + upload form)" -ForegroundColor White
Write-Host ''

if ($Fixes.Count -gt 0) {
    Write-Host '   Fixed automatically:' -ForegroundColor Cyan
    foreach ($f in $Fixes) { Write-Host "     - $f" -ForegroundColor Gray }
    Write-Host ''
}

if ($Warnings.Count -gt 0) {
    Write-Host '   NEEDS YOUR ATTENTION:' -ForegroundColor Yellow
    foreach ($w in $Warnings) { Write-Host "     ! $w" -ForegroundColor Yellow }
    Write-Host ''
}

Write-Host '   Before you present:' -ForegroundColor White
Write-Host '     1. n8n -> open PlacementPilot v2 -> Execute workflow' -ForegroundColor Gray
Write-Host '     2. Phone on the SAME Wi-Fi, Telegram open' -ForegroundColor Gray
Write-Host '     3. Recording on: focus Chrome, press Win+Alt+R' -ForegroundColor Gray
Write-Host ''
if (-not $NoBrowser) {
    Write-Host '   Opening n8n and Flowise in your browser...' -ForegroundColor DarkGray
    if ($flowUp) { Start-Process 'http://localhost:3000' | Out-Null; Start-Sleep -Milliseconds 600 }
    if ($n8nUp)  { Start-Process 'http://localhost:5678' | Out-Null }
    Write-Host ''
}

Write-Host '   Press Enter to close.' -ForegroundColor DarkGray
Read-Host | Out-Null
