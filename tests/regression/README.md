# Agent regression test catalog

> Standard: [`docs/standards/test-discipline.md`](../../docs/standards/test-discipline.md) §11

## Why this directory exists

Any behavior that has *ever* been broken — discovered by AI self-review,
the user, QA, or a flaky test that turned out to be a real regression —
gets a dedicated test here that pins the exact behavior so the same fix
cannot silently regress later.

This is the AI-induced-regression firewall. Refactors are constant; tests
are the only durable record of "this used to break, here's the contract".

## File naming

```
tests/regression/test_<short_id>.py
```

`<short_id>` ≈ ticket id, commit SHA prefix, or one-word symptom.
Examples: `test_calculator_compare_q25.py`, `test_chip_overlay_resize.py`.

## SOP for adding a regression test

1. **Reproduce minimally** — strip everything but the failing path
2. **Write a RED test** — assert the *fixed* behavior; verify it fails on the broken code
3. **Apply the fix** — confirm the new test goes green
4. **Run the full suite** — `uv run pytest -v` to verify nothing else broke
5. **PR description** — list 现象 / 根因 / 守护用例路径

## Backfill policy

Already-fixed bugs from R7-R9 should be backfilled into this directory as
they're touched again — don't gate forward progress on a one-shot
backfill sprint, but never let a regression slip through *new* work
without a guarding test (rule R8 + memory
`feedback_regression_test_for_every_break.md`).
