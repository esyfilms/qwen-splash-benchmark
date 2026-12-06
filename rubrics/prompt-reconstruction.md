# Prompt reconstruction

Use the sources and ordered identifiers in the manifests. Inputs are zero-shot.

**Coding.** Fetch each pinned EvalPlus row by task ID. Prefix its upstream prompt exactly as follows (substitute the row's entry-point name):

    Implement this Python task. Use Python standard library only, with no file/network access. Return only complete Python source defining {entry_point} (include its def line).

There are two newlines between this prefix and the upstream prompt. Use the base and plus inputs from the pinned releases.

**Reasoning.** Use the GSM8K line index or BBH example index (both zero-based), the MATH-500 unique ID, or the ARC-Challenge item ID/row index. For ARC, append two newlines and the four options on separate lines, relabelled A–D in source order. Append two newlines and one of these suffixes exactly:

    Work it out briefly. On the last line put one option letter only (for example, FINAL: C).

    Work it out briefly. On the last line put one signed integer, decimal, or plain fraction, expressed in the units requested by the question but without a unit label (for example, FINAL: -3/4).

Use the first for ARC and BBH, the second for GSM8K and MATH-500. ARC scoring maps the original key into the A–D relabeling; GSM8K uses the value after ####. BBH uses the original option letter and MATH-500 the supplied answer, normalized numerically.

**Custom cases.** Prompt files are directly readable. Simulated record and tool cases are defined in the harness excerpts. The long-context generator contains the actual request template and scorer. The Loud Paper public brief omits the proprietary instructions that were appended during the original run.
