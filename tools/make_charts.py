"""Draw the README charts from docs/data/submissions.csv (stdlib only).

usage: python tools/make_charts.py
writes docs/assets/score_timeline.svg and docs/assets/daily_techniques.svg
Both SVGs follow the viewer's light/dark setting through a prefers-color-scheme block.
"""
import csv
import statistics
from datetime import date
from pathlib import Path

root = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(root / 'docs' / 'data' / 'submissions.csv', encoding='utf-8')))
out_dir = root / 'docs' / 'assets'
out_dir.mkdir(parents=True, exist_ok=True)

STYLE = """<style>
  .bg { fill: #ffffff; }
  .t1 { fill: #191919; } .t2 { fill: #666666; }
  .grid { stroke: #e6e6e6; } .axis { stroke: #bdbdbd; }
  .s1 { fill: #257de0; } .s2 { fill: #f47230; } .s3 { fill: #00b894; } .s0 { fill: #a3a3a3; }
  .ref { stroke: #666666; } .ring { stroke: #191919; fill: none; }
  .gap { stroke: #ffffff; }
  @media (prefers-color-scheme: dark) {
    .bg { fill: #191919; }
    .t1 { fill: #efefef; } .t2 { fill: #9c9c9c; }
    .grid { stroke: #2e2e2e; } .axis { stroke: #555555; }
    .s1 { fill: #338ced; } .s2 { fill: #e76624; } .s3 { fill: #00a888; } .s0 { fill: #6b6b6b; }
    .ref { stroke: #9c9c9c; } .ring { stroke: #efefef; }
    .gap { stroke: #191919; }
  }
  text { font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; }
</style>"""

FAMILY = {'sam': ('s1', 'Sam Budget-Fit v4 and E-series (team)'),
          'public': ('s2', 'Public bundles, re-run unchanged'),
          'own': ('s3', 'Our own new techniques'),
          'early': ('s0', 'Early baselines')}


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def score(r):
    return float(r['public_score']) if r['public_score'] else None


# ---------- chart 1: every scored submission over time ----------
W, H = 920, 420
L, R, T, B = 56, 24, 92, 48
d0, d1 = date(2026, 9, 22), date(2026, 12, 4)
ymax = 0.25


def x_of(d):
    d = date.fromisoformat(d) if isinstance(d, str) else d
    return L + (d - d0).days / (d1 - d0).days * (W - L - R)


def y_of(v):
    return T + (1 - v / ymax) * (H - T - B)


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
       f'aria-label="Public score of every team submission over time">', STYLE,
       f'<rect class="bg" rx="12"/>',
       f'<text class="t1" x="{L}" y="30" font-size="17" font-weight="600">Public score of every team submission</text>',
       f'<text class="t2" x="{L}" y="50" font-size="12.5">Gemma 4 Developer Agent, 2026-09-24 to 2026-12-02. Ringed: the two final selections.</text>']
# legend
lx = L
for fam in ('sam', 'public', 'own', 'early'):
    cls, name = FAMILY[fam]
    svg.append(f'<circle class="{cls}" cx="{lx + 5}" cy="70" r="5"/>'
               f'<text class="t2" x="{lx + 15}" y="74" font-size="12">{esc(name)}</text>')
    lx += 22 + len(name) * 6.4
# grid + y axis
for v in (0, 0.05, 0.10, 0.15, 0.20, 0.25):
    y = y_of(v)
    svg.append(f'<line class="grid" x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke-width="1"/>'
               f'<text class="t2" x="{L - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end">{v:.2f}</text>')
svg.append(f'<line class="axis" x1="{L}" x2="{W - R}" y1="{y_of(0):.1f}" y2="{y_of(0):.1f}" stroke-width="1"/>')
for m, label in ((date(2026, 10, 1), 'Oct'), (date(2026, 11, 1), 'Nov'), (date(2026, 12, 1), 'Dec')):
    svg.append(f'<text class="t2" x="{x_of(m):.1f}" y="{H - B + 20}" font-size="11" text-anchor="middle">{label} 1</text>')
# leaderboard top reference
y = y_of(0.24)
svg.append(f'<line class="ref" x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke-width="1.5" stroke-dasharray="5 4"/>'
           f'<text class="t2" x="{W - R - 4}" y="{y - 6:.1f}" font-size="11.5" text-anchor="end">Leaderboard top 0.24</text>')
