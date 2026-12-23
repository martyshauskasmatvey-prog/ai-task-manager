@echo off
setlocal
set ROOT=%~dp0
start "ai-task-api" cmd /k "cd /d \"%ROOT%backend\" && (if not exist .venv python -m venv .venv) && call .venv\Scripts\activate && pip install -r requirements.txt && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "ai-task-web" cmd /k "cd /d \"%ROOT%frontend\" && npm install && npm run dev"
echo Started:
echo   API: http://127.0.0.1:8000/docs
echo   Web: http://127.0.0.1:5173
