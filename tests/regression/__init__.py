"""Regression test catalog.

Per ``docs/standards/test-discipline.md`` §11.2: any behavior ever broken
(found by AI self-review, user, QA, or flaky-turned-real test) gets a
dedicated test pinning the exact behavior here.

File naming: ``test_<short_id>.py``. ``<short_id>`` mirrors the ticket /
commit SHA / one-word symptom (e.g. ``test_chip_fly_overlay_resize.py``).
Each file should:

1. Reproduce the bug minimally
2. Assert the *fixed* behavior (the test would fail on the broken commit)
3. Reference the originating commit / issue in the docstring

The first file lands together with the next discovered regression.
"""
