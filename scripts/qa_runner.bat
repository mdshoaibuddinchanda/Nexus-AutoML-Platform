@echo off
setlocal
set "ROOT=%~dp0.."
pushd "%ROOT%"
set "PYTHONPATH=%ROOT%"

echo Installing backend dependencies...
python -m pip install -r requirements-dev.txt || exit /b 1

echo Running migrations...
python -m alembic upgrade head || exit /b 1

echo Ruff...
ruff check . || exit /b 1
ruff format --check . || exit /b 1

echo Mypy...
mypy backend scripts || exit /b 1

echo Bandit...
bandit -r backend -q || exit /b 1

echo Dependency audit...
pip-audit || exit /b 1

echo Tests...
pytest -q || exit /b 1

echo Frontend build and lint...
call npm --prefix frontend ci || exit /b 1
call npm --prefix frontend run lint || exit /b 1
call npm --prefix frontend run typecheck || exit /b 1
call npm --prefix frontend run build || exit /b 1
call npm --prefix frontend audit --audit-level=high || exit /b 1

echo All quality gates passed.
popd
endlocal
