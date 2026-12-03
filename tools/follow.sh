#!/usr/bin/env bash
# Follow the live logs of the eval kernels for ~9 minutes and print one line per finished task.
cd "$(dirname "$0")/.."
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
for k in "$@"; do
  mkdir -p "results/kernel_out/${k}"
  (timeout 555 kaggle kernels logs -f "malikhammadfarooq/g4-${k}" > "results/kernel_out/${k}/live.log" 2>&1 &)
done
sleep 562
for k in "$@"; do
  echo "== $k $(kaggle kernels status "malikhammadfarooq/g4-${k}" 2>&1 | tail -1 | sed 's/.*status//')"
  grep -E '^\[|SUMMARY|Traceback' "results/kernel_out/${k}/live.log" | python -I -X utf8 -c "
import sys, json
res = n = 0
for l in sys.stdin:
    if l.startswith('['):
        r = json.loads(l.split('] ', 1)[1]); n += 1; res += r['resolved']
        print(l.split(']')[0] + ']', r['id'], 'RES' if r['resolved'] else '-', 'patch', r['patch_chars'], 'calls', r['tool_calls'],
              'dur', r['dur'], 'ctok', r['ctok'], 'maxturn', r['max_turn_ctok'], 'rep', r['max_repeat'],
              'edits', r['n_edit'], 'fail', r['edit_fail'], r['err'][:40])
    else:
        print(l[:400])
print('resolved', res, 'of', n)
"
done
