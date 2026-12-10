# Finding: Qwen 4 with updated MTP vs. Splash with DFlash 2

**December 9, 2026 · 48 GB Apple M5 Max · Qwen4-35B-A3B Q4_K_M**

**Verdict:** Splash + DFlash 2 recorded the lowest median end-to-end latency in all six tested workload and thinking-mode combinations. Updated MTP improved generation throughput for both code prompts in llama.cpp, but did not always reduce time to completion. It did give the lowest generated-token count on both High-mode code prompts. All three configurations passed every coding attempt, so this experiment does not establish a coding-quality winner.

## What changed

| Configuration | Runtime | Drafting |
|---|---|---|
| Plain | llama.cpp b12973 | Disabled |
| MTP | llama.cpp b12973 | December 7 Qwen MTP update, separate Unsloth Q8_0 GGUF (2.01 GB), draft maximum 3 |
| Splash | Splash 1.7.8 | RadixArk Qwen4-35B-A3B DFlash2 |

All three ran the same existing [ggml-org Q4_K_M target weights](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) on the same Mac, one engine at a time. Plain vs. MTP is the closest controlled comparison: the engine and target are held constant. Splash vs. llama.cpp compares complete serving setups, including cache, kernels, and runtime defaults. This is **not** old MTP vs. updated MTP, DFlash 2 in isolation, or a new model checkpoint comparison.

## Design and scoring

- Three synthetic workloads: a short Python interval-merging function, a ~450-word prose brief, and a Python retry-policy function after 420 synthetic CI-log lines. Full prompts are reproducible below.
- Three repeats per workload, engine, and thinking mode: **54 measured calls** (27 Off, 27 High). No deliberate prefix-cache warm-up; a separate readiness warm-up was not scored. Workloads ran in fixed order within each block (short code, prose, long-input code), not randomized or interleaved across engines.
- Temperature 0, seed 42 requested. Thinking used native **Off** or **High**, and all High runs emitted a reasoning stream. Both llama.cpp arms used 16,384 context tokens for Off and 32,768 for High; Splash was configured for 1,048,576. Actual inputs were 66–110 tokens for short cases and 13,176–13,177 for long ones. The configured ceiling is not a tested context capacity.
- Harness output limits: 1,100 tokens for short code and prose and 1,400 for long-input code in Off; 8,192 for every High call. **All 54 ended naturally** with stop reason `stop`; no cutoff is included as a failure.
- Each code answer had to provide one expected Python function and pass four deterministic assertions on synthetic inputs. Phrasing/format and code style were not ranked. Prose was timed but **not quality-scored**. A llama.cpp startup request rejected an invalid reasoning-value spelling; it produced no scored result and the corrected run used `off`.
- End-to-end time runs from the local API request to completion. First generated token may be a reasoning token; first visible token is the first answer-text chunk. Throughput is the harness's observed streamed completion rate (reported completion tokens minus one, divided by time from first to last generated chunk), not prefill speed or the engine's own decoder counter. With High it includes thinking. Reported completion counts are taken from API usage or, where needed, runtime token timings. Blank reasoning subtotals mean the API did not expose one, not zero.

## Results

All entries are medians across three runs. Each cell below reads **generated tokens/sec / end-to-end seconds**.

| Thinking | Workload | Plain | Updated MTP | Splash + DFlash 2 |
|---|---|---:|---:|---:|
| Off | Short code | 41.74 / 5.73 | 56.62 / 4.39 | 122.51 / 2.00 |
| Off | Prose | 41.35 / 13.99 | 34.63 / 18.47 | 53.34 / 11.46 |
| Off | 13K-input code | 39.87 / 29.26 | 53.38 / 30.39 | 101.91 / 11.56 |
| High | Short code | 41.08 / 20.92 | 51.82 / 11.05 | 99.64 / 7.84 |
| High | Prose | 40.68 / 38.46 | 45.66 / 51.94 | 108.03 / 21.72 |
| High | 13K-input code | 39.76 / 40.27 | 50.39 / 37.37 | 125.21 / 13.10 |

