# Contributing

Install the development dependencies and run the complete local gate before
opening a pull request:

```powershell
uv pip install -r requirements-dev.txt
npm --prefix frontend ci
uv run ruff check .
uv run ruff format --check .
uv run mypy backend scripts
uv run python -m pytest
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend run build
```

Keep API responses tenant-scoped, do not return server filesystem paths, and add
tests for new model or workflow behavior. Never commit `.env`, database files,
uploaded datasets, model artifacts, or access tokens.
