<div align="center">

# Gemma 4 Developer Agent

### A Gemma 4 software-engineering agent that fixes real GitHub issues: our team's Kaggle competition work

[![Kaggle](https://img.shields.io/badge/Kaggle-Gemma%204%20Developer%20Agent-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/competitions/gemma-4-developer-agent)
[![Model](https://img.shields.io/badge/model-Gemma%204%2031B%20QAT-4285F4?logo=google&logoColor=white)](https://www.kaggle.com/models/google/gemma-4)
[![Framework](https://img.shields.io/badge/framework-Google%20ADK-34A853)](https://google.github.io/adk-docs/)
[![Final private rank](https://img.shields.io/badge/private%20rank-1442%20%2F%207238-00B894)](#results)
[![Best public score](https://img.shields.io/badge/best%20public%20score-0.22-F47230)](#results)
[![Submissions](https://img.shields.io/badge/submissions-78-6A4CE2)](docs/data/submissions.csv)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

</div>

---

## What this is

In the **Google: The Gemma 4 Developer Agent** competition on Kaggle, you hand in an *agent bundle*: a few YAML and Markdown files that set up a [Google ADK](https://google.github.io/adk-docs/) agent around **Gemma 4 31B**. The hidden scorer gives the agent about **120 real GitHub issues** from `fastapi`, `rich`, `requests` and `httpx`. Each one comes with a sandboxed checkout, 9 built-in tools and a strict budget. The agent must find the bug, edit the code and submit a patch. Hidden tests then grade the patch. The score is the share of issues resolved.

This repository holds our whole journey:

- **27 agent bundles** (our versions v5 to v28, plus the team and public bundles)
- **78 Kaggle submissions**
- a local evaluation pipeline on 4 x L4 GPUs
- a daily "one new technique per day" sprint at the end
- the full experiment log, including the ideas that did *not* work

<table>
<tr>
<td align="center"><b>1442 / 7238</b><br/><sub>final private rank (0.15)</sub></td>
<td align="center"><b>0.22</b><br/><sub>best public score (rank 37)</sub></td>
<td align="center"><b>0.24</b><br/><sub>leaderboard top</sub></td>
<td align="center"><b>78</b><br/><sub>submissions (57 scored)</sub></td>
<td align="center"><b>27</b><br/><sub>agent bundles</sub></td>
<td align="center"><b>74</b><br/><sub>locally gradable tasks</sub></td>
<td align="center"><b>12 h</b><br/><sub>hard runtime limit</sub></td>
</tr>
</table>

---

## Results

<p align="center">
  <img src="docs/assets/score_timeline.svg" alt="Public score of every team submission over time" width="100%"/>
</p>

**The two final selections** are ringed. Both are draws of the same bundle, *Sam Budget-Fit v4*. One run of 58 public tasks has a noise of about ±0.03, so identical files have scored anywhere from 0.12 to 0.22. That noise was the central fact of this competition. Every agent family we tried landed inside it.

| Selected | Ref | Bundle | Public score | Private score |
|:---:|---|---|:---:|:---:|
| ✅ | `57148148` | Sam Budget-Fit v4 (`a699972ff67a`) | **0.22** | 0.15 |
| ✅ | `57721605` | Sam Budget-Fit v4, second draw | **0.20** | 0.13 |

**Final result** (preliminary private leaderboard, 2026-12-03): team **AgenticForge** placed **1442 of 7238** with a private score of **0.15**, after ranking 37th on the public leaderboard. The noise cut both ways. Our best private scores were 0.18, from two submissions that were not selected, and the earlier v17 pick would have scored 0.17. On the private board, only three teams kept 0.22. Choosing picks by their best public draw was the lesson we paid for.

The full list is in [`docs/data/submissions.csv`](docs/data/submissions.csv), and the reasoning behind each submission is in [`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md).

### The daily new-technique sprint

From 2026-11-20 we shipped **one genuinely new technique per day**. Each was built on the Sam base, tested on synthetic repositories and checked against the 12-hour budget before submission:

<p align="center">
  <img src="docs/assets/daily_techniques.svg" alt="Public score of each daily new-technique submission" width="100%"/>
</p>

| Version | Technique | Idea / source | Public |
|---|---|---|:---:|
| v19 | Short prompt, thinking 1024, 10 min | flexonafft (public bundle, unchanged) | 0.12 |
| v20 | Checked SEARCH/REPLACE editor skill (rejects syntax breaks and test edits) | yiyu0716 `g4-edit` skill | 0.18, then ⏱ runtime error |
| v22 | `g4-sites`: lists other code sites that need the same change | team code | 0.13 |
| v25 | Issue anchor: re-inject `{problem_description}` after the scorer compacts context | nusrati compaction study | 0.17, 0.15 |
| v27 | `g4-fuzzy`: whitespace/indent-tolerant editor, installed only after an edit fails | team code, SWE-Edit | 0.12 |
| v28 | Line-range edit fallback when the tool-call parser drops arguments, plus `max_turns` 45 | team code, parser audit | 0.15 |
| v21, v23, v24, v26 | shell edits, edit checkpoints, test-impact regression check, outline-then-read | team code ([see log](docs/EXPERIMENT_LOG.md)) | built, not submitted |

> **Honest conclusion:** no technique beat the Sam family mean of **0.165** (26 draws) by more than the noise. Single draws cannot separate agents this close, and only repeats can.

---

## How an agent bundle works

```mermaid
flowchart LR
    subgraph Bundle["Agent bundle (submission.zip)"]
        A[agent.yaml<br/>tools + model] --- P[prompts/system.md]
        A --- S[configs/sampling.yaml<br/>temp 0.2, thinking 4096]
        A --- E[eval_config.yaml<br/>28 calls / 8 min / 240 s]
        A --- K[skills/<br/>optional helper scripts]
    end
    Bundle --> H{{Hidden scorer<br/>4 x L4, vLLM, Gemma 4 31B}}
    H --> T[~120 GitHub issues<br/>sandboxed checkouts]
    T --> L[Agent loop:<br/>read, search, edit, test]
    L --> D[git diff = patch]
    D --> G[Hidden tests<br/>FAIL_TO_PASS + PASS_TO_PASS]
    G --> R((Score = share<br/>resolved))
```

The agent may use only the scorer's 9 built-in tools: `run_command`, `read_file`, `edit_file`, `write_file`, `get_status`, `submit_patch` and three code-graph tools (`get_code_neighbors`, `search_similar_code`, `get_code_subgraph`). A `skills/` folder can stage stdlib-only helper scripts into the sandbox. All ~120 tasks must finish in **12 hours**, or the whole submission fails. That is why every bundle here was checked with:

```
pure cap  = (120 x (max_time_minutes + 0.9) + 15) / 60 hours     -> 18.05 h for 8-minute bundles
realistic = 120 x (mean agent seconds + 54 s overhead)           -> about 11 h for the Sam family
```

## Agent lineage

```mermaid
flowchart TD
    S0[Official sample + starters<br/>v3, PathFinder: 0.05-0.08] --> V5[v5 to v7: own single agents<br/>0.12-0.13]
    V5 --> PUB[Public bundles re-run unchanged<br/>v8 flexonafft, v11 Budget-Fit 2048,<br/>v12 Idris v24, v17 Mikkel]
    SAM[Sam Budget-Fit v4<br/>Wilmer E. Henao: 0.22 / 0.20] --> E[E-series edits by Minghao<br/>E19 to E40: 0.12-0.18]
    PUB --> CLOSED[Closed experiments<br/>v13 more calls, v14 reviewer,<br/>v15 test-first, v16 terse, LoRA]
    SAM --> DAILY[Daily techniques on the Sam base<br/>v20 to v28]
    E --> PICK((Final picks:<br/>Sam 0.22 + 0.20))
    SAM --> PICK
```

---

## What we learned

1. **Noise dominates.** One draw has an SD of about 1.6 tasks out of 58. In one public study, 11 identical runs of one bundle scored between 0.12 and 0.20. Judge an agent by the mean of several draws, never by its best single draw.
2. **The 12-hour wall is real.** Public 40-call bundles exceeded the limit, and in our own runs, one slow draw of a working skill bundle (v20b) errored out. A safe budget is 28 calls in 8 minutes.
3. **Bigger budgets, reviewers and test-first prompts did not help** a 31B model. More calls meant more time, not more fixes (v13, v14, v15).
4. **The scorer compacts context at 14,336 tokens.** The issue text can get summarised away mid-task, and local runs never show this. Pinning the issue (v25) was the cleanest response.
5. **Tool-call parsing bugs are real.** In some of our runs, up to about 28% of `edit_file` calls arrived with missing arguments, and a few tasks looped on them until time ran out (v27 and v28 target this).
6. **Measure locally, on gradable tasks only.** 74 of the tasks pass with their gold patch in our subprocess sandbox. Our decision rule was a gain of at least 5 tasks on those 74, repeated on a second run.

---

## Repository layout

```
.
├── README.md
├── agents/
│   ├── versions/            # every bundle we built or re-ran: agent_v5 ... agent_v28_*
│   ├── team/                # frozen team bundles: Sam Budget-Fit v4, E40 (dir + zip)
│   └── public/              # public reference bundle (LB 0.24 config)
├── tools/
│   ├── build_submission.py  # validate a bundle, write submission.zip + Kaggle notebook, print 12 h math
│   ├── build_eval.py        # build a 4xL4 local-evaluation notebook for a bundle
│   ├── build_eval_ids.py    # same, for an explicit task-id list (shards)
│   ├── eval_cell.py         # the runner: vLLM + real harness, writes eval_rows.json + traces
│   ├── cpu_check_cell.py    # CPU-only bundle compile check
│   ├── follow.sh            # follow live Kaggle kernel logs
│   └── make_charts.py       # draws the README charts from docs/data/submissions.csv
├── kaggle/
│   ├── kernels/             # generated Kaggle notebooks (eval + submission)
│   └── submissions/         # built submission.zip per bundle
├── notebooks/starters/      # early notebooks (PathFinder v3/v4, universal starter)
└── docs/
    ├── EXPERIMENT_LOG.md    # every run, submission and decision
    ├── HANDOFF.md           # day-by-day working notes (newest first)
    ├── FOLDER_MAP.md        # old paths -> new paths (the logs use the old ones)
    ├── notes/               # LoRA plan, session notes
    ├── data/submissions.csv # all 78 submissions with scores
    └── assets/              # README charts (SVG, light + dark)
```

Some local folders are kept out of git on purpose (see [`.gitignore`](.gitignore)): competition data with gold patches (`data/`), run outputs and traces (`results/`), third-party harness source and other people's notebooks (`reference/`), team-private files (`team/`) and old zips (`archive/`).

## Quick start

```bash
# 1. validate a bundle, build submission.zip and its Kaggle notebook, print the 12 h estimate
python -X utf8 tools/build_submission.py agents/versions/agent_v25_issueanchor g4-v25-issueanchor "G4 v25 issueanchor"

# 2. push the CPU notebook, then submit its output
kaggle kernels push -p kaggle/kernels/g4-v25-issueanchor
kaggle competitions submit -c gemma-4-developer-agent -k <user>/g4-v25-issueanchor -v 1 -f submission.zip -m "<credit message>"

# 3. local evaluation on 4 x L4 (needs the competition data in data/comp_data/)
python -X utf8 tools/build_eval.py agents/versions/agent_v25_issueanchor g4-v25-eval "G4 v25 eval"

# 4. redraw the README charts
python -X utf8 tools/make_charts.py
```

Requirements: Python 3.10+, `pyyaml`, and the `kaggle` CLI (authenticated).

---

## Credits

This work stands on public notebooks and bundles from the Kaggle community. Each submission message credits its source.

| Bundle / idea | Author |
|---|---|
| Budget-Fit Single Agent ("Sam" base) | Wilmer E. Henao (verracodeguacas) |
| Budget-Aware v2 / Short-Prompt | Igor Zharov (flexonafft) |
| Idris v24 | Muhammed Idris Bin Yacoob |
| "LB 0.22 four config files" (v17) | Mikkel Chavez Petersen |
| `g4-edit` checked editor skill (v20) | yiyu0716 |
| Guarded shell-edit idea (v21) | Arsen Zakaryan (arsen123) |
| Compaction study, line-range editor idea (v25, v28) | nusrati |
| Research ideas | SWE-Edit, TDAD, TestPrune, Coherence Collapse, Aider repo map |

**Team:** Hammad Farooq (team leader), Minghao Xia, Emanuele.

No gold patches, test patches or task ids are included in any agent bundle.

## License

Our own code and docs are released under the [Apache License 2.0](LICENSE). Bundles and ideas taken from public notebooks keep their authors' licences and terms; see [NOTICE](NOTICE) and the credits table above.

<div align="center"><sub>Built for the Kaggle "Google: The Gemma 4 Developer Agent" competition, 2026.</sub></div>