**Latency detail:** Each cell reads **first generated token / first visible answer token**, both in seconds.

| Thinking | Workload | Plain | Updated MTP | Splash + DFlash 2 |
|---|---|---:|---:|---:|
| Off | Short code | 0.41 / 0.41 | 0.51 / 0.51 | 0.19 / 0.19 |
| Off | Prose | 0.34 / 0.34 | 0.39 / 0.39 | 0.17 / 0.17 |
| Off | 13K-input code | 22.80 / 22.80 | 25.36 / 25.36 | 9.66 / 9.66 |
| High | Short code | 0.40 / 15.46 | 0.46 / 8.00 | 0.19 / 6.35 |
| High | Prose | 0.34 / 21.54 | 0.37 / 40.48 | 0.16 / 18.98 |
| High | 13K-input code | 23.26 / 32.42 | 25.86 / 32.58 | 8.35 / 10.66 |

**Output volume:** Total generated tokens, including thinking where enabled.

| Thinking | Workload | Plain | Updated MTP | Splash + DFlash 2 |
|---|---|---:|---:|---:|
| Off | Short code | 222 | 222 | 232 |
| Off | Prose | 569 | 627 | 623 |
| Off | 13K-input code | 252 | 267 | 247 |
| High | Short code | 843 | 544 | 773 |
| High | Prose | 1550 | 2352 | 2349 |
| High | 13K-input code | 664 | 572 | 604 |

Each setup passed **12/12** coding attempts (six Off and six High), for **36/36** overall. These are repeats on two fixtures, not 36 independent programming tasks.

## Interpretation

1. **MTP helped both coding workloads generate faster.** With thinking Off, short code improved from 41.74 to 56.62 tok/s (~36%) and finished sooner (5.73 to 4.39 s). After the 13K prompt, generation improved from 39.87 to 53.38 tok/s, but end-to-end time rose from 29.26 to 30.39 s. The first-token wait was longer in the MTP configuration (25.36 vs. 22.80 s).
2. **Not every workload benefits.** With thinking Off, prose fell from 41.35 to 34.63 tok/s with MTP. Its median draft-token acceptance was about 36% for that prose prompt versus about 80% on the two coding fixtures. Acceptance is specific to these cases; it does not by itself determine speed.
3. **Faster output and fewer tokens are different wins.** At High, MTP used 544 generated tokens for short code versus 843 plain and 773 with Splash. Splash still finished first (7.84 s, vs. 11.05 s MTP and 20.92 s plain). On High-mode prose, both accelerated setups generated more tokens than plain.
4. **Splash was the best default for time to completion in this sample.** It was ~2.9× as fast as plain llama.cpp in short-code generation with thinking Off; that ratio is not a general end-to-end speedup. On the High-mode 13K-input coding fixture, end-to-end time was 13.10 s with Splash, 37.37 s with MTP, and 40.27 s plain.

## Limits

Single machine; three synthetic prompts; three repeats per cell; fixed run order; no inference about statistical significance, energy, or performance on another Mac. No higher-precision control and no claim of equivalent distributions or identical output across runtimes. The long code case tests response after ~13K input, not long-horizon coding, a production repo, warm-cache follow-ups, or an agent completing a task through a tool. To validate the recommendation there, repeat a multi-turn task with identical tool results and measure time to a passing patch, first visible response, and total tokens across turns.

## Exact prompt reconstruction

Prefix each prompt body with the exact string `Benchmark trial identifier {trial:03d}.\n` for trials 1, 2 and 3. The last block below reconstructs all 420 synthetic lines exactly.

