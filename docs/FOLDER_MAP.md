# Folder map (reorganized 2026-12-02)

HANDOFF.md and EXPERIMENT_LOG.md were written before the reorganization, so they use the old paths. This table maps each old path to its new one.

| Old path | New path | In git? |
|---|---|---|
| `agent_v5` ... `agent_v28_*` | `agents/versions/agent_v5` ... | yes |
| `agent_pub024` | `agents/public/agent_pub024` | yes |
| `team_bundles/` (Sam, E40) | `agents/team/` | yes |
| `HANDOFF.md`, `EXPERIMENT_LOG.md` | `docs/` | yes |
| `PLAN_LORA.md`, `SESSION_2026-10-27.md` | `docs/notes/` | yes |
| `gemma4-universal-starter.ipynb`, `pathfinder-v3.ipynb`, `pathfinder-v4.ipynb` | `notebooks/starters/` | yes |
| `kernels/` | `kaggle/kernels/` | yes, except g4-gold-control |
| `submissions/` | `kaggle/submissions/` | yes |
| `tools/` | `tools/` (paths updated) | yes |
| `comp_data/` | `data/comp_data/` | no: competition data with gold patches |
| `kernel_out/`, `public_out/` | `results/` | no: traces and run outputs |
| `harness_src/`, `public_nbs/` | `reference/` | no: third-party code |
| `team_handoff/`, `team_handoff_2026-11-18.zip`, `shard0-sam-e40-results.zip` | `team/` | no: team-private |
| `submission.zip`, `submission-sam.zip` | `archive/root_zips/` | no |
