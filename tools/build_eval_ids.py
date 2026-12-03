"""Build the Kaggle L4 evaluation notebook for one agent bundle.

usage: build_eval_ids.py <bundle_dir> <kernel-slug> <title> <unused> '<json id list>' [guard_hours=3.5]
"""
import json
import random
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
bundle_dir, slug, title = root / sys.argv[1], sys.argv[2], sys.argv[3]
n_extra = 0
bundle = {p.relative_to(bundle_dir).as_posix(): p.read_text(encoding='utf-8')
          for p in sorted(bundle_dir.rglob('*')) if p.is_file()}
# The 16 tasks the public "Direct Code Verifier" notebook ran on 4xL4, so results are comparable.
ref = ('fastapi_15785 rich_3468 requests_6592 fastapi_14482 rich_3882 fastapi_15588 rich_3521 requests_7315 '
       'fastapi_14303 rich_4006 fastapi_15763 rich_3063 fastapi_14851 fastapi_14430 rich_3480 fastapi_14419').split()
tasks = [json.loads(line) for line in open(root / 'data' / 'comp_data' / 'tasks.jsonl', encoding='utf-8')]
rng = random.Random(2026)
pool = [t['instance_id'] for t in tasks if t['instance_id'] not in ref]
rng.shuffle(pool)
by_repo = {}
for i in pool:
    by_repo.setdefault(i.split('_')[0], []).append(i)
extra = []
while len(extra) < n_extra:
    for repo in ('requests', 'rich', 'fastapi'):
        if by_repo.get(repo) and len(extra) < n_extra:
            extra.append(by_repo[repo].pop())
ids = json.loads(sys.argv[5])
code = (root / 'tools' / 'eval_cell.py').read_text(encoding='utf-8')
code = (code.replace('__BUNDLE_FILES__', repr(bundle)).replace('__TASK_IDS__', repr(ids))
        .replace('__MAX_RUN_SECONDS__', str(int(float(sys.argv[6] if len(sys.argv) > 6 else 3.5) * 3600))))
compile(code, 'eval_cell', 'exec')
out = root / 'kaggle' / 'kernels' / slug
out.mkdir(parents=True, exist_ok=True)
nb = {'cells': [{'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
                 'source': code.splitlines(keepends=True)}],
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                   'language_info': {'name': 'python'}},
      'nbformat': 4, 'nbformat_minor': 5}
(out / f'{slug}.ipynb').write_text(json.dumps(nb), encoding='utf-8')
meta = {'id': f'malikhammadfarooq/{slug}', 'title': title, 'code_file': f'{slug}.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': True,
        'enable_tpu': False, 'enable_internet': False, 'keywords': [],
        'dataset_sources': ['metric/gemma-4-developer-agent-wheelhouse'], 'kernel_sources': [],
        'competition_sources': ['gemma-4-developer-agent'],
        'model_sources': ['google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2'],
        'docker_image': 'gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461',
        'machine_shape': 'NvidiaL4'}
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
print(len(ids), 'tasks:', ids)
