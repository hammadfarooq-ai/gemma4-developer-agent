import glob, importlib, json, os, re, shutil, subprocess, sys, time, zipfile, collections, traceback
from pathlib import Path

T0 = time.time()
os.environ['LITELLM_LOCAL_MODEL_COST_MAP'] = 'True'
os.environ['TRANSFORMERS_NO_TF'] = '1'
os.environ['VLLM_WORKER_MULTIPROC_METHOD'] = 'spawn'
os.environ['VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS'] = '1'
os.environ['VLLM_ENGINE_READY_TIMEOUT_S'] = '1200'
os.environ['VLLM_NO_USAGE_STATS'] = '1'
os.environ['OTEL_SDK_DISABLED'] = 'true'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'

WORK = Path('/kaggle/working')
BUNDLE_FILES = __BUNDLE_FILES__
TASK_IDS = __TASK_IDS__
MAX_RUN_SECONDS = __MAX_RUN_SECONDS__


def first_dir(pattern, what):
    hits = sorted(glob.glob(pattern, recursive=True))
    if not hits:
        raise FileNotFoundError(what + ' not found: ' + pattern)
    return Path(hits[0]).parent


WHEELHOUSE_DIR = first_dir('/kaggle/input/**/swegemma-*.whl', 'wheelhouse')
DATA_DIR = first_dir('/kaggle/input/**/tasks.jsonl', 'competition data')
MODEL_PATH = None
for cfg in sorted(glob.glob('/kaggle/input/**/config.json', recursive=True)):
    if 'gemma-4-31b-it-qat-w4a16-ct' in cfg:
        MODEL_PATH = Path(cfg).parent
if MODEL_PATH is None:
    raise FileNotFoundError('Gemma model not attached')
print('wheelhouse', WHEELHOUSE_DIR, '| data', DATA_DIR, '| model', MODEL_PATH, flush=True)

for pth_pattern in ('/usr/local/lib/python*/dist-packages/*cutlass*.pth',
                    '/usr/local/lib/python*/site-packages/*cutlass*.pth'):
    for pth in glob.glob(pth_pattern):
        try:
            os.unlink(pth)
        except OSError:
            pass
tmp_whl = Path('/tmp/wheelhouse')
tmp_whl.mkdir(parents=True, exist_ok=True)
for w in WHEELHOUSE_DIR.glob('*.whl'):
    if 'cutlass' in w.name.lower():
        continue
    name = w.name.replace('cu128', '+cu128') if ('cu128' in w.name and '+' not in w.name) else w.name
    target = tmp_whl / name
    if not target.exists():
        os.symlink(w, target)
