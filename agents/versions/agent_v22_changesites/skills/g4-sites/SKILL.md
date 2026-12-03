---
name: g4-sites
description: Read-only check of the current diff that lists other places in the repository that may need the same change.
---

Call run_skill_script once, after your source edit and before submit_patch, with
skill_name = g4-sites and file_path = scripts/sites.py (plain values, no other arguments).

It changes nothing. It prints up to three short lists of non-test code:

- SAME_OLD_CODE: a line you replaced still appears unchanged elsewhere.
- OLD_NAMES: a name you removed is still used elsewhere.
- CALLERS: calls to a function whose def line you changed.

Update a listed site only if the issue needs the same change there. If it prints
NO_OTHER_SITES, go on to submit_patch.
