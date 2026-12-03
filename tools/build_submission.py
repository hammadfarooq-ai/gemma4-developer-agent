"""Build submission.zip and the Kaggle submission notebook for one agent bundle.

usage: build_submission.py <bundle_dir> <kernel-slug> <title>
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

import yaml

root = Path(__file__).resolve().parent.parent
bundle_dir, slug, title = root / sys.argv[1], sys.argv[2], sys.argv[3]
files = {p.relative_to(bundle_dir).as_posix(): p.read_text(encoding='utf-8')
         for p in sorted(bundle_dir.rglob('*')) if p.is_file()}

ALLOWED_EXT = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
KNOWN_TOOLS = {'run_command', 'read_file', 'edit_file', 'write_file', 'get_status', 'submit_patch',
               'get_code_neighbors', 'search_similar_code', 'get_code_subgraph'}
EVAL_KEYS = {'timeout_seconds', 'max_tool_calls', 'max_time_minutes', 'max_turns'}
GEN_KEYS = {'temperature', 'top_p', 'top_k', 'max_output_tokens', 'presence_penalty', 'frequency_penalty',
            'stop_sequences', 'response_mime_type', 'seed', 'thinking_config'}


class Loader(yaml.SafeLoader):
    pass


def include(loader, node):
    rel = loader.construct_scalar(node)
    assert '..' not in Path(rel).parts and not rel.startswith('/'), rel
    assert rel in files, f'missing include {rel}'
    return yaml.load(files[rel], Loader) if rel.endswith(('.yaml', '.yml')) else files[rel]


Loader.add_constructor('!include', include)

assert all(Path(n).suffix in ALLOWED_EXT for n in files), sorted(files)
agent = yaml.load(files['agent.yaml'], Loader)
assert agent['model'] == 'gemma-4-31b-it-qat-w4a16-ct'
assert set(agent['tools']) <= KNOWN_TOOLS and 'submit_patch' in agent['tools'], agent['tools']
# {problem_description} is a real session state variable set by the harness (README 5.1); anything else is an error.
assert not re.search(r'\{(?!problem_description\}|hints\??\})[^{}\n]*\}', agent['instruction']), 'ADK would treat {x} as a state variable'
gen = agent['generate_content_config']
assert set(gen) <= GEN_KEYS and 1 <= gen['max_output_tokens'] <= 32768, gen
assert set(gen['thinking_config']) <= {'thinking_budget', 'include_thoughts'}
evaluation = yaml.safe_load(files['eval_config.yaml'])
assert set(evaluation) == {'evaluation'} and set(evaluation['evaluation']) == EVAL_KEYS, evaluation
ev = evaluation['evaluation']
print('agent tools:', agent['tools'])
print('sampling   :', gen)
print('budget     :', ev)
# 12-hour check: every task at the time cap, plus per-task sandbox overhead and model start-up.
for n_tasks in (120, 129):
    for overhead in (0.5, 0.9):
        hours = (n_tasks * (ev['max_time_minutes'] + overhead) + 15) / 60
        print(f'  worst case {n_tasks} tasks, {overhead} min overhead: {hours:.2f} h')

zip_path = root / 'kaggle' / 'submissions' / slug / 'submission.zip'
zip_path.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in sorted(files):
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
        info.external_attr = 0o100644 << 16
        z.writestr(info, files[name].encode('utf-8'), zipfile.ZIP_DEFLATED)
print('wrote', zip_path, hashlib.sha256(zip_path.read_bytes()).hexdigest()[:16])

cell = f'''import zipfile
from pathlib import Path

# Agent bundle for the Gemma 4 Developer Agent competition. CPU only, internet off.
FILES = {files!r}

out = Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd()
with zipfile.ZipFile(out / 'submission.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for name in sorted(FILES):
        z.writestr(name, FILES[name])
with zipfile.ZipFile(out / 'submission.zip') as z:
    assert z.testzip() is None and 'agent.yaml' in z.namelist()
    print('submission.zip:', z.namelist())
print(FILES['eval_config.yaml'])
'''
compile(cell, 'cell', 'exec')
out = root / 'kaggle' / 'kernels' / slug
out.mkdir(parents=True, exist_ok=True)
nb = {'cells': [{'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
                 'source': cell.splitlines(keepends=True)}],
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                   'language_info': {'name': 'python'}},
      'nbformat': 4, 'nbformat_minor': 5}
(out / f'{slug}.ipynb').write_text(json.dumps(nb), encoding='utf-8')
meta = {'id': f'malikhammadfarooq/{slug}', 'title': title, 'code_file': f'{slug}.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False,
        'enable_tpu': False, 'enable_internet': False, 'keywords': [], 'dataset_sources': [],
        'kernel_sources': [], 'competition_sources': ['gemma-4-developer-agent'], 'model_sources': []}
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
print('notebook at', out)
