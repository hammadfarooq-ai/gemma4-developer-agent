"""Edit-commit checkpoints for one task (team code, stdlib only).

    python3 /tmp/g4ckpt.py test tests/test_x.py -x -q -k name   # run pytest; save a checkpoint if it passes
    python3 /tmp/g4ckpt.py restore                              # go back to the last passing checkpoint
    python3 /tmp/g4ckpt.py status                               # show checkpoints and whether the tree equals the last one

A checkpoint stores the full text of every changed non-test file in the working tree,
outside the repository, so it never becomes part of the patch.
"""
import hashlib
import json
import os
import subprocess
import sys

STORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.g4ckpt')
INDEX = os.path.join(STORE, 'index.json')
TEST_TIMEOUT = 200
TAIL = 25
USAGE = ('usage: python3 /tmp/g4ckpt.py test <pytest args> | restore | status')


def git(*args, binary=False):
    try:
        done = subprocess.run(['git', '-c', 'core.quotepath=off', '--no-pager'] + list(args),
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        return b'' if binary else ''
    out = done.stdout or b''
    return out if binary else out.decode('utf-8', 'replace')


def is_test(path):
    low = path.lower()
    parts = low.split('/')
    base = parts[-1]
    return (any(p in ('tests', 'test', 'testing') for p in parts[:-1])
            or base.startswith('test_') or base.endswith('_test.py')
            or base in ('conftest.py', 'pytest.ini', 'pyproject.toml', 'setup.cfg', 'tox.ini'))


def changed_files():
    """Changed non-test paths: tracked modifications/deletions and untracked new files."""
    paths = set()
    for line in git('diff', '--name-only', 'HEAD').splitlines():
        if line.strip():
            paths.add(line.strip())
    for line in git('ls-files', '--others', '--exclude-standard').splitlines():
        if line.strip():
            paths.add(line.strip())
    return sorted(p for p in paths if not is_test(p) and not is_cache(p))


def is_cache(path):
    return ('__pycache__/' in path or path.endswith(('.pyc', '.pyo')) or '.g4ckpt' in path
            or path.startswith(('.pytest_cache/', '.mypy_cache/', '.ruff_cache/'))
            or path.startswith('.adk_exec_'))


def snapshot():
    state = {}
    for path in changed_files():
        if os.path.isfile(path):
            with open(path, 'rb') as handle:
                state[path] = handle.read()
        else:
            state[path] = None  # deleted
    return state


def digest(state):
    h = hashlib.sha256()
    for path in sorted(state):
        h.update(path.encode('utf-8', 'replace') + b'\0')
        h.update(b'<deleted>' if state[path] is None else state[path])
        h.update(b'\0')
    return h.hexdigest()[:16]


def load_index():
    try:
        with open(INDEX, encoding='utf-8') as handle:
            return json.load(handle)
    except Exception:
        return []


def save_index(index):
    os.makedirs(STORE, exist_ok=True)
    with open(INDEX, 'w', encoding='utf-8') as handle:
        json.dump(index, handle)


def save_checkpoint(state, command):
    index = load_index()
    key = digest(state)
    if index and index[-1]['digest'] == key:
        return len(index), False
    number = len(index) + 1
    folder = os.path.join(STORE, str(number))
    os.makedirs(folder, exist_ok=True)
    files = {}
    for i, (path, data) in enumerate(sorted(state.items())):
        if data is None:
            files[path] = None
            continue
        name = os.path.join(folder, '%d.bin' % i)
        with open(name, 'wb') as handle:
            handle.write(data)
        files[path] = name
    index.append({'digest': key, 'files': files, 'command': command})
    save_index(index)
    return number, True


def tail(text, count):
    lines = text.rstrip('\n').split('\n')
    return '\n'.join(lines[-count:])


def cmd_test(args):
    if not args:
        return 'NOT_RUN: give the pytest arguments, e.g. tests/test_x.py -x -q -k name', 2
    if not any(a.endswith('.py') or '::' in a for a in args):
        return 'NOT_RUN: name one test file (bare or full-suite pytest runs are not allowed)', 2
    command = [sys.executable, '-m', 'pytest'] + list(args)
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=TEST_TIMEOUT)
        output = (done.stdout or b'').decode('utf-8', 'replace')
        code = done.returncode
    except subprocess.TimeoutExpired as err:
        output = ((err.stdout or b'').decode('utf-8', 'replace')
                  + '\n[g4ckpt] pytest stopped after %d s' % TEST_TIMEOUT)
        code = 124
    except Exception as err:  # noqa: BLE001
        return 'NOT_RUN: %s' % err, 2
    lines = [tail(output, TAIL), '', 'PYTEST_EXIT=%d' % code]
    state = snapshot()
    index = load_index()
    if code == 0 and state:
        number, new = save_checkpoint(state, ' '.join(args))
        lines.append('CHECKPOINT_SAVED #%d (%d file%s)' % (number, len(state), '' if len(state) == 1 else 's')
                     if new else 'CHECKPOINT_UNCHANGED #%d' % number)
    elif code == 0:
        lines.append('NO_CHECKPOINT: the tree has no source edit yet')
    elif index and index[-1]['digest'] != digest(state):
        last = index[-1]
        lines.append('WARNING: checkpoint #%d passed `%s`; the current edits fail. '
                     'To go back to it: python3 /tmp/g4ckpt.py restore' % (len(index), last['command']))
    return '\n'.join(lines), code


def cmd_restore():
    index = load_index()
    if not index:
        return 'NO_CHECKPOINT: nothing to restore', 1
    last = index[-1]
    files = last['files']
    current = changed_files()
    for path in current:
        if path in files:
            continue
        tracked = git('ls-files', '--error-unmatch', '--', path).strip()
        if tracked:
            git('checkout', 'HEAD', '--', path)
        elif os.path.isfile(path):
            os.remove(path)
    for path, stored in files.items():
        if stored is None:
            if os.path.isfile(path):
                os.remove(path)
            continue
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(stored, 'rb') as source, open(path, 'wb') as target:
            target.write(source.read())
    ok = digest(snapshot()) == last['digest']
    stat = git('diff', '--stat', 'HEAD')
    return ('RESTORED #%d%s\n%s' % (len(index), '' if ok else ' (tree differs slightly; check git diff)',
                                    tail(stat, 15) if stat else '(empty diff)')), 0


def cmd_status():
    index = load_index()
    if not index:
        return 'NO_CHECKPOINT', 0
    same = digest(snapshot()) == index[-1]['digest']
    rows = ['#%d passed `%s` (%d files)' % (i + 1, row['command'], len(row['files']))
            for i, row in enumerate(index)]
    rows.append('TREE_EQUALS_LAST_CHECKPOINT' if same else 'TREE_CHANGED_SINCE_LAST_CHECKPOINT')
    return '\n'.join(rows), 0


def main(argv):
    if not argv:
        return USAGE, 2
    if argv[0] == 'test':
        return cmd_test(argv[1:])
    if argv[0] == 'restore':
        return cmd_restore()
    if argv[0] == 'status':
        return cmd_status()
    return USAGE, 2


if __name__ == '__main__':
    try:
        message, status = main(sys.argv[1:])
    except Exception as err:  # noqa: BLE001  never derail the episode
        message, status = 'G4CKPT_FAILED: %s' % err, 1
    print(message)
    sys.exit(0 if status in (0, 1) else status)
