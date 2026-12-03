"""Whitespace-tolerant SEARCH/REPLACE editor for source files (stdlib only).

Usage (through run_command, from the repository root):
    python3 /tmp/g4fuzzy.py path/to/file.py <<'EDIT'
    <<<<<<< SEARCH
    current lines
    =======
    replacement lines
    >>>>>>> REPLACE
    EDIT

Matching ladder for each block, first unique match wins:
  1. exact text
  2. line by line, ignoring trailing whitespace
  3. line by line, ignoring indentation (the replacement is re-indented by the
     same offset) and blank lines at the edges of SEARCH
  4. steps 1-3 again with JSON-style escapes undone (\\\\ -> \\, \\" -> ", \\n inside a
     single line -> newline)
All blocks are applied or none. Python files must still compile. Test files and
paths outside the repository are refused. On failure the file is unchanged and the
closest region is printed with line numbers.
"""
import difflib
import os
import re
import sys

TEST_RE = re.compile(r'(^|/)(tests?/|conftest\.py$|test_[^/]*\.py$|[^/]*_test\.py$|pytest\.ini$|tox\.ini$|setup\.cfg$|pyproject\.toml$)')


def fail(msg):
    print('NOT_APPLIED: ' + msg)
    sys.exit(1)


def parse_blocks(text):
    blocks = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith('<<<<<<<'):
            search, repl = [], []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('======='):
                search.append(lines[i])
                i += 1
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('>>>>>>>'):
                repl.append(lines[i])
                i += 1
            if i >= len(lines):
                fail('block not closed with >>>>>>> REPLACE')
            blocks.append((search, repl))
        i += 1
    return blocks


def indent_of(line):
    return line[:len(line) - len(line.lstrip(' \t'))]


def find_windows(flines, slines, key):
    n = len(slines)
    target = [key(s) for s in slines]
    hits = []
    for start in range(0, len(flines) - n + 1):
        if all(key(flines[start + k]) == target[k] for k in range(n)):
            hits.append(start)
    return hits


def reindent(repl, search, window):
    first_s = next((s for s in search if s.strip()), '')
    first_f = next((f for f in window if f.strip()), '')
    s_ind, f_ind = indent_of(first_s), indent_of(first_f)
    out = []
    for line in repl:
        if not line.strip():
            out.append('')
            continue
        ind = indent_of(line)
        if ind.startswith(s_ind):
            new_ind = f_ind + ind[len(s_ind):]
        else:  # dedented below the SEARCH base: shorten the file base by the same amount
            new_ind = f_ind[:max(0, len(f_ind) - (len(s_ind) - len(ind)))]
        out.append(new_ind + line.lstrip(' \t'))
    return out


def unescape(lines):
    joined = '\n'.join(lines)
    joined = joined.replace('\\\\', '\x00').replace('\\"', '"').replace("\\'", "'")
    if '\n' not in joined.strip('\n'):
        joined = joined.replace('\\n', '\n')
    return joined.replace('\x00', '\\').split('\n')


def apply_block(content_lines, search, repl, eol):
    """content_lines: list of lines without line endings. Returns (new_lines, mode) or raises."""
    if not any(s.strip() for s in search):
        raise ValueError('empty SEARCH; use write_file for a new file')
    attempts = [(search, repl, '')]
    us, ur = unescape(search), unescape(repl)
    if us != search or ur != repl:
        attempts.append((us, ur, ' after undoing escapes'))
    for s, r, note in attempts:
        # 1. exact (multi-line text match)
        text = '\n'.join(content_lines)
        stext = '\n'.join(s)
        cnt = text.count(stext)
        if cnt == 1:
            pre, post = text.split(stext)
            return (pre + '\n'.join(r) + post).split('\n'), 'exact' + note
        if cnt > 1:
            raise LookupError('SEARCH occurs %d times%s; add one more distinctive line' % (cnt, note))
        # 2. trailing whitespace ignored
        hits = find_windows(content_lines, s, lambda x: x.rstrip())
        mode = 'trailing-space tolerant'
        trimmed = s
        if not hits:
            # 3. indentation ignored, edge blank lines dropped
            trimmed = list(s)
            while trimmed and not trimmed[0].strip():
                trimmed.pop(0)
            while trimmed and not trimmed[-1].strip():
                trimmed.pop()
            hits = find_windows(content_lines, trimmed, lambda x: x.strip())
            mode = 'indent tolerant'
        if len(hits) > 1:
            raise LookupError('SEARCH matches %d places%s (lines %s); add one more distinctive line'
                              % (len(hits), note, ', '.join(str(h + 1) for h in hits[:6])))
        if len(hits) == 1:
            start = hits[0]
            window = content_lines[start:start + len(trimmed)]
            new = reindent(r, trimmed, window) if mode == 'indent tolerant' else r
            return content_lines[:start] + new + content_lines[start + len(trimmed):], mode + note
    raise KeyError('no match')


