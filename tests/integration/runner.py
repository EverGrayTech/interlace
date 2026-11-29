"""Translate a YAML manifest of REST steps into live HTTP calls.

A manifest looks like::

    description: What this scenario proves.
    steps:
      - name: Create the client
        request: POST /tenants
        body: {name: Acme}
        expect:
          status: 201
          body: {name: Acme}
        save: {tenant: id}

      - name: Create a project for them
        request: POST /tenants/${tenant}/projects
        body: {name: Annual Gala}
        expect: {status: 201}

* ``save`` stores fields of the response body under a name; later steps refer
  to it as ``${name}`` in the path or anywhere in the body.
* ``expect.status`` is required.
* ``expect.body`` is a subset match: every key given must match, extra keys in
  the response are ignored. For a list response, every expected item must
  match some item in the list.
* ``expect.count`` asserts the length of a list response.
"""

from pathlib import Path
from string import Template
from typing import Any

import httpx
import yaml


def _matches(actual: Any, expected: Any) -> bool:
    """Whether actual contains everything described by expected."""
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual and _matches(actual[key], value)
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return isinstance(actual, list) and all(
            any(_matches(item, e) for item in actual) for e in expected
        )
    return actual == expected


def _substitute(value: Any, saved: dict[str, str]) -> Any:
    """Replace ${name} references throughout a nested structure."""
    if isinstance(value, str):
        return Template(value).substitute(saved)
    if isinstance(value, list):
        return [_substitute(i, saved) for i in value]
    if isinstance(value, dict):
        return {k: _substitute(v, saved) for k, v in value.items()}
    return value


def run_manifest(client: httpx.Client, path: Path) -> None:
    """Execute every step in order, failing with context on the first mismatch."""
    saved: dict[str, str] = {}

    manifest = yaml.safe_load(path.read_text())
    for number, step in enumerate(manifest["steps"], start=1):
        label = f"step {number}: {step.get('name', step['request'])}"
        method, path = step["request"].split(maxsplit=1)
        path = _substitute(path, saved)
        body = _substitute(step.get("body"), saved)

        response = client.request(method, path, json=body)

        expect = step.get("expect", {})
        context = f"{label}\n{method} {path} -> {response.status_code}\n{response.text}"

        assert response.status_code == expect["status"], context

        payload = response.json() if response.content else None

        if "count" in expect:
            assert len(payload) == expect["count"], context

        if "body" in expect:
            assert _matches(payload, _substitute(expect["body"], saved)), (
                f"{context}\nexpected (subset): {expect['body']}"
            )

        for name, field in step.get("save", {}).items():
            saved[name] = payload[field]
