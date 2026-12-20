"""The real service, with every request treated as signed in.

Sign-in enforcement itself is covered by ``tests/test_auth.py``.
"""

from interlace import app
from interlace.api.auth import require_user

app.dependency_overrides[require_user] = lambda: "user_test"
