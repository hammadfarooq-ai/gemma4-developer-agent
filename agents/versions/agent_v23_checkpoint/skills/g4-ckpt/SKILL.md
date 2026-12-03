---
name: g4-ckpt
description: Installs /tmp/g4ckpt.py, which runs a targeted test and keeps a checkpoint of the last source edits that passed it.
---

Install once per task: call run_skill_script with skill_name = g4-ckpt and
file_path = scripts/install.py (plain values, no other arguments). It prints INSTALLED,
and /tmp/g4ckpt.py then stays available for the whole task.

- `python3 /tmp/g4ckpt.py test tests/test_target.py -x -q -k name -p no:anyio -o timeout=0`
  runs that one test file and prints the last 25 lines and PYTEST_EXIT. When the test
  passes and you have a source edit, it saves a checkpoint (CHECKPOINT_SAVED #n).
- When a later run fails after an earlier one passed, it prints a WARNING.
  `python3 /tmp/g4ckpt.py restore` then puts the last passing source edits back.
- `python3 /tmp/g4ckpt.py status` lists checkpoints.

Checkpoints live outside the repository and never become part of the patch.
