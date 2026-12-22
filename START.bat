@echo off
REM PlacementPilot — double-click this to bring the whole stack up.
REM Everything lives in START-PLACEMENTPILOT.ps1; this just launches it
REM with the execution policy relaxed for this one process.

title PlacementPilot - starting up
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0START-PLACEMENTPILOT.ps1" %*

REM Useful variants:
REM   START.bat -TestRag       also ask Flowise a real question (1 API call)
REM   START.bat -CheckQuota    probe every API key (costs a call per key/model)
