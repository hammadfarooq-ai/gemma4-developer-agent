"""g4-impact: run the existing tests that touch the changed source and report true regressions.

Read-mostly helper (stdlib only). Steps:
1. Find changed non-test source files (git diff against the task baseline + new files).
2. Pick up to 3 existing test files that import a changed module or name a changed function.
3. Run them once with a hard time limit (same pytest flags as the grader).
4. For failing tests, put the ORIGINAL source back for a few seconds, rerun only those tests,
   then restore the edited files. A test that fails with the edit but passes without it is a
   REGRESSION. A test that fails both ways is pre-existing and is ignored.
The edited files are copied to /tmp/g4impact_backup first and are always written back.
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import time

WS = os.environ.get('G4IMPACT_WS', '/workspace')  # override only for offline tests
BACKUP = '/tmp/g4impact_backup'
RUN1_LIMIT = 30
RUN2_LIMIT = 15
MAX_FILES = 3
MAX_RERUN_IDS = 8  # must not exceed --maxfail, or unreached ids would look like regressions
TEST_CONFIG = ('conftest.py', 'pytest.ini', 'pyproject.toml', 'setup.cfg', 'tox.ini')
PYTEST_FLAGS = ['-p', 'no:anyio', '-p', 'no:cacheprovider', '-o', 'timeout=0',
                '-o', 'norecursedirs=.* build dist venv', '-o', 'python_classes=Test* *Test',
                '-q', '-rf', '--no-header', '--maxfail=8']


def git(*args):
    r = subprocess.run(['git', '-C', WS] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL)
    return r.returncode, r.stdout.decode('utf-8', 'replace')


def is_test_path(path):
    parts = path.split('/')
    name = parts[-1]
    if name in TEST_CONFIG:
        return True
    if any(p in ('tests', 'test', 'testing') for p in parts[:-1]):
        return True
    return name.startswith('test_') or name.endswith('_test.py')


def base_ref():
    for ref in ('_swegemma_baseline', 'HEAD'):
        code, _ = git('rev-parse', '--verify', '-q', ref)
        if code == 0:
            return ref
    return None


def changed_sources(ref):
    _, tracked = git('diff', '--name-only', ref)
    _, new = git('ls-files', '--others', '--exclude-standard')
    tracked = [p for p in tracked.split('\n') if p.endswith('.py') and not is_test_path(p)]
    new = [p for p in new.split('\n') if p.endswith('.py') and not is_test_path(p)
           and not os.path.basename(p).startswith('.adk_exec_')]
    return tracked, new


def changed_names(ref, files):
    _, diff = git('diff', '-U0', ref, '--', *files)
    names = set()
    for line in diff.split('\n'):
        m = re.match(r'^@@.*@@\s*(?:async\s+)?(?:def|class)\s+(\w+)', line)
        if m:
            names.add(m.group(1))
        m = re.match(r'^[+-]\s*(?:async\s+)?(?:def|class)\s+(\w+)', line)
        if m:
            names.add(m.group(1))
    return {n for n in names if len(n) > 3 and not n.startswith('__')}


def module_names(path):
    mod = path[:-3].replace('/', '.')
    if mod.endswith('.__init__'):
        mod = mod[:-9]
    mods = {mod}
    for prefix in ('src.', 'lib.'):
        if mod.startswith(prefix):
            mods.add(mod[len(prefix):])
    return mods


def select_tests(sources, names):
    _, listed = git('ls-files')
    tests = [p for p in listed.split('\n') if p.endswith('.py') and is_test_path(p)
             and os.path.basename(p) not in TEST_CONFIG and os.path.basename(p) != '__init__.py']
    mods = set()
    stems = set()
    for s in sources:
        mods |= module_names(s)
        stem = os.path.basename(s)[:-3]
        if stem != '__init__':
            stems.add(stem)
    mod_pats = [re.compile(r'(?:from|import)\s+' + re.escape(m) + r'\b') for m in mods]
    name_pats = [re.compile(r'\b' + re.escape(n) + r'\b') for n in names]
    scored = []
    for t in tests:
        try:
            with open(os.path.join(WS, t), encoding='utf-8', errors='replace') as fh:
                text = fh.read(400000)
        except OSError:
            continue
        score = 0
        if any(p.search(text) for p in mod_pats):
            score += 3
        score += 2 * min(3, sum(1 for p in name_pats if p.search(text)))
        if any(st in os.path.basename(t) for st in stems):
            score += 1
        if score >= 2:
            scored.append((-score, len(t), t))
    scored.sort()
    return [t for _, _, t in scored[:MAX_FILES]]


def run_pytest(targets, limit):
    env = dict(os.environ, PYTHONSAFEPATH='1', PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
    cmd = [sys.executable, '-s', '-m', 'pytest'] + list(targets) + PYTEST_FLAGS
    proc = subprocess.Popen(cmd, cwd=WS, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=limit)
        timed_out = False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        out, _ = proc.communicate()
        timed_out = True
    text = (out or b'').decode('utf-8', 'replace')
    failed = []
    for line in text.split('\n'):
        m = re.match(r'^(?:FAILED|ERROR)\s+(\S+::\S+)', line)
        if m and m.group(1) not in failed:
            failed.append(m.group(1))
    summary = ''
    for line in reversed(text.strip().split('\n')):
        if re.search(r'\d+ (passed|failed|error)|no tests ran|error', line):
            summary = line.strip()
            break
    return proc.returncode, failed, summary, timed_out, text


def baseline_rerun(ref, tracked, node_ids):
    saved = {}
    os.makedirs(BACKUP, exist_ok=True)
    for p in tracked:
        full = os.path.join(WS, p)
        if os.path.exists(full):
            with open(full, 'rb') as fh:
                saved[p] = fh.read()
            dst = os.path.join(BACKUP, p.replace('/', '__'))
            with open(dst, 'wb') as fh:
                fh.write(saved[p])
    try:
        for p in tracked:
            r = subprocess.run(['git', '-C', WS, 'show', ref + ':' + p], stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL)
            full = os.path.join(WS, p)
            if r.returncode == 0:
                with open(full, 'wb') as fh:
                    fh.write(r.stdout)
            elif os.path.exists(full):
                os.remove(full)
        return run_pytest(node_ids, RUN2_LIMIT)
    finally:
        for p, data in saved.items():
            full = os.path.join(WS, p)
            os.makedirs(os.path.dirname(full) or WS, exist_ok=True)
            with open(full, 'wb') as fh:
                fh.write(data)
        _, still = git('diff', '--name-only', ref)
        still = set(still.split('\n'))
        missing = [p for p in saved if p not in still]
        if missing:
            print('WARNING: edit restore check failed for', ', '.join(missing),
                  '- copies are in', BACKUP)
        else:
            shutil.rmtree(BACKUP, ignore_errors=True)


def main():
    start = time.time()
    if not os.path.isdir(os.path.join(WS, '.git')):
        print('NO_REPO: /workspace is not a git repository; skip this check and submit.')
        return
    ref = base_ref()
    if ref is None:
        print('NO_BASELINE: skip this check and submit.')
        return
    tracked, new = changed_sources(ref)
    if not tracked and not new:
        print('NO_SOURCE_EDIT: no changed source file yet. Edit the source first.')
        return
    names = changed_names(ref, tracked) if tracked else set()
    tests = select_tests(tracked + new, names)
    print('CHANGED:', ', '.join(tracked + new))
    if not tests:
        print('NO_TESTS: no existing test file uses the changed code. Submit your patch.')
        return
    print('EXISTING TESTS RUN:', ', '.join(tests))
    code, failed, summary, timed_out, text = run_pytest(tests, RUN1_LIMIT)
    if summary:
        print('RESULT:', summary)
    if timed_out and not failed:
        print('TIMEOUT: tests did not finish in %d s. Treat as no evidence; submit.' % RUN1_LIMIT)
        return
    if code == 0 and not failed:
        print('NO_REGRESSION: existing tests pass with your edit. Submit your patch.')
        return
    if not failed:
        print('COLLECTION_PROBLEM (exit %s), last lines:' % code)
        print('\n'.join(text.strip().split('\n')[-12:]))
        print('If this is an ImportError/SyntaxError in a file you edited, fix it; otherwise submit.')
        return
    ids = failed[:MAX_RERUN_IDS]
    code2, failed2, _, timed_out2, _ = baseline_rerun(ref, tracked, ids)
    if timed_out2:
        print('UNCHECKED: %d failing tests; the check without your edit timed out:' % len(ids))
        for i in ids:
            print('  ' + i)
        print('Read one failure only if it concerns the code you changed; otherwise submit.')
        return
    regress = [i for i in ids if i not in failed2] if failed2 or code2 == 0 else []
    if code2 not in (0, 1) and not failed2:
        regress = []
    pre = [i for i in ids if i not in regress]
    if pre:
        print('PRE_EXISTING (also fail without your edit; ignore): %d' % len(pre))
    if not regress:
        print('NO_REGRESSION: every failure also happens without your edit. Submit your patch.')
        return
    print('REGRESSION: these existing tests pass WITHOUT your edit and FAIL WITH it:')
    for i in regress:
        print('  ' + i)
    print('Rerun one with: python3 -m pytest "%s" -x -q -p no:anyio -o timeout=0 2>&1 | tail -n 30'
          % regress[0])
    print('Unless the test asserts the old behaviour that the issue asks to change, '
          'make one repair that keeps the issue fix and keeps these tests passing, then submit.')
    print('(checked in %.0f s; your edits are back in place)' % (time.time() - start))


if __name__ == '__main__':
    main()