def closest(content_lines, search):
    s = [x for x in search if x.strip()]
    if not s:
        return ''
    n = len(s)
    want = '\n'.join(x.strip() for x in s)
    best, best_i = 0.0, 0
    for i in range(0, max(1, len(content_lines) - n + 1)):
        got = '\n'.join(x.strip() for x in content_lines[i:i + n])
        r = difflib.SequenceMatcher(None, want, got).quick_ratio()
        if r > best:
            r = difflib.SequenceMatcher(None, want, got).ratio()
            if r > best:
                best, best_i = r, i
    lo, hi = max(0, best_i - 2), min(len(content_lines), best_i + n + 2)
    shown = ['%5d| %s' % (k + 1, content_lines[k]) for k in range(lo, hi)][:16]
    return 'closest region (similarity %.2f), copy from it:\n' % best + '\n'.join(shown)


def main():
    if len(sys.argv) != 2:
        fail('usage: python3 /tmp/g4fuzzy.py path/to/file.py <<\'EDIT\' ... EDIT')
    root = os.path.realpath(os.getcwd())
    path = os.path.realpath(sys.argv[1])
    rel = os.path.relpath(path, root).replace(os.sep, '/')
    if rel.startswith('..'):
        fail('path is outside the repository: ' + sys.argv[1])
    if TEST_RE.search(rel):
        fail('refusing to edit a test or test-config file: ' + rel)
    if not os.path.isfile(path):
        fail('file not found: ' + rel + ' (use write_file for a new file)')
    blocks = parse_blocks(sys.stdin.read())
    if not blocks:
        fail('no <<<<<<< SEARCH / ======= / >>>>>>> REPLACE block on stdin')
    with open(path, 'r', encoding='utf-8', newline='') as fh:
        original = fh.read()
    eol = '\r\n' if '\r\n' in original else '\n'
    ends_nl = original.endswith(('\n', '\r'))
    lines = original.replace('\r\n', '\n').split('\n')
    if ends_nl:
        lines = lines[:-1]
    modes = []
    for idx, (search, repl) in enumerate(blocks, 1):
        try:
            lines, mode = apply_block(lines, search, repl, eol)
            modes.append(mode)
        except KeyError:
            fail('block %d: SEARCH not found in %s\n%s' % (idx, rel, closest(lines, search)))
        except (LookupError, ValueError) as exc:
            fail('block %d: %s' % (idx, exc))
    new_text = eol.join(lines) + (eol if ends_nl else '')
    if new_text == original:
        fail('the edit changes nothing')
    if path.endswith('.py'):
        try:
            compile(new_text, rel, 'exec')
        except SyntaxError as exc:
            fail('the edit would break Python syntax at line %s: %s' % (exc.lineno, exc.msg))
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(new_text)
    diff = list(difflib.unified_diff(original.replace('\r\n', '\n').split('\n'), new_text.replace('\r\n', '\n').split('\n'),
                                     'a/' + rel, 'b/' + rel, n=1, lineterm=''))
    print('APPLIED %d block(s) to %s (%s)' % (len(blocks), rel, ', '.join(modes)))
    print('\n'.join(diff[:40]) + ('\n... diff truncated' if len(diff) > 40 else ''))


if __name__ == '__main__':
    main()
