# Shared experiment log (team: Minghao, Emanuele, Hammad)

Rules for this log: English only. One row per run. Never edit old rows; add a new row instead.
Bundle hash = sha256 of the submission.zip (or of the sorted file contents for a directory).
Evaluation set A = Hammad's 74 gradable tasks (`comp_data/gradable_ids.json`, shards `comp_data/gradable_shards.json`, 37 tasks each).
Evaluation set B = Emanuele's 24-task held-out panel. Screening/confirmation set = Minghao's 12 IDs (5 + 7), overlap with set A still to be checked.
Decision rule: a candidate counts as better only if it gains at least 5 tasks over the baseline on set A, repeats on a second run, and keeps mean agent time under 300 s (12 h limit for 120 tasks).

## Overlap check (2026-11-15): Minghao's 12 IDs vs the 74 gradable tasks

Overlap 6 of 12. In set A: fastapi_14077 (shard 1), fastapi_15280 (shard 0), rich_3468 (shard 0), rich_3942 (shard 1), rich_3180 (shard 1), rich_3772 (shard 1). Not in set A: requests_6592, requests_7309, requests_7427, httpx_3672 (requests and httpx are not gradable with my local grader), fastapi_14262 and fastapi_15785 (the gold patch fails my local grader). Screening: 4 of 5 overlap; confirmation: 2 of 7 overlap. Flag these 6 tasks in all results. v12 baseline on the six: fastapi_14077 resolved, the other five not resolved.

## Frozen team bundles (2026-11-15, hashes verified against Minghao's message)

| Name | sha256 | Local copy |
|---|---|---|
| Sam Budget-Fit v4 | a699972ff67a3ec296a3cbb208661829a9b6f8deaa86022daed99a83599df71b | team_bundles/sam_a699972ff67a(.zip) |
| E40 | 3d105cfe7267091d78befd9ba075dca573f5116cbb84ef0fc055ea8f3d3783a7 | team_bundles/e40_3d105cfe7267(.zip) |

Both: 6 tools (no graph tools), temperature 0.2, top_p 0.95, output 8192, thinking 4096 with thoughts, 28 calls, 8 min, 240 s command timeout, 80 turns. agent.yaml, sampling.yaml and eval_config.yaml are byte-identical. **The only difference is one line in prompts/system.md** (the "Feature request" bullet: Sam says copy the closest sibling feature end to end; E40 says follow the sibling from the caller-facing entry point to its implementation and use the targeted check on that entry point). Expected effect is limited to feature-request tasks, so a gain of 5 tasks is unlikely; run-to-run noise at temperature 0.2 is about +-4 tasks per 74. A noise-floor repeat of one bundle would be needed to read any difference.

## Local runs

| Date | Bundle | Hash | Set / shard | Resolved | n | Mean agent s | No patch | Hit 28-call cap | Timeouts | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-03 | v12 (Idris v24) | unknown | A, both shards | 32 | 74 | 258 | 13 | 20 | 10 | baseline; shard 0 22/37, shard 1 10/37 |
| 2026-11-15 | Sam Budget-Fit v4 | a699972ff67a | A shard 1 | 10 | 37 | 300 | 6 | 7 | 5 | excl. 4 overlaps: 9/33; elapsed 12181 s (3.4 h) |
| 2026-11-15 | E40 | 3d105cfe7267 | A shard 1 | 10 | 37 | 291 | 7 | 12 | 7 | excl. 4 overlaps: 9/33; elapsed 12104 s (3.4 h); E40-only wins rich_3063, rich_3506; Sam-only wins fastapi_14616, fastapi_14372; 8 solved by both |
| 2026-11-17 | Sam Budget-Fit v4 (Minghao run) | a699972ff67a | A shard 0, first 7 tasks only | 5 | 7 | 237 | 0 | unknown | 0 | INCOMPLETE: hung on fastapi_14786 after submit_patch until the notebook limit; E40 not started; v12 got 4/7 on the same 7 (diff: fastapi_11194, a known flip task); rows in kernel_out/gb0-sam-minghao-partial |
| 2026-11-21 | Sam Budget-Fit v4 (Minghao rerun, minghaoxia/g4-gb0-sam-e40-paired-v2) | a699972ff67a | A shard 0 | 20 | 37 | 261 | 9 | 13 | 1 | complete, no watchdog stops; v12 22/37 on the same shard; Sam-only vs E40: rich_3777; 74-task total 30 |
| 2026-11-21 | E40 (Minghao rerun, same kernel) | 3d105cfe7267 | A shard 0 | 22 | 37 | 274 | 6 | 12 | 3 | E40-only: fastapi_14851 (EMPTY patch pass, not a real fix), fastapi_9425, rich_3480; real net +1 vs Sam; 74-task total 32 (31 without fastapi_14851) |
| 2026-11-07 | v14 solver+reviewer | unknown | A, 67 of 74 finished | 27 | 67 | 333/361 | 10 | 23 | 7 | v12 got 29 on the same 67; rejected |
| 2026-11-07 | v15 test-first | unknown | A, both shards | 27 | 74 | 242/289 | 12 | 26 | 3 | rejected |
| 2026-11-14 | v16 terse prompt | unknown | A, shard 0 | 21 | 37 | 244 | 5 | unknown | unknown | v12 got 22 on shard 0 |
| 2026-11-15 | v18 smoke | unknown | 8 of 12 chosen tasks | 5 | 8 | 240 | 0 | unknown | 1 | crash/timing check only |

