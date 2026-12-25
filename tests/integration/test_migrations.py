"""That the service and the Alembic CLI manage the schemas through migrations."""

import asyncio
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import asyncpg
import httpx
import pytest

from tests.integration.conftest import REPO_ROOT, _plain_url

TENANT_TABLES = {
    "alembic_version",
    "items",
    "memberships",
    "projects",
    "statuses",
    "tasks",
    "template_tasks",
    "templates",
}


@pytest.fixture
def alembic(database_url: str, client: httpx.Client):
    """Run the Alembic CLI against the service's database."""

    def run(*arguments: str) -> str:
        result = subprocess.run(
            [sys.executable, "-m", "alembic", *arguments],
            cwd=REPO_ROOT,
            env={**os.environ, "DATABASE_URL": database_url},
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    return run


@pytest.fixture
def migrate_all(database_url: str, client: httpx.Client):
    """Run the deployment command against the service's database."""

    def run() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [Path(sys.executable).with_name("interlace-database-migrate")],
            env={**os.environ, "DATABASE_URL": database_url},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    return run


def _query(database_url: str, query: str, *arguments) -> list:
    """Get the first column of each row of the query's result."""

    async def fetch() -> list:
        connection = await asyncpg.connect(_plain_url(database_url))
        try:
            return [row[0] for row in await connection.fetch(query, *arguments)]
        finally:
            await connection.close()

    return asyncio.run(fetch())


def _tables(database_url: str, schema: str) -> set[str]:
    return set(
        _query(
            database_url,
            "SELECT tablename FROM pg_tables WHERE schemaname = $1",
            schema,
        )
    )


def _tenant_schemas(database_url: str) -> set[str]:
    return set(
        _query(
            database_url,
            "SELECT nspname FROM pg_namespace WHERE starts_with(nspname, 'tenant_')",
        )
    )


def _create_tenant(client: httpx.Client) -> str:
    """Create a tenant and return the name of its schema."""
    response = client.post("/tenants", json={"name": f"Tenant {uuid.uuid4()}"})
    assert response.status_code == 201, response.text
    return f"tenant_{uuid.UUID(response.json()['id']).hex}"


def test_schemas_match_models(alembic, client: httpx.Client) -> None:
    """That the migrations produce exactly what the models define.

    ``alembic check`` also fails if the schema isn't at the latest revision.
    """
    alembic("-n", "platform", "check")
    alembic("-n", "tenant", "-x", f"schema={_create_tenant(client)}", "check")


def test_concurrent_tenant_creation(client: httpx.Client, database_url: str) -> None:
    """That tenants created at the same time all get a complete schema."""
    with ThreadPoolExecutor(max_workers=10) as pool:
        schemas = list(pool.map(lambda _: _create_tenant(client), range(10)))

    for schema in schemas:
        assert _tables(database_url, schema) == TENANT_TABLES
        assert _query(
            database_url, f'SELECT version_num FROM "{schema}".alembic_version'
        )


def test_failed_tenant_creation_leaves_no_schema(
    client: httpx.Client, database_url: str
) -> None:
    """That the migrated schema is rolled back if registering the tenant fails."""
    name = f"Tenant {uuid.uuid4()}"
    assert client.post("/tenants", json={"name": name}).status_code == 201
    before = _tenant_schemas(database_url)

    assert client.post("/tenants", json={"name": name}).status_code == 409

    assert _tenant_schemas(database_url) == before


def test_tenants_migrate_independently(
    alembic, client: httpx.Client, database_url: str
) -> None:
    """That migrating one tenant leaves the others alone."""
    migrated, other = _create_tenant(client), _create_tenant(client)

    alembic("-n", "tenant", "-x", f"schema={migrated}", "downgrade", "base")
    assert _tables(database_url, migrated) == {"alembic_version"}
    assert _tables(database_url, other) == TENANT_TABLES

    alembic("-n", "tenant", "-x", f"schema={migrated}", "upgrade", "head")
    assert _tables(database_url, migrated) == TENANT_TABLES


def test_migrate_all(
    alembic, migrate_all, client: httpx.Client, database_url: str
) -> None:
    """That the deployment command upgrades every tenant that is behind."""
    schemas = [_create_tenant(client) for _ in range(2)]
    for schema in schemas:
        alembic("-n", "tenant", "-x", f"schema={schema}", "downgrade", "base")

    result = migrate_all()

    assert result.returncode == 0, result.stdout
    for schema in schemas:
        assert _tables(database_url, schema) == TENANT_TABLES


def test_migrate_all_continues_after_tenant_failure(
    alembic, migrate_all, client: httpx.Client, database_url: str
) -> None:
    """That one failing tenant is reported without holding back the others."""
    before, broken, after = [_create_tenant(client) for _ in range(3)]
    for schema in (before, after):
        alembic("-n", "tenant", "-x", f"schema={schema}", "downgrade", "base")
    # Without its revision, the migrations try to create tables that already exist.
    _query(database_url, f'DROP TABLE "{broken}".alembic_version')

    try:
        result = migrate_all()

        assert result.returncode == 1, result.stdout
        assert f"{broken}: FAILED" in result.stdout
        assert f"tenants failed: {broken}\n" in result.stdout
        assert _tables(database_url, before) == TENANT_TABLES
        assert _tables(database_url, after) == TENANT_TABLES
        assert _tables(database_url, broken) == TENANT_TABLES - {"alembic_version"}
    finally:
        # The database is shared between tests.
        alembic("-n", "tenant", "-x", f"schema={broken}", "stamp", "head")

    assert migrate_all().returncode == 0


def test_migrate_all_stops_after_platform_failure(
    alembic, migrate_all, client: httpx.Client, database_url: str
) -> None:
    """That no tenants are upgraded if the platform can't be."""
    schema = _create_tenant(client)
    alembic("-n", "tenant", "-x", f"schema={schema}", "downgrade", "base")
    version_table = "platform.alembic_version"
    [revision] = _query(database_url, f"SELECT version_num FROM {version_table}")
    _query(database_url, f"UPDATE {version_table} SET version_num = 'unknown'")

    try:
        result = migrate_all()

        assert result.returncode == 1, result.stdout
        assert "platform: FAILED" in result.stdout
        assert _tables(database_url, schema) == {"alembic_version"}
    finally:
        _query(database_url, f"UPDATE {version_table} SET version_num = $1", revision)

    assert migrate_all().returncode == 0
    assert _tables(database_url, schema) == TENANT_TABLES
