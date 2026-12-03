import glob, importlib, inspect, json, os, shutil, subprocess, sys, traceback, zipfile
from pathlib import Path

WORK = Path('/kaggle/working')
BUNDLE_FILES = __BUNDLE_FILES__

whl = sorted(glob.glob('/kaggle/input/**/swegemma-*.whl', recursive=True))
WHEELHOUSE_DIR = Path(whl[0]).parent
print('wheelhouse', WHEELHOUSE_DIR, flush=True)
tmp_whl = Path('/tmp/wheelhouse')
tmp_whl.mkdir(parents=True, exist_ok=True)
for w in WHEELHOUSE_DIR.glob('*.whl'):
    # The GPU serving stack is not needed to compile a submission.
    if any(k in w.name.lower() for k in ('cutlass', 'vllm', 'torch', 'nvidia', 'triton', 'xformers', 'flashinfer')):
        continue
    name = w.name.replace('cu128', '+cu128') if ('cu128' in w.name and '+' not in w.name) else w.name
    if not (tmp_whl / name).exists():
        os.symlink(w, tmp_whl / name)
wheels = sorted(str(w) for w in tmp_whl.glob('*.whl'))
print('installing', len(wheels), [Path(w).name for w in wheels], flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--force-reinstall', *wheels], check=True)
importlib.invalidate_caches()

with zipfile.ZipFile(WORK / 'harness_src.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for mod in ('swegemma', 'adk_submission', 'adk_eval_core'):
        try:
            root = Path(importlib.import_module(mod).__file__).parent
        except Exception as exc:
            print('no module', mod, repr(exc))
            continue
        for p in root.rglob('*'):
            if p.is_file() and p.suffix in ('.py', '.md', '.yaml', '.yml', '.txt', '.json', '.jinja'):
                z.write(p, mod + '/' + str(p.relative_to(root)))
    for extra in (glob.glob('/kaggle/input/**/inference.py', recursive=True)
                  + glob.glob('/kaggle/input/**/metric.py', recursive=True)):
        z.write(extra, 'input_scripts/' + extra.strip('/').replace('/', '__'))
print('harness source saved', flush=True)

AGENT_DIR = WORK / 'agent_under_test'
shutil.rmtree(AGENT_DIR, ignore_errors=True)
for rel, txt in BUNDLE_FILES.items():
    p = AGENT_DIR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(txt, encoding='utf-8')

report = {}
try:
    from swegemma.models.discovery import validate_single_declared_model
    report['declared_model'] = validate_single_declared_model(AGENT_DIR)
except Exception:
    report['declared_model_error'] = traceback.format_exc()[-1500:]
try:
    import adk_submission
    from swegemma.config import build_submission_limits
    limits, gen_constraints = build_submission_limits()
    report['limits'] = repr(limits)[:1500]
    report['gen_constraints'] = repr(gen_constraints)[:1500]
    report['adk_submission_all'] = sorted(n for n in dir(adk_submission) if not n.startswith('_'))
    for fname in ('validate_directory', 'compile_submission'):
        fn = getattr(adk_submission, fname, None)
        report[fname + '_sig'] = str(inspect.signature(fn)) if fn else None
    vd = getattr(adk_submission, 'validate_directory', None)
    if vd:
        params = inspect.signature(vd).parameters
        kwargs = {}
        if 'limits' in params:
            kwargs['limits'] = limits
        if 'generation_constraints' in params:
            kwargs['generation_constraints'] = gen_constraints
        report['validate_directory'] = repr(vd(AGENT_DIR, **kwargs))[:2000]
except Exception:
    report['validate_error'] = traceback.format_exc()[-3000:]
try:
    import yaml
    sys.path.insert(0, '/kaggle/working')
    from swegemma import config as swe_config
    report['swegemma_config_names'] = sorted(n for n in dir(swe_config) if not n.startswith('_'))[:80]
except Exception:
    report['config_error'] = traceback.format_exc()[-1500:]
print(json.dumps(report, indent=1))
(WORK / 'cpu_check.json').write_text(json.dumps(report, indent=1))
shutil.rmtree(AGENT_DIR, ignore_errors=True)