## Decisions

- 2026-12-03 (FINAL RESULT, preliminary private LB): team AgenticForge private rank 1442 of 7238 with 0.15 (selected 57148148: public 0.22 / private 0.15; 57721605: public 0.20 / private 0.13); no medal in the LB data. Public LB rank was 37 (0.22). Private scores of other team submissions: best 0.18 (58187558 E38 repeat, 57168833 v7), v17 58329978 private 0.17 (the earlier agreed pick would have given rank 306-1284). Private top: 0.34 (Yurnero), then 0.22 x3, 0.20 ranks 5-43.

- 2026-12-02 (final): SELECTED on Kaggle by Claude in Hammad's Chrome, on Hammad's instruction: 57148148 (0.22, Sam Budget-Fit v4) + 57721605 (0.20, Minghao). Counter 2/2, verified after reload via the Selected filter. This replaces the Sam + v17 pair agreed 2026-11-21; Hammad to inform Minghao.

- 2026-12-02: no further submission (deadline 23:59 UTC; scores take 20-40 h). Final picks to select: Sam 57148148 + v17 58329978.

- 2026-11-28 (later): Hammad unselects the final picks for now; they are to be selected again before 2026-12-02 (agreed picks unchanged: Sam 57148148 + v17 58329978).

- 2026-11-28: final picks SELECTED on Kaggle by Hammad: Sam 57148148 + v17 58329978 (as confirmed with Minghao on 2026-11-21).

- 2026-11-21: **FINAL PICKS CONFIRMED IN WRITING by Minghao and Hammad: Sam Budget-Fit v4 ref 57148148 (0.22) and v17 Mikkel ref 58329978 (0.18).** Minghao also re-counted set A with non-empty-patch passes only: Sam 30/74, E40 31/74; comparison closed without a repeat. Selection on Kaggle: pending (Hammad selects in the Kaggle UI, Submissions tab; then tell Minghao). Any later change needs a new written agreement.

- 2026-11-21: R1/R2 (Sam vs E40 on both shards) DONE. Set A totals: Sam 30/74, E40 32/74, v12 32/74. E40's extra shard 0 win fastapi_14851 passes with an empty patch, so the real gap is 1 task, below the 5-task rule. R3 (repeat) not run. Both bundles stay equivalent; the final-picks proposal does not change. Note for all future comparisons: exclude or flag fastapi_14851 (empty-patch pass).

