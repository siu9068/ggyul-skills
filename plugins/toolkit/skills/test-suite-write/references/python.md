# Python

Runner: pytest. Result file: `pytest tests/<level> --junitxml=<dir>/runs/<stack>-<level>.xml`.
pytest runs every test by default, so no extra flag is needed to continue past a failure. Coverage:
`pytest tests/<level> --cov=<package> --cov-report=term` with pytest-cov.

- Imports: make the package importable without installing it, with `pythonpath = ["."]` under
  `[tool.pytest.ini_options]`. An editable install leaves build files in the project.
- Dev dependencies: the project's own mechanism (`[dependency-groups] dev`, the `dev` extra, a
  requirements file for tests). With uv, `uv add --dev`, or `uv pip install` into the project's
  `.venv` when there is no lock file.

- Layout: `tests/unit`, `tests/integration`, `tests/acceptance`, `tests/e2e`, or markers
  (`@pytest.mark.integration`) registered in `pyproject.toml` when the project keeps tests flat.
  Shared fixtures in `tests/conftest.py`.
- Async code: pytest-asyncio or anyio, matching what the app uses. Set the mode in configuration
  once.
- FastAPI and Starlette: `httpx.AsyncClient(transport=ASGITransport(app=app))`, or `TestClient` for
  sync apps. `ASGITransport` does not run startup and shutdown events: wrap the app in
  `asgi_lifespan.LifespanManager`, or use `with TestClient(app)`, when the app has a lifespan. Replace dependencies with `app.dependency_overrides`, and clear them in the fixture
  teardown.
- Django: pytest-django, `client`, `django_db`. Flask: `app.test_client()`.
- Database: a session fixture that opens a transaction and rolls it back, or testcontainers for
  Postgres and MySQL.
- CLI: `typer.testing.CliRunner`, `click.testing.CliRunner`, or `subprocess.run` on the installed
  entry point for e2e.
- Time: freezegun or time-machine. HTTP to third parties: respx for httpx, responses for requests.
- Parametrize boundary values with `pytest.mark.parametrize` only inside one case. Record
  `test_name` without the parameter id, and the case fails if any parameter fails.
- Red proof runs: set `PYTHONDONTWRITEBYTECODE=1` and pass `-p no:cacheprovider`, and remove the
  temporary copy's `__pycache__` first. Two edits of the same size within one second leave the file's
  size and time unchanged, so Python runs the bytecode of the earlier break and the red log is
  false.
- `test_name` form: `test_function` or `TestClass::test_method`.
