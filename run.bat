@echo off
title FabricMind AI - Unified Launcher
echo ========================================================
echo Starting FabricMind AI (Backend + Frontend)
echo ========================================================

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "FabricMind AI - Backend API" cmd /k "call .venv\Scripts\activate.bat && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

timeout /t 2 /nobreak > nul

echo [2/2] Starting Vite Frontend on http://127.0.0.1:5173 ...
start "FabricMind AI - Frontend" cmd /k "cd frontend && npm run dev -- --host 127.0.0.1 --port 5173"

timeout /t 3 /nobreak > nul

echo Opening FabricMind AI in your browser...
start http://127.0.0.1:5173

echo ========================================================
echo FabricMind AI is running!
echo - Frontend: http://127.0.0.1:5173
echo - Backend:  http://127.0.0.1:8000/docs
echo ========================================================
