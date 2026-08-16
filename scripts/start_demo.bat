@echo off
setlocal
set "ROOT=%~dp0.."
pushd "%ROOT%"

echo ================================================
echo Nexus AutoML Platform - local development
echo ================================================

where python >nul 2>&1 || (
  echo Python 3.12+ is required.
  exit /b 1
)
where npm >nul 2>&1 || (
  echo Node.js and npm are required.
  exit /b 1
)

python -m scripts.seed_demo || exit /b 1

echo Starting API on http://localhost:8000 ...
start "Nexus API" cmd /k "cd /d %ROOT% && set PYTHONPATH=%ROOT% && python -m uvicorn backend.main:app --reload --port 8000"

echo Starting frontend on http://localhost:5173 ...
start "Nexus Frontend" cmd /k "cd /d %ROOT%\frontend && npm run dev -- --host 127.0.0.1"

echo API docs: http://localhost:8000/docs
echo Dashboard: http://localhost:5173
popd
endlocal
