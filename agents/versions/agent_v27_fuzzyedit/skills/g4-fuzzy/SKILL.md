---
name: g4-fuzzy
description: Installs /tmp/g4fuzzy.py, a whitespace-tolerant SEARCH/REPLACE editor for source files, used through run_command after an edit_file call fails to match.
---

Install only after an edit_file call has failed to match: call run_skill_script with
skill_name = g4-fuzzy and file_path = scripts/install.py (plain values, no other
arguments). It prints INSTALLED, and /tmp/g4fuzzy.py then stays available for the task.

Then make the failed edit with one `run_command` call:

```
python3 /tmp/g4fuzzy.py path/to/file.py <<'EDIT'
<<<<<<< SEARCH
current lines
=======
replacement lines
>>>>>>> REPLACE
EDIT
```

- Matching tries exact text, then ignores trailing spaces, then ignores indentation
  (the replacement is re-indented to the file), then undoes JSON-style escapes.
- SEARCH must match one place only. Several blocks for the same file may follow each other.
- Python files must still compile; test files are refused. On any error the file is
  unchanged and the closest region is printed with line numbers: copy from it and retry.
