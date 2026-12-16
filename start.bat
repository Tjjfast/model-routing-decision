@echo off
rem Starts the demo on http://127.0.0.1:8020 using Laya's own virtual environment.
cd /d "%~dp0"
set PYTHONUTF8=1
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
..\laya\.venv\Scripts\python.exe app.py