```python
short_code = "Write Python code only, without markdown, implementing normalize_spans(spans). Given an iterable of (start, end) integer pairs, treat reversed endpoints as swapped, ignore zero-length spans, merge all overlapping or touching spans, and return a sorted list of tuples. Do not mutate the input. Keep it O(n log n) and include a docstring, no imports, no examples."
prose = "Write a practical 450-word guide to organizing a small shared kitchen. Include labeled sections, concrete examples, and a short closing checklist. Do not include a preamble."
long_code = "You are fixing a small pure-Python queue module. Follow the contract after these unrelated historical logs.\n" + "\n".join(
    f"CI run {i:04d}: web build succeeded. Job category {i%23:02d}; unrelated ingest duration {i%281:03d} ms; no warnings."
    for i in range(420)
) + "\nCURRENT CONTRACT: Write only Python code, without markdown, implementing retry_plan(records, limit). Records are (job_id, attempt, state). Last record for each job ID wins, even if its attempt is lower. Only exact state \"failed\" and attempt strictly below limit can be retried. Return a list of (job_id, next_attempt) ordered by next_attempt ascending and job_id ascending, with next_attempt = attempt + 1. Support generators, no input mutation, no imports. Include a docstring."
def make_prompt(trial, prompt_body):
    return f"Benchmark trial identifier {trial:03d}.\n" + prompt_body
```

The four interval assertions cover merging touching and reversed spans given an iterator, empty input, overlapping negative spans, and ignoring all zero-length spans. The four retry assertions cover last-record-wins given an iterator, ignoring nonfailed or at-limit records, empty input, and ordering ties by job ID.

<details>
<summary>Per-run metrics CSV (54 rows)</summary>

