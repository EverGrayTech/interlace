"""Fixtures that run the real service against a temporary database.

The Postgres server from ``compose.yaml`` must be running. Set
``TEST_DATABASE_ADMIN_URL`` to use a different server; the account needs
permission to CREATE and DROP databases.

The service runs from ``tests/integration/app.py``, which bypasses sign-in.
"""

import asyncio
import os
import socket
import subprocess
import sys
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

import asyncpg
import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ADMIN_URL = "postgresql://app:localdev@localhost:5432/app"
STARTUP_TIMEOUT_SECONDS = 30


async def _admin(admin_url: str, statement: str) -> None:
    connection = await asyncpg.connect(admin_url)
    try:
        await connection.execute(statement)
    finally:
        await connection.close()


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _plain_url(url: str) -> str:
    """Strip the SQLAlchemy driver suffix so asyncpg can use the URL."""
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


def _with_database(url: str, database: str) -> str:
    """Return the URL pointed at a different database name."""
    return url.rsplit("/", 1)[0] + f"/{database}"


@pytest.fixture
def client(service_url: str) -> Iterator[httpx.Client]:
    """An HTTP client for the running service."""
    with httpx.Client(base_url=service_url, timeout=30) as http_client:
        yield http_client


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """Create a uniquely-named temporary database and drop it afterwards."""
    admin_url = _plain_url(
        os.environ.get("TEST_DATABASE_ADMIN_URL")
        or os.environ.get("DATABASE_URL")
        or DEFAULT_ADMIN_URL,
    )
    name = f"interlace_test_{uuid.uuid4().hex[:12]}"

    try:
        asyncio.run(_admin(admin_url, f'CREATE DATABASE "{name}"'))
    except (OSError, asyncpg.PostgresError) as error:
        pytest.skip(f"Postgres is not reachable for integration tests: {error}")

    try:
        yield _with_database(admin_url, name).replace(
            "postgresql://",
            "postgresql+asyncpg://",
            1,
        )
    finally:
        asyncio.run(_admin(admin_url, f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


@pytest.fixture(scope="session")
def service_url(database_url: str) -> Iterator[str]:
    """Migrate the database as a deployment would, then run the REST service."""
    env = {**os.environ, "DATABASE_URL": database_url}

    subprocess.run(
        [Path(sys.executable).with_name("interlace-database-migrate")],
        env=env,
        check=True,
    )
    # Register the user that tests/integration/app.py signs every request in as.
    asyncio.run(
        _admin(
            _plain_url(database_url),
            "INSERT INTO platform.users (id, name, clerk_id, email) "
            "VALUES (gen_random_uuid(), 'Test User', 'user_test', "
            "'test@example.com')",
        )
    )

    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "tests.integration.app:app",
            "--app-dir",
            "src",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=REPO_ROOT,
        env=env,
    )

    try:
        deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
        while True:
            if server.poll() is not None:
                raise RuntimeError("The service exited before becoming ready.")
            try:
                if httpx.get(f"{url}/").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if time.monotonic() > deadline:
                raise TimeoutError("The service did not become ready in time.")
            time.sleep(0.2)

        yield url
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