- 2026-11-21: built agent_v20_checkededit (NOT submitted; v19 58620270 still PENDING). = Sam Budget-Fit v4 (team_bundles/sam_a699972ff67a, same sampling and eval_config: 28 calls, 8 min, thinking 4096, temp 0.2) plus yiyu0716's public `g4-edit` ADK skill (files byte-identical to the sha256 list in public_nbs/g4-pack-yiyu-v19-fixed-trace-t7p5; that bundle scored 0.17 public, so skills run in the real scorer). Technique: a checked SEARCH/REPLACE editor installed once via run_skill_script, used through run_command; it rejects edits that break Python syntax or touch tests, and `--check` cleans test/scratch files and shows the diff before submit. Targets broken edits (Arn2011 discussion 760595: 12 of 83 failures were code broken by the edit) and parser-dropped edit_file arguments (2-7 runs per shard in our v12 traces). Cost: one extra tool call. No local eval (no GPU). Notebook kernels/g4-v20-checkededit built, not pushed. Zip digest 4dbaa1946920ba92.
- 2026-11-20: final-picks PROPOSAL (not confirmed): pick 1 Sam Budget-Fit v4 ref 57148148 (0.22), pick 2 v17 Mikkel ref 58329978 (0.18); alternatives E40 (58259510/58340156) and v12 Idris (57945579). Reason: all families are within noise, so take the best family's best draw plus the least correlated strong agent. Draw table and reasoning: team_handoff/final_picks_proposal_2026-11-20.md. Waiting for Minghao's written confirmation and his shard 0 rerun. Hammad approved the proposal as written (2026-11-20) and sends it to Minghao.

- 2026-11-18: closed the no-patch recovery idea after a trace check (no GPU). The harness already grades the unsubmitted working tree, and none of the 13 v12 no-patch runs had an edit on disk (8 edits rejected by BudgetExceeded at call 27-30, 2 only failed edits, 3 never edited): 0 recoverable. Malformed edit_file/write_file calls (parser drops arguments with quotes/backticks) hit 2-7 of 37 runs per shard.
- 2026-11-18 (later): the fastapi_14786 stall happened in Minghao's own runner without context caching or event compaction. Next shard 0 Sam/E40 run uses the shared runner settings plus an external per-task watchdog, request start/end logging and /health + /metrics sampling every 60 s. The 13 ERROR rows (all Hammad's older submissions) show only a generic system error.
- 2026-11-18: Minghao transfers the team leader role to Hammad. Hammad makes all submissions and records each planned one here; the final two selections are confirmed by Hammad and Minghao together in writing before they are finalized.
- 2026-11-16 (later): shard 0 Sam vs E40 results from Minghao still not received; cross-check pending. v17b still pending on Kaggle.
- 2026-11-16: LoRA experiment stopped after Stage 0 (no clean training data; own traces cover 39 tasks, all on the eval set; KV-cache and 12 h risk; about 14 h eval cost). Details in PLAN_LORA.md.

## Planned

