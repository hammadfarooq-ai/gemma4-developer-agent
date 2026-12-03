# LoRA experiment plan (2026-11-16, paper plan only, no GPU used)

## Harness facts (comp_data/HARNESS_README.md section 3)
- Base model is fixed: `gemma-4-31b-it-qat-w4a16-ct` (W4A16). Adapter goes in `adapters/<name>/` (adapter_config.json + adapter_model.safetensors), referenced by `adapter: <name>` in agent.yaml. Whole submission under 3 GiB. vLLM serves with max_lora_rank 128, max_loras 8, TP=4.
- Rank 16 about 110-220 MB, rank 32 about 220-450 MB, rank 64 about 450-900 MB.
- Nothing else in the bundle needs to change, so an adapter run is a clean one-factor test.

## Why it is the only untested correctness lever
- 30 of 39 unresolved v12 runs edited the gold file: the fix content is wrong, not the localization. Prompts, extra stages and call counts are exhausted.
- Public reference: Ayush's edit-only LoRA (public_nbs/new1114/version-1-added-adaptor) claims 0.22, but it is unscored by us, the prompt/output size changed at the same time, and 0.22 is inside the noise of identical bundles (0.13-0.22).

## Hard problems (be honest before spending GPU)
1. **Training data.** Options:
   - (a) Gold patches of the 129 public tasks: NOT allowed in spirit. The rule is no gold or test patches in a bundle, and weights trained on them carry them. The 74 eval tasks would also be contaminated, so the eval would be meaningless.
   - (b) Our own successful traces (about 32 resolved per bundle on the 74 tasks, across v12, Sam, E40, v14-v16, maybe 40-60 distinct tasks): too few, all from the eval set, so again contaminated for evaluation.
   - (c) External data from other repos (open SWE-style datasets such as SWE-Gym / SWE-smith style tasks, if the training notebook may use them; check licences and that the competition rules allow external data): the only clean option. It needs a way to produce tool-call trajectories in our harness format, which means running the agent on those tasks (GPU time) or converting gold diffs into edit_file calls (cheap, but it teaches an edit format, not reasoning).
2. **Compute.** 4xL4 (96 GB). Training a 31B model needs QLoRA on the bf16 or a 4-bit base. Ayush reports 4.5 h for a small run. The QAT W4A16 serving weights differ slightly from the bf16 training base, so a small quality mismatch is expected.
3. **Evaluation.** The 74-task set costs about 3.4 h per shard per bundle (6.8 h per bundle, about 2x quota charge). A gain needs at least 5 tasks and a repeat, so one full adapter test is about 14 h of quota. That is more than one week's 30 h quota allows together with training.
4. **Runtime risk.** An adapter changes output length. Mean agent time must stay under 300 s. Thinking loops or hangs would error the whole submission (12 h cap).

## Proposed stages (each needs your explicit GPU approval; none started)
- **Stage 0 (no GPU, about 1 h of my time):** inventory the traces in kernel_out, count distinct resolved tasks, check which external datasets are allowed and how many (repo, issue, patch) examples can be collected without the 129 public tasks. Decide data source (c) or stop.
- **Stage 1 (about 1 GPU h):** a tiny smoke test only: train rank 16 on about 200 examples for a few steps, check the adapter loads in the harness (tools/cpu_check_cell.py plus a 4-task L4 run), and measure tokens/s and mean time per task with the adapter.
- **Stage 2 (about 5 h training + about 7 h eval of shard 1 only):** full training, then shard 1 against the v12/Sam/E40 baseline (10/37). Continue only if it gains at least 3 on shard 1; then ask Minghao to run shard 0.
- **Stage 3:** repeat run, 12 h worst case statement, coordinate the submission slot with Minghao.

## Recommendation
Do Stage 0 first (no GPU). Without a clean, licensed data source of at least a few thousand examples, a LoRA is unlikely to move 5 tasks, and the larger-budget alternative is already ruled out by runtime (v9 365 s, v10 352 s, both over the limit). If Stage 0 finds no clean data, stop and keep waiting for shard 0 plus noise redraws.

## Stage 0 result (2026-11-16, no GPU)
- **Own traces:** 326 graded runs across 14 eval folders on the 74 tasks; only 39 distinct tasks were ever resolved (fastapi 20, rich 19); 6 by one run only, 5 by every bundle. Traces exist per run (results_bundle.zip/traces), but all are on the eval tasks, so training on them would contaminate the 74-task eval and they cover only 39 tasks. Verdict: unusable as training data.
- **Rules:** official rules allow external data and models unless the Host prohibits it; LoRA is allowed and optional (web search, not re-read on the rules page; verify before use). Distillation from external LLMs: no official answer found.
- **External data candidates:** SWE-Gym (2438 instances, 11 repos, MIT or Apache-2.0, licence conflict to check), SWE-smith (about 50k synthetic instances from 128 repos, about 26k trajectories in SWE-agent format, MIT). Unverified: whether fastapi or rich are among their repos (would contaminate the hidden set; check Table 9 of arXiv 2504.21798). SWE-smith tasks are synthetic injected bugs, unlike our terse PR-title issues; trajectories use other tools than run_command/read_file/edit_file/submit_patch, so they would have to be re-run or converted.
- **New runtime risk:** one forum thread reports that LoRA-enabled submissions get a much smaller KV cache under the vLLM config (unverified), which could slow or break long contexts and the 12 h limit.
- **Verdict:** no clean, ready training set. Building one (convert or re-run trajectories in our tool format, then QLoRA of a 31B model on 4xL4, then 14 h of eval quota) is a multi-day project with a small expected gain and a real chance of a 12 h error. Recommendation: do not start Stage 1 unless you accept that cost; otherwise stop LoRA.