# points, small jitter for same-day submissions
seen = {}
for r in rows:
    v = score(r)
    if v is None:
        continue
    k = (r['date'], v)
    seen[k] = seen.get(k, 0) + 1
    x = x_of(r['date']) + (seen[k] - 1) * 5
    cls = FAMILY[r['family']][0]
    svg.append(f'<circle class="{cls} gap" cx="{x:.1f}" cy="{y_of(v):.1f}" r="5" stroke-width="2">'
               f'<title>{r["date"]}  {esc(r["label"])}  {v:.2f}  (ref {r["ref"]}, {r["by"]})</title></circle>')
    if r['selected']:
        svg.append(f'<circle class="ring" cx="{x:.1f}" cy="{y_of(v):.1f}" r="9" stroke-width="1.5"/>')
        svg.append(f'<text class="t1" x="{x + 13:.1f}" y="{y_of(v) + 4:.1f}" font-size="11.5" font-weight="600">'
                   f'{v:.2f} final pick</text>')
svg.append('</svg>')
(out_dir / 'score_timeline.svg').write_text('\n'.join(svg), encoding='utf-8')

# ---------- chart 2: the daily new-technique run vs the Sam family ----------
daily = ['v19', 'v20', 'v20b', 'v22', 'v25', 'v25b', 'v27', 'v28']
names = {'v19': 'v19 short prompt (public)', 'v20': 'v20 checked editor skill', 'v20b': 'v20b repeat of v20',
         'v22': 'v22 change-site check', 'v25': 'v25 issue anchor', 'v25b': 'v25b repeat of v25',
         'v27': 'v27 fuzzy editor', 'v28': 'v28 line-range fallback'}
by_label = {r['label']: r for r in rows}
sam_scores = [score(r) for r in rows if r['family'] == 'sam' and score(r) is not None]
sam_mean = statistics.mean(sam_scores)

W2, rowh = 920, 34
T2, B2, L2, R2 = 84, 44, 214, 120
H2 = T2 + rowh * len(daily) + B2
xmax = 0.25


def bx(v):
    return L2 + v / xmax * (W2 - L2 - R2)


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W2} {H2}" role="img" '
       f'aria-label="Public score of each daily new-technique submission">', STYLE,
       f'<rect class="bg" rx="12"/>',
       f'<text class="t1" x="24" y="30" font-size="17" font-weight="600">Daily new-technique submissions (2026-11-20 to 12-01)</text>',
       f'<text class="t2" x="24" y="50" font-size="12.5">One draw each. Dashed line: mean of the {len(sam_scores)} scored '
       f'Sam / E-series draws ({sam_mean:.3f}). Every result sits inside that family\'s 0.12 to 0.22 range.</text>']
for v in (0, 0.05, 0.10, 0.15, 0.20, 0.25):
    x = bx(v)
    svg.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{T2 - 8}" y2="{H2 - B2}" stroke-width="1"/>'
               f'<text class="t2" x="{x:.1f}" y="{H2 - B2 + 18}" font-size="11" text-anchor="middle">{v:.2f}</text>')
for i, tag in enumerate(daily):
    r = by_label[tag]
    v = score(r)
    yc = T2 + i * rowh + rowh / 2
    svg.append(f'<text class="t1" x="{L2 - 12}" y="{yc + 4:.1f}" font-size="12.5" text-anchor="end">{esc(names[tag])}</text>')
    if v is None:
        svg.append(f'<text class="t2" x="{L2 + 6}" y="{yc + 4:.1f}" font-size="12" font-style="italic">'
                   f'no score: exceeded the 12 h runtime</text>')
        continue
    cls = 's2' if tag == 'v19' else 's3'
    w = bx(v) - L2
    # bar anchored at the baseline: square left end, 4px rounded data end
    svg.append(f'<path class="{cls}" d="M{L2},{yc - 9:.1f} h{w - 4:.1f} a4,4 0 0 1 4,4 v10 a4,4 0 0 1 -4,4 h{-(w - 4):.1f} z">'
               f'<title>{esc(names[tag])}: {v:.2f} (ref {r["ref"]})</title></path>')
    svg.append(f'<text class="t1" x="{bx(v) + 8:.1f}" y="{yc + 4:.1f}" font-size="12" font-weight="600">{v:.2f}</text>')
x = bx(sam_mean)
svg.append(f'<line class="ref" x1="{x:.1f}" x2="{x:.1f}" y1="{T2 - 12}" y2="{H2 - B2}" stroke-width="1.5" stroke-dasharray="5 4"/>'
           f'<text class="t2" x="{x + 6:.1f}" y="{T2 - 14}" font-size="11.5">Sam family mean</text>')
svg.append('</svg>')
(out_dir / 'daily_techniques.svg').write_text('\n'.join(svg), encoding='utf-8')
print('wrote', out_dir / 'score_timeline.svg', out_dir / 'daily_techniques.svg', 'sam mean %.3f over %d' % (sam_mean, len(sam_scores)))
