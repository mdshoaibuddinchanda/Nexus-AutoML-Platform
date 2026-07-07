@echo off
echo ========================================================
echo               EvalHub - Demo Startup Script
echo ========================================================

echo [1] Seeding the database with demo datasets (Iris, Wine)...
set PYTHONPATH=%CD%
python seed_demo.py

echo.
echo [2] Starting FastAPI Backend on port 8000...
start cmd /k "set PYTHONPATH=%CD% && uvicorn backend.main:app --reload --port 8000"

echo.
echo [3] Note: To execute real training pipelines, ensure Redis is running and start the Celery worker:
echo     celery -A backend.worker.celery_app worker --loglevel=info -Q training

echo.
echo [4] Starting React Frontend on port 5173...
cd frontend
call npm install
start cmd /k "npm run dev"

echo.
echo EvalHub is booting! 
echo Backend API: http://localhost:8000/docs
echo Frontend UI: http://localhost:5173
echo ========================================================
