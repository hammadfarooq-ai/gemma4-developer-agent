"""Read-only change-site check: list non-test code that may need the same change as the diff."""
import keyword
import re
import subprocess

MAX_LINES = 8
MAX_QUERIES = 6
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
DEF = re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)")
COMMON = {"self", "None", "True", "False", "return", "args", "kwargs", "value", "name", "data", "print"}


def git(*args):
    try:
        done = subprocess.run(
            ["git", "-c", "core.quotepath=off", "--no-pager"] + list(args),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            universal_newlines=True, errors="replace", timeout=10,
        )
    except Exception:
        return ""
    return done.stdout or ""


def is_test(path):
    parts = path.lower().split("/")
    base = parts[-1]
    return (any(p in ("tests", "test", "testing") for p in parts[:-1])
            or base.startswith("test_") or base.endswith("_test.py") or base == "conftest.py")


def parse_diff(text):
    removed, added, files = [], [], set()
    current = None
    for line in text.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
            if current and is_test(current):
                current = None
            if current:
                files.add(current)
        elif line.startswith("--- ") or current is None:
            continue
        elif line.startswith("-"):
            removed.append(line[1:])
        elif line.startswith("+"):
            added.append(line[1:])
    return removed, added, files


def grep(fixed, word=False):
    args = ["grep", "-n", "-I", "-F"] + (["-w"] if word else []) + ["-e", fixed, "--", "*.py"]
    rows = []
    for row in git(*args).splitlines():
        path = row.split(":", 1)[0]
        if not is_test(path):
            rows.append(row[:150])
    return rows


def section(title, queries, word, seen, skip=lambda row: False):
    out = []
    for query in queries[:MAX_QUERIES]:
        for row in grep(query, word):
            if row not in seen and not skip(row):
                seen.add(row)
                out.append(row)
    if out:
        print(title)
        print("\n".join(out[:MAX_LINES]))
        if len(out) > MAX_LINES:
            print("... %d more" % (len(out) - MAX_LINES))
    return bool(out)


def main():
    removed, added, files = parse_diff(git("diff", "--no-color", "--no-ext-diff", "-U0", "HEAD", "--", "*.py"))
    if not files:
        print("NO_SOURCE_DIFF: no tracked non-test Python file is changed yet.")
        return
    added_text = "\n".join(added)
    old_lines = []
    for line in removed:
        text = line.strip()
        if len(text) >= 12 and not text.startswith("#") and text not in added_text and text not in old_lines:
            old_lines.append(text)
    added_names = set(IDENT.findall(added_text))
    old_names = []
    for line in removed:
        for name in IDENT.findall(line.split("#", 1)[0]):
            if (name not in added_names and name not in COMMON and not keyword.iskeyword(name)
                    and name not in old_names):
                old_names.append(name)
    changed_defs = []
    for line in removed:
        match = DEF.match(line)
        if match and match.group(1) not in changed_defs:
            changed_defs.append(match.group(1))

    seen = set()
    found = section("SAME_OLD_CODE", old_lines, False, seen)
    found = section("OLD_NAMES", old_names, True, seen) or found

    def not_a_call(row):
        code = row.split(":", 2)[-1].strip()
        return bool(DEF.match(code)) or code.startswith(("import ", "from "))

    found = section("CALLERS", changed_defs, True, seen, not_a_call) or found
    if found:
        print("Update a listed site only if the issue needs the same change there.")
    else:
        print("NO_OTHER_SITES")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("NO_OTHER_SITES (check skipped: %s)" % type(exc).__name__)
