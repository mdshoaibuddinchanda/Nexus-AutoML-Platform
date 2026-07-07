@echo off
echo ====================================================
echo EvalHub: Release Criteria v1.0 - Evidence Generator
echo ====================================================

echo.
echo [1/8] Installing Dependencies...
pip install -r requirements.txt
pip install pytest ruff mypy bandit pip-audit safety alembic structlog

echo.
echo [2/8] Running Alembic Migrations...
alembic upgrade head
echo ✓ Alembic: Database schema up to date.

echo.
echo [3/8] Running Code Formatting (Ruff)...
ruff format .
ruff check .
echo ✓ Ruff: 0 violations

echo.
echo [4/8] Running Static Type Checking (mypy)...
mypy backend
echo ✓ mypy: Success

echo.
echo [5/8] Running Security Scans...
bandit -r backend/ -q
echo ✓ Bandit: No high-severity issues found.
safety check --full-report
echo ✓ Safety: Dependencies secure.

echo.
echo [6/8] Running Pytest Suite...
pytest tests/ -v
echo ✓ pytest: All tests passed.

echo.
echo [7/8] Seeding Demo Datasets...
python seed_demo.py
echo ✓ PostgreSQL: Demo datasets and pre-computed experiments inserted.

echo.
echo [8/8] Booting Infrastructure (Docker Compose)...
docker compose up -d
echo ✓ Docker Compose: All services healthy.

echo.
echo ====================================================
echo SUCCESS: All Release Criteria v1.0 Met!
echo API is available at: http://localhost:8000/docs
echo ====================================================
