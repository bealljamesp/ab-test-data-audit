"""Smoke test: the package imports and exposes a version string.

Run: pytest tests/test_package.py
Output: [paste the exact pytest output here after running it]
"""

from ab_audit import __version__


def test_version_is_a_string():
    assert isinstance(__version__, str)
    assert __version__ == "0.1.0"