```csv
engine,thinking,workload,trial,input_tokens,generated_tokens,reported_reasoning_tokens,ttft_seconds,first_visible_seconds,total_seconds,generated_tokens_per_second,finish_reason,coding_pass,reasoning_stream_observed
plain,Off,short-code,1,110,243,,0.167,0.167,5.6068,44.71,stop,True,False
plain,Off,prose,1,67,569,,0.3393,0.3393,13.9873,41.69,stop,,False
plain,Off,long-code,1,13177,277,,22.8034,22.8034,29.7039,40.16,stop,True,False
plain,Off,short-code,2,110,222,,0.4108,0.4108,5.7295,41.74,stop,True,False
plain,Off,prose,2,67,609,,0.341,0.341,15.0706,41.35,stop,,False
plain,Off,long-code,2,13177,235,,22.7516,22.7516,28.6483,39.87,stop,True,False
plain,Off,short-code,3,110,216,,0.4306,0.4306,5.9274,39.29,stop,True,False
plain,Off,prose,3,67,562,,0.3373,0.3373,13.9523,41.28,stop,,False
plain,Off,long-code,3,13177,252,,22.9018,22.9018,29.26,39.62,stop,True,False
mtp,Off,short-code,1,110,250,,0.2057,0.2057,4.3904,59.51,stop,True,False
mtp,Off,prose,1,67,631,,0.4591,0.4591,18.9039,34.16,stop,,False
mtp,Off,long-code,1,13177,272,,25.3648,25.3648,30.5056,53.38,stop,True,False
mtp,Off,short-code,2,110,218,,0.5292,0.5292,4.3619,56.62,stop,True,False
mtp,Off,prose,2,67,554,,0.3698,0.3698,16.3346,34.64,stop,,False
mtp,Off,long-code,2,13177,267,,25.1357,25.1357,29.9502,55.25,stop,True,False
mtp,Off,short-code,3,110,222,,0.5086,0.5086,4.4937,55.46,stop,True,False
mtp,Off,prose,3,67,627,,0.3947,0.3947,18.4707,34.63,stop,,False
mtp,Off,long-code,3,13177,252,,25.5545,25.5545,30.3864,52.64,stop,True,False
splash,Off,short-code,1,110,253,,0.2032,0.2032,2.0015,140.16,stop,True,False
splash,Off,prose,1,67,658,,0.1717,0.1717,11.4594,58.21,stop,,False
splash,Off,long-code,1,13177,248,,9.7539,9.7539,12.1781,101.91,stop,True,False
splash,Off,short-code,2,110,222,,0.1919,0.1919,1.9961,122.51,stop,True,False
splash,Off,prose,2,67,586,,0.1627,0.1627,11.1315,53.34,stop,,False
splash,Off,long-code,2,13177,247,,9.0498,9.0498,11.4686,101.71,stop,True,False
splash,Off,short-code,3,110,232,,0.1896,0.1896,2.2259,113.45,stop,True,False
splash,Off,prose,3,67,623,,0.1916,0.1916,12.6598,49.89,stop,,False
splash,Off,long-code,3,13177,241,,9.6617,9.6617,11.563,126.25,stop,True,False
plain,High,short-code,1,109,627,,0.1815,10.0728,15.3342,41.38,stop,True,True
plain,High,prose,1,66,887,,0.3389,9.0983,22.0166,40.92,stop,,True
plain,High,long-code,1,13176,676,,23.2624,32.419,40.2669,39.76,stop,True,True
plain,High,short-code,2,109,843,,0.3989,15.4566,20.9219,41.08,stop,True,True
plain,High,prose,2,66,3500,,0.3391,71.3393,86.9035,40.43,stop,,True
plain,High,long-code,2,13176,664,,23.6008,32.5427,40.267,39.84,stop,True,True
plain,High,short-code,3,109,1006,,0.4104,19.9938,24.9504,41.0,stop,True,True
plain,High,prose,3,66,1550,,0.3571,21.5362,38.4632,40.68,stop,,True
plain,High,long-code,3,13176,639,,23.0525,31.0473,39.2457,39.46,stop,True,True
mtp,High,short-code,1,109,544,,0.4161,8.0014,11.0458,51.08,stop,True,True
mtp,High,prose,1,66,2352,,0.4505,40.484,51.9395,45.66,stop,,True
mtp,High,long-code,1,13176,572,,25.9537,32.5781,37.3708,50.01,stop,True,True
mtp,High,short-code,2,109,531,,0.4603,6.755,10.2565,54.1,stop,True,True
mtp,High,prose,2,66,1844,,0.3708,31.2281,42.7432,43.5,stop,,True
mtp,High,long-code,2,13176,680,,25.8621,33.5061,39.3371,50.39,stop,True,True
mtp,High,short-code,3,109,730,,0.52,11.2573,14.5874,51.82,stop,True,True
mtp,High,prose,3,66,3749,,0.3575,66.2357,76.8593,48.99,stop,,True
mtp,High,long-code,3,13176,561,,25.7612,31.8236,36.6154,51.59,stop,True,True
splash,High,short-code,1,109,773,561.0,0.0901,6.3521,7.8385,99.64,stop,True,True
splash,High,prose,1,66,1532,901.0,0.1612,12.9524,17.2161,89.77,stop,,True
splash,High,long-code,1,13176,589,280.0,8.3492,10.5381,13.0456,125.21,stop,True,True
splash,High,short-code,2,109,695,440.0,0.1951,4.6524,6.6347,107.78,stop,True,True
splash,High,prose,2,66,2349,1733.0,0.1637,18.9812,21.723,108.91,stop,,True
splash,High,long-code,2,13176,640,310.0,8.6774,11.2171,13.9325,121.61,stop,True,True
splash,High,short-code,3,109,979,804.0,0.1949,10.2396,10.9861,90.63,stop,True,True
splash,High,prose,3,66,3112,2516.0,0.1676,24.7559,28.9653,108.03,stop,,True
splash,High,long-code,3,13176,604,296.0,8.3422,10.6646,13.1049,126.61,stop,True,True
```

</details>

## Public references

- [Alibaba Qwen 4 release and December 7 MTP update](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [Unsloth MTP sidecar documentation and separate vendor benchmarks](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/main/MTP/README.md)
- [Splash 1.7.8](https://github.com/incoai/splash/releases/tag/1.7.8) and [RadixArk DFlash2 helper](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)

Only synthetic prompts and allowlisted benchmark metrics are published. No model answers, reasoning traces, system logs, private project material, or account details are included.