| Run | Bundle | Shards | Status |
|---|---|---|---|
| R1 | Sam Budget-Fit v4 (exact, hash a699972ff67a per Minghao) | A shard 0, A shard 1 | waiting for zip + GPU budget |
| R2 | E40 (Minghao's best development version) | A shard 0, A shard 1 | waiting for zip + GPU budget |
| R3 | repeat of the better one | A shard 0, A shard 1 | only if R2 - R1 >= 5 tasks |

## Public submissions (team total counted by Kaggle: 53 = 52 complete + 1 pending; 13 errors do not count)

| Ref | Date | By | Bundle | Public score |
|---|---|---|---|---|
| 57148148 | 2026-10-13 | Minghao | Sam Budget-Fit v4 public original | 0.22 |
| 57721605 | 2026-10-28 | Minghao | unknown | 0.20 |
| 58329978 | 2026-11-14 | Hammad | v17 Mikkel Chavez Petersen public bundle | 0.18 |
| 58365009 | 2026-11-15 | Hammad | v18 (v17 + Done exit + pinned issue) | 0.17 (checked 2026-11-16) |
| 58413240 | 2026-11-16 | Hammad | v17b, exact repeat of v17 (noise redraw) | 0.17 (checked 2026-11-17) |
| 58455727 | 2026-11-17 | Hammad | v17c, exact repeat of v17 (noise redraw) | 0.13 (checked 2026-11-18) |
| 58498920 | 2026-11-18 | Hammad | v18b, exact repeat of v18 (noise redraw) | 0.13 (checked 2026-11-19) |
| 58560706 | 2026-11-19 | Hammad | E40 exact repeat (contents = 3d105cfe7267), notebook g4-e40-team | 0.15 (checked 2026-11-20) |
| 58620270 | 2026-11-20 | Hammad | v19 = flexonafft (Igor Zharov) Budget-Aware Short-Prompt unchanged: thinking 1024, 10 min, 28 calls, 6 tools; notebook g4-v19-shortprompt; no local eval (new-technique daily draw) | 0.12 (checked 2026-11-22) |
| 58700862 | 2026-11-22 | Hammad | v20 = Sam Budget-Fit v4 + yiyu0716 g4-edit skill (checked SEARCH/REPLACE editor via run_skill_script install), 28 calls/8 min; notebook g4-v20-checkededit; no local eval | 0.18 (checked 2026-11-23) |
| 58771730 | 2026-11-23 | Hammad | v22 = Sam Budget-Fit v4 + own read-only g4-sites skill (lists other code that may need the same change), 28 calls/8 min; notebook g4-v22-changesites; no local eval | 0.13 (checked 2026-11-25; total_bytes 101085, normal run) |
| 58868963 | 2026-11-25 | Hammad | v20b = exact repeat of v20 (Sam + yiyu0716 g4-edit skill), notebook g4-v20-checkededit v1; noise redraw | ERROR: exceeded the allowed runtime (12 h), checked 2026-11-26 |
| 58945576 | 2026-11-26 | Hammad | v25 = Sam Budget-Fit v4 + issue text pinned via {problem_description} (one prompt section); notebook g4-v25-issueanchor v1 | 0.17 (checked 2026-11-28) |
| 59034302 | 2026-11-28 | Hammad | v25b = exact repeat of v25 (Sam + pinned issue), notebook g4-v25-issueanchor v1; second draw | 0.15 (checked 2026-11-29) |
| 59109552 | 2026-11-29 | Hammad | v27 = Sam Budget-Fit v4 + own lazy g4-fuzzy tolerant editor (installed only after edit_file fails), notebook g4-v27-fuzzyedit v1 | 0.12 (checked 2026-12-01) |
| 59190209 | 2026-12-01 | Hammad | v28 = Sam Budget-Fit v4 + line-range edit fallback (only when edit_file loses its parameters) + max_turns 45, notebook g4-v28-linefallback v1; not run with the model | 0.15 (checked 2026-12-02) |
| (not submitted) | 2026-11-22 | Hammad | v21 built = Sam Budget-Fit v4 without edit_file/write_file; edits via run_command python heredoc with `assert text.count(old) == 1` (idea: arsen123 focused_v2, MIT); 28 calls/8 min; digest debff08c6b676242; kernel g4-v21-shelledit not pushed; waits for v20 score and user OK | - |
| (not submitted) | 2026-11-23 | Hammad | v22 built = Sam Budget-Fit v4 + own read-only g4-sites skill (lists other non-test sites of the replaced code, removed names and callers of changed defs before submit); 28 calls/8 min; digest d32d9f022ee6e594; kernel g4-v22-changesites not pushed; script tested on synthetic repos only, no model or harness run; waits for v20 score and user OK | - |
| (not submitted) | 2026-11-24 | Hammad | v23 built = Sam Budget-Fit v4 + own g4-ckpt skill (edit-commit checkpoints, idea from the Coherence Collapse paper arXiv 2603.24631): targeted tests run through /tmp/g4ckpt.py; a passing run saves the changed non-test files outside the repo; a later failing run warns, and `restore` puts the last passing edits back; 1 install call; 28 calls/8 min; digest d974ca019ff70738; kernel g4-v23-checkpoint not pushed; script tested on synthetic git repos only, no model or harness run; waits for v22 score and user OK | - |
| (not submitted) | 2026-11-25 | Hammad | v24 built = Sam Budget-Fit v4 + own g4-impact skill (test-impact regression check, ideas from TDAD arXiv 2603.17973 and TestPrune arXiv 2510.18270): one run_skill_script call after the targeted test runs up to 3 existing test files that use the changed code (30 s), reruns failures on the original source (15 s) and reports only true regressions; 28 calls/8 min; digest 2e67166cf1b32c3e; kernel g4-v24-testimpact not pushed; script tested on synthetic git repos only, no model or harness run; waits for the v20b (58868963) score and user OK | - |
| (not submitted) | 2026-11-27 | Hammad | v26 built = Sam Budget-Fit v4 + one Step 1 bullet: outline a long file (python3 -c ast one-liner: start end name of each def/class) before read_file of only the needed range; target fewer tokens per event so scorer compaction (14,336 tokens) triggers less; zip 1cd8c1d8f6d06f7b, kernel g4-v26-outline not pushed | - |
| (not submitted) | 2026-11-28 | Hammad | v27 built = Sam Budget-Fit v4 + own g4-fuzzy skill, installed lazily only after an edit_file mismatch: SEARCH/REPLACE via run_command heredoc with exact -> trailing-space -> indent-tolerant -> unescaped matching, unique match, compile check, closest-region feedback (motivation: dheerajpiduru 64/123 failed edit_file calls in solved 31B runs; SWE-Edit arXiv 2604.26102); 28 calls/8 min; zip d080997cce57dae2; kernel g4-v27-fuzzyedit not pushed; synthetic tests only; waits for the v25b score and user OK | - |
| (not submitted) | 2026-11-30 | Hammad | v28 built = Sam Budget-Fit v4 + (a) prompt bullet: after an edit_file "mandatory input parameters are not present" error, all later edits go through a run_command one-line Python line-range replacer with a heredoc (no skill); (b) max_turns 80 -> 45 (replay on Sam shard 1: 14.0 s per task saved, no non-free call after turn 32); 28 calls/8 min; zip df9c81130a1a3145; kernel g4-v28-linefallback not pushed; 10 synthetic cases pass, no model or harness run; waits for the v27 score and user OK | - |
| (not submitted) | 2026-11-26 | Hammad | v25 built = Sam Budget-Fit v4 unchanged + appended "The issue, verbatim" section with {problem_description} (issue survives the scorer's ADK compaction at 14,336 tokens; evidence: nusrati paired scorer-like runs, compaction 35->26/100, anchor + re-show rule 26->30/100); 28 calls/8 min; digest fe64e04e32e11650; kernel g4-v25-issueanchor not pushed; no model run; waits for the v20b (58868963) score and user OK | - |

## Bundle origins and licences (credit in every submission message)

| Bundle | Author / source | Licence |
|---|---|---|
| Budget-Fit Single Agent | Wilmer E. Henao (verracodeguacas) | Apache 2.0 per Kaggle notebook (verify) |
| Budget-Aware v2 | Igor Zharov (flexonafft) | Apache 2.0 |
| Idris v24 | Muhammed Idris Bin Yacoob (dataset muhammedidris28/gemma4-agent-runs) | Apache 2.0 |
| LB 0.22 four config files | Mikkel Chavez Petersen (bliverrigpdoge) | verify |
| g4-edit skill (agent_v20) | yiyu0716 (public notebook g4-pack-yiyu-v19-fixed-trace-t7p5) | verify |
| Guarded shell-edit idea (agent_v21) | Arsen Zakaryan (arsen123), focused_v2 in notebook gemma-4-budget-fit-reproduction-notes (earlier version) | MIT per notebook |
| g4-sites skill (agent_v22) | Team code on the Sam base; motivation from Purnima Pathak's public fix-completeness finding | team code |
| g4-impact skill (agent_v24) | Team code on the Sam base; ideas: test-impact analysis (TDAD, arXiv 2603.17973) and regression-test selection (TestPrune, arXiv 2510.18270) | team code |
| Outline-then-read (agent_v26) | Team edit on the Sam base; idea: Aider repository map (cited in evgendvorkin public notebook gemma-4-rich-3894) | team code |
| g4-fuzzy skill (agent_v27) | Team code on the Sam base; motivation: dheerajpiduru public write-up (edit_file mismatch rate) and SWE-Edit (arXiv 2604.26102); install pattern as in yiyu0716 g4-edit | team code |
| Line-range fallback and turn cap (agent_v28) | Team code on the Sam base; ideas: nusrati public notebook gemma4-swekit-gpu-dev V63 (line-range replace.py after garbled edit_file calls; no code copied), Aridio Silva discussion 762765 (parser audit), Ankith Savio comment in 762571 (max_turns near max_calls) | team code |
| Issue anchor (agent_v25) | Team edit on the Sam base; evidence and idea from nusrati public notebook gemma4-swekit-gpu-dev (V39-V42 scorer-like compaction study); same placeholder as our v18 | team code |
| g4-ckpt skill (agent_v23) | Team code on the Sam base; idea: edit-commit checkpointing from "Coherence Collapse" (arXiv 2603.24631); install pattern as in yiyu0716 g4-edit | team code |
