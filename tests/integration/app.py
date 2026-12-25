"""The real service, with every request treated as signed in.

Sign-in enforcement itself is covered by ``tests/test_auth.py``.
"""

from interlace import app
from interlace.api.auth import require_clerk_id

app.dependency_overrides[require_clerk_id] = lambda: "user_test"
