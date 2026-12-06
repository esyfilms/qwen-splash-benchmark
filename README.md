# Qwen 4 on an M5 Max: benchmark methods

Three local setups, one 48 GB M5 Max: Qwen 4 35B-A3B Q4_K_M in Splash, the **same** Qwen 4 model file in llama.cpp, and Qwen 3.8 27B in Splash. This is an independent, single-machine comparison, not an official benchmark submission.

| Local retake | Qwen 4 Splash | Qwen 4 llama.cpp | Qwen 3.8 Splash |
|---|---:|---:|---:|
| Coding (48 selected EvalPlus tasks) | 41 | 40 | 35 |
| Reasoning (140 selected questions) | 136 | 133 | 138 |
| Median short generation (tokens/sec) | 136.3 | 48.4 | 53.8 |
| Sustained 32K-protocol generation (tokens/sec) | 94.9 | 47.0 | Not reported here |

The scored coding and reasoning retakes used thinking **off**, temperature 0, a 32,768-token context and a 24,576-token output limit. The launch defaults differ between runtimes. These results do not establish peak reasoning, system-wide latency, or 4-bit quality loss. No higher precision Qwen 4 control was run. Older capped pilots are excluded from the table. LiveBench scores are from a separate hosted evaluation and are not pooled here.

## What was asked

- [Reasoning question index](manifests/reasoning-140.json): all 140 entries in run order, with upstream item identifiers, source URLs and file hashes. Four equal subsets: ARC-Challenge, BBH logical deduction, GSM8K and MATH-500.
- [Coding task index](manifests/coding-48.json): all 48 entries in run order, with exact upstream IDs, release pins, expected test counts and seeds.
- [Prompt reconstruction](rubrics/prompt-reconstruction.md) gives the exact instructions wrapped around those public questions. Public question banks and evaluation tests are referenced rather than relicensed or republished.
- [Custom prompts](prompts/) includes the recipe app build and revision, live browser and synthetic spreadsheet tasks, fictional workflow tasks, web research phases, and the website and motion briefs. See [rubrics](rubrics/), [synthetic harness excerpts](harness/) and [protocols](protocols/).

## How outcomes were scored

- Reasoning: exact option or normalized numeric answer. Count a natural stop without a parseable answer as incorrect. Track cap stops and infrastructure errors separately. For head-to-head claims, use only the matched eligible intersection and report paired disagreements.
- Coding: all base and augmented tests must pass. Treat a natural-stop implementation failure separately from a cap or infrastructure interruption. Run untrusted submissions only in an isolated, network-denied environment.
- Context: synthetic records and decoys regenerated from seeds; report actual input length and exact per-field and all-fields matches, not the advertised window alone.
- Tool calls: report synthetic cases separately from live MausBot execution. Synthetic scoring checks calls and arguments, expected state and final answer. Live scoring requires actual execution evidence. The fictional calendar and draft exercises did not access real accounts.
- Website design: visual rubric is separate from browser functionality, notably persistence, reload, filtering and revision regression. The recipe HTML outputs alone do not establish a verified end-to-end ranking.
- Motion: distinguish render success from a design pass. In the LOWTIDE pass, check duration, contrast and clipping, then check that revision changes are confined to the last shot. The separate Loud Paper test gave models a private creative reference and public research sources; its public brief is not a full reproduction of that private kit.

Only allowlisted benchmark material is included. Excluded: credentials, real workspace paths, signed-in logs, private team materials and style assets, rendered outputs, and any source data from private apps.
