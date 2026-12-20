# Interlace

FastAPI backend for Interlace project management service.

## Development

This package uses the following tooling:

- [MyPy](https://www.mypy-lang.org/) - static type checking
- [PyTest](https://docs.pytest.org/en/stable/) - testing framework
- [pytest-cov](https://pytest-cov.readthedocs.io/) - coverage reporting
- [Ruff](https://docs.astral.sh/ruff/) - linting and formatting
- [Semantic Versioning](https://semver.org/) - `Major.Minor.Patch`
- [UV](https://docs.astral.sh/uv/) - environment management

### Setting up a development environment

1. Clone this repo and `cd` into it.
2. Create a virtual environment.
   ```shell
   uv venv
   ```
3. Activate the virtual environment.
   ```shell
   # Windows
   .venv\Scripts\Activate.ps1

   # Linux
   source .venv/bin/activate
   ```
4. Install the package in editable mode with development dependencies.
   ```shell
   uv pip install --editable ".[dev]"
   ```
5. Install [pre-commit](https://pre-commit.com/) hooks.
   ```shell
   pre-commit install
   ```

### Running the service with Docker

Start the database and the API together (the API creates the `platform` schema
on startup):

```shell
docker compose up -d --build
```

The API is then available at <http://localhost:8000> (interactive docs at
`/docs`). To run only the database and develop against it locally, use
`docker compose up -d postgres` and copy `.env.example` to `.env`.

### Integration tests

The integration tests in `tests/integration` create a temporary database on the
Postgres server from `compose.yaml`, run the real service against it, and drive
it with the YAML scenarios in `tests/integration/manifests`. Start Postgres
first (`docker compose up -d postgres`); set `TEST_DATABASE_ADMIN_URL` to use a
different server. Requests are treated as signed in, so no Clerk credentials are
needed; `tests/test_auth.py` checks that the real service still requires sign-in.

### Useful developer commands

```shell
pytest -q
ruff check --fix
ruff format
mypy src
```