wheels = sorted(str(w) for w in tmp_whl.glob('*.whl'))
print('Installing', len(wheels), 'wheels', flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--force-reinstall', *wheels], check=True)
importlib.invalidate_caches()
print('wheels installed at', round(time.time() - T0), 's', flush=True)

# Keep a copy of the installed harness source so the exact scorer behaviour can be read offline.
import swegemma, adk_submission
with zipfile.ZipFile(WORK / 'harness_src.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for mod in ('swegemma', 'adk_submission', 'adk_eval_core'):
        try:
            root = Path(importlib.import_module(mod).__file__).parent
        except Exception as exc:
            print('no module', mod, exc)
            continue
        for p in root.rglob('*'):
            if p.is_file() and p.suffix in ('.py', '.md', '.yaml', '.yml', '.txt', '.json', '.jinja'):
                z.write(p, mod + '/' + str(p.relative_to(root)))
    for extra in (glob.glob('/kaggle/input/**/inference.py', recursive=True)
                  + glob.glob('/kaggle/input/**/metric.py', recursive=True)):
        z.write(extra, 'input_scripts/' + extra.strip('/').replace('/', '__'))
print('versions', getattr(swegemma, '__version__', '?'), getattr(adk_submission, '__version__', '?'), flush=True)

AGENT_DIR = WORK / 'agent_under_test'
shutil.rmtree(AGENT_DIR, ignore_errors=True)
for rel, txt in BUNDLE_FILES.items():
    p = AGENT_DIR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(txt, encoding='utf-8')

import dataclasses, asyncio, concurrent.futures
import yaml, litellm, torch
from swegemma.models import load_tasks
from adk_submission import VllmConfig, VllmServer, discover_adapters
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS, EvalConfig, build_submission_limits
from adk_submission import discover_declared_models
from swegemma.evaluate import Evaluator
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps._configs import EventsCompactionConfig


def accepted(cls, kwargs):
    names = None
    if hasattr(cls, 'model_fields'):
        names = set(cls.model_fields)
    elif dataclasses.is_dataclass(cls):
        names = {f.name for f in dataclasses.fields(cls)}
    if names is None:
        return kwargs
    dropped = sorted(set(kwargs) - names)
    if dropped:
        print(cls.__name__, 'does not accept', dropped, flush=True)
    return {k: v for k, v in kwargs.items() if k in names}


litellm.drop_params = True
MODEL_ALIAS = 'gemma-4-31b-it-qat-w4a16-ct'
declared = {m.split('/')[-1] for m in discover_declared_models(AGENT_DIR)}
assert declared == {MODEL_ALIAS}, declared
adapters = discover_adapters(str(AGENT_DIR), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
gpu_count = torch.cuda.device_count() if torch.cuda.is_available() else 0
print('gpus', gpu_count, flush=True)
tp_size = 4 if gpu_count >= 4 else (2 if gpu_count >= 2 else 1)
vllm_cfg = VllmConfig(**accepted(VllmConfig, dict(
    model=str(MODEL_PATH), port=8000, host='127.0.0.1',
    tool_call_parser='gemma4', reasoning_parser='gemma4',
    default_chat_template_kwargs={'enable_thinking': True},
    max_model_len=32768,
    dtype='bfloat16' if (torch.cuda.is_available() and torch.cuda.is_bf16_supported()) else 'auto',
    gpu_memory_utilization=0.80, enable_auto_tool_choice=True,
    enable_lora=bool(adapters), max_loras=8, max_lora_rank=128,
    tensor_parallel_size=tp_size, startup_timeout=60 * 20)))
server = VllmServer(vllm_cfg, adapter_manifest=adapters)
server.start()
print('vLLM ready at', round(time.time() - T0), 's tp', tp_size, flush=True)
models = server.create_model_registry(aliases=[MODEL_ALIAS], model_prefix='openai/', api_key='EMPTY')

tasks = {t.instance_id: t for t in load_tasks(DATA_DIR / 'tasks.jsonl')}
subset = [tasks[i] for i in TASK_IDS if i in tasks]
section = yaml.safe_load((AGENT_DIR / 'eval_config.yaml').read_text())['evaluation']
limits, gen_constraints = build_submission_limits()
config = EvalConfig(**accepted(EvalConfig, dict(
    tasks_path=DATA_DIR / 'tasks.jsonl', snapshots_dir=DATA_DIR / 'snapshots',
    results_dir=WORK / 'results', submission_dir=AGENT_DIR, models=models,
    sandbox='subprocess',
    timeout_seconds=int(section['timeout_seconds']),
    max_time_minutes=float(section['max_time_minutes']),
    max_tool_calls=int(section['max_tool_calls']),
    max_turns=int(section['max_turns']),
    limits=limits, generation_constraints=gen_constraints, adapter_manifest=adapters,
    context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=5, overlap_size=2, token_threshold=14336, event_retention_size=5),
    graph_dir=str(DATA_DIR / 'graphs'), embeddings_dir=str(DATA_DIR / 'embeddings'),
    wheels_dir=DATA_DIR / 'wheels', verbose=False)))
evaluator = Evaluator(config)


def run_sync(fn, **kwargs):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(fn(**kwargs))).result()
    return asyncio.run(fn(**kwargs))


def trace_stats(iid):
    out = dict(turns=0, ctok=0, ptok=0, max_turn_ctok=0, long_turns=0, max_repeat=0, n_edit=0, edit_fail=0, agent_s=0)
    try:
        t = json.loads((WORK / 'results' / 'traces' / f'trace_{iid}.json').read_text())
        calls = []
        for s in t['steps']:
            if s.get('source') != 'agent':
                continue
            m = s.get('metrics') or {}
            c = m.get('completion_tokens') or 0
            out['turns'] += 1
            out['ctok'] += c
            out['ptok'] += m.get('prompt_tokens') or 0
            out['max_turn_ctok'] = max(out['max_turn_ctok'], c)
            out['long_turns'] += int(c >= 1500)
            out['agent_s'] = max(out['agent_s'], round((s.get('extra') or {}).get('elapsed_s') or 0))
            obs = str((s.get('observation') or {}).get('content') or '')
            for call in s.get('tool_calls') or []:
                name = call.get('function_name') or call.get('name')
                calls.append(name + ' ' + re.sub(r'\s+', ' ', json.dumps(call.get('arguments'), sort_keys=True))[:300])
                if name in ('edit_file', 'write_file'):
                    out['n_edit'] += 1
                    out['edit_fail'] += int('FileEditError' in obs)
        out['max_repeat'] = max(collections.Counter(calls).values()) if calls else 0
    except Exception as exc:
        out['trace_err'] = str(exc)[:80]
    return out


rows = []
for i, task in enumerate(subset, start=1):
    if time.time() - T0 > MAX_RUN_SECONDS:
        print('time guard reached, stopping before', task.instance_id, flush=True)
        break
    started = time.time()
    try:
        result = run_sync(evaluator.evaluate_task, task=task, task_index=i, total_tasks=len(subset))
        patch = result.agent_patch or ''
        row = dict(id=task.instance_id, repo=task.repo, resolved=bool(result.resolved), patch_chars=len(patch),
                   tool_calls=result.tool_calls, dur=round(result.duration_seconds, 1),
                   exit=result.test_exit_code,
                   err=(str(getattr(result, 'agent_error', '') or '') + ' '
                        + str(getattr(result, 'error', '') or '')).strip()[:300])
    except Exception as exc:
        traceback.print_exc()
        row = dict(id=task.instance_id, repo=task.repo, resolved=False, patch_chars=0, tool_calls=None,
                   dur=round(time.time() - started, 1), exit=None, err='EXC ' + repr(exc)[:300])
    row['wall'] = round(time.time() - started, 1)
    row.update(trace_stats(task.instance_id))
    rows.append(row)
    print(f'[{i}/{len(subset)}]', json.dumps(row), flush=True)
    (WORK / 'eval_rows.json').write_text(json.dumps(rows, indent=1))

n = max(len(rows), 1)
summary = dict(n=len(rows), resolved=sum(r['resolved'] for r in rows),
               with_patch=sum(r['patch_chars'] > 0 for r in rows),
               mean_dur=sum(r['dur'] for r in rows) / n, mean_wall=sum(r['wall'] for r in rows) / n,
               mean_agent_s=sum(r.get('agent_s', 0) for r in rows) / n,
               loops=sum(r.get('max_repeat', 0) >= 4 for r in rows),
               total_s=round(time.time() - T0))
print('SUMMARY', json.dumps(summary), flush=True)
(WORK / 'eval_summary.json').write_text(json.dumps(summary, indent=1))
try:
    server.stop()
except Exception as exc:
    print('server stop:', exc)
shutil.make_archive(str(WORK / 'results_bundle'), 'zip', WORK / 'results')
shutil.rmtree(WORK / 'results', ignore_errors=True)
shutil.rmtree(AGENT_DIR, ignore_errors=True)
