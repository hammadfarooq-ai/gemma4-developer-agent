---
name: g4-impact
description: Runs the existing tests that use the code you changed and lists only real regressions (tests that pass without your edit and fail with it).
---

Call once, after your edit and your targeted test: run_skill_script with skill_name = g4-impact
and file_path = scripts/impact.py (plain values, no other arguments).

It finds up to 3 existing test files that import a changed module or name a changed function,
runs them (30 s limit), and reruns any failures without your edit (15 s limit) to tell real
regressions from pre-existing failures. Your edits are always put back. It prints one of:
NO_REGRESSION, NO_TESTS, TIMEOUT, UNCHECKED, COLLECTION_PROBLEM or REGRESSION.
It never changes the patch.
