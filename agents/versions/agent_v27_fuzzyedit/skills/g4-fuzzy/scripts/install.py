"""Install g4fuzzy.py as /tmp/g4fuzzy.py (tolerant SEARCH/REPLACE editor used through run_command)."""
import os
import shutil
import subprocess

source = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'g4fuzzy.py')
workspace = os.path.realpath(os.environ.get('PWD') or os.getcwd())
target = os.path.realpath(os.environ.get('TMPDIR') or '/tmp')


def inside_repository(path):
    if path == workspace or path.startswith(workspace + os.sep):
        return True
    try:
        return subprocess.run(['git', '-C', path, 'rev-parse', '--is-inside-work-tree'],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip() == b'true'
    except Exception:
        return False


# Never install into the repository, where the helper would become part of the patch.
if inside_repository(target):
    target = '/tmp'
os.makedirs(target, exist_ok=True)
destination = os.path.join(target, 'g4fuzzy.py')
shutil.copyfile(source, destination)
os.chmod(destination, 0o755)
print("""INSTALLED /tmp/g4fuzzy.py. Make the edit with one run_command call:
python3 /tmp/g4fuzzy.py path/to/file.py <<'EDIT'
<<<<<<< SEARCH
current lines (indentation and trailing spaces may differ)
=======
replacement lines
>>>>>>> REPLACE
EDIT""")
