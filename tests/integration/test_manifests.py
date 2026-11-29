"""Run each manifest in ``manifests/`` end to end against the live service."""

from pathlib import Path

import httpx
import pytest

from tests.integration.runner import run_manifest

_MANIFESTS = sorted((Path(__file__).parent / "manifests").glob("*.yaml"))


@pytest.mark.parametrize("path", _MANIFESTS, ids=lambda p: p.stem)
def test_manifest(client: httpx.Client, path: Path) -> None:
    """That the scenario described by the manifest behaves as specified."""
    run_manifest(client=client, path=path)
