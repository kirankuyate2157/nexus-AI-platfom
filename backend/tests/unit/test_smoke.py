"""Smoke test: the skeleton must import and be runnable before any feature code.

This is the T0.1 acceptance check: `make check` works on an empty skeleton.
"""

import app


def test_app_package_imports() -> None:
    """The app package exists and is importable."""
    assert app is not None
