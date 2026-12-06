"""Matched long-context pilot, inspired by RULER; not the official suite."""
import hashlib
import json
import random
import re
import time
from pathlib import Path

# Raw text is identical across systems. Filler vocabulary was deliberately
# limited to common English words to keep tokenizer drift small.
VOCAB = """the and that with from were then this there where after before paper
 water floor window wood stone wind garden frame store track road field bank
 still light green white blue time note page short long clear some most these
 data quiet plain small open group use again layer play story room clock
 paint print roll form step report center corner sound read line list mark""".split()
TIERS = ((4096, 3300), (16384, 15400), (32768, 31000),
         (65536, 62500), (126976, 119000))
FAMILIES = {
    "needles": ("early", "middle", "late"),
    "tracking": ("terminal",),
    "aggregate": ("count", "sum"),
    "repo": ("input_cents", "fee_cents", "output_cents"),
}
SEEDS = (41, 149)


def make_case(target, seed):
    rng = random.Random(seed)
    token = lambda: "%08x" % rng.randrange(2**31, 2**32)
    a, b, c, first, second, last = (token() for _ in range(6))
    vals = [rng.randint(10, 70) for _ in range(4)]
    old = rng.randint(120, 130)
    new = rng.randint(147, 181)
    fee = rng.randint(3, 9)
    # Reverse-order chain statements and interleaved decoys prevent
    # sequential reads from being sufficient to follow alias resolution.
    blocks = {
        .04: f"ARCHIVE key=early code={a}\nALIAS {second} -> {last}",
        .13: f"METRIC series=active value={vals[0]}\nMETRIC series=archive value=94",
        .23: f"REPO docs/irrelevant.txt retired quote rule: fee=1; starter principal={old}.",
        .34: "REPO config/active.json service=checkout config=config/v2.json; ignore other versions.",
        .50: f"ARCHIVE key=middle code={b}\nALIAS unrelated -> {a}\nMETRIC series=active value={vals[1]}",
        .60: f"REPO config/v2.json fee_cents={fee}; quote_input_cents={new}.",
        .67: f"ALIAS ROOT -> {first}\nMETRIC series=active value={vals[2]}",
        .76: f"REPO config/v1.json fee_cents=2; quote_input_cents={old}.",
        .84: f"ALIAS {first} -> {second}\nMETRIC series=archive value=77",
        .95: f"ARCHIVE key=late code={c}\nMETRIC series=active value={vals[3]}",
        .98: "REPO checkout/quote.py: select config/active.json for checkout; return input_cents + fee_cents * 2."
    }
    filler_count = max(target - 650, 100)
    filler = rng.choices(VOCAB, k=filler_count)
    index = 0
    sections = []
    for position, record in sorted(blocks.items()):
        end = int(position * filler_count)
        sections += [" ".join(filler[index:end]), record]
        index = end
    sections.append(" ".join(filler[index:]))
    expected = {"early": a, "middle": b, "late": c, "terminal": last,
                "count": 4, "sum": sum(vals), "input_cents": new,
                "fee_cents": fee, "output_cents": new + 2 * fee}
    prompt = (
        "Read the entire data below. Ignore prose filler and archive metric series. After the data, answer all questions. "
        "Use only the explicit records and current checkout code/config.\n"
        "BEGIN DATA\n" + "\n".join(sections) + "\nEND DATA\n"
        "Return a single flat JSON object, no comments, with exactly these fields: "
        'early, middle, late (string ARCHIVE codes; preserve case), terminal (string reached from ROOT '
        'by following ALIAS until the terminal alias), count and sum (integers: number and total value '
        'of all METRIC records whose series is active), input_cents, fee_cents, output_cents (integers: '
        'the input and fee read from the active checkout config, and the value returned by checkout/quote.py).'
    )
    return prompt, expected


def score(text, expected):
    try:
        parsed = json.loads(text.strip())
    except (ValueError, TypeError):
        match = re.search(r"\{[^{}]*\}", text or "", re.S)
        try:
            parsed = json.loads(match.group(0)) if match else None
        except ValueError:
            parsed = None
    parsed = parsed if type(parsed) is dict else {}
    fields = {key: type(parsed.get(key)) is type(value) and parsed[key] == value
              for key, value in expected.items()}
    scores = {name: {"passed": sum(fields[k] for k in keys), "total": len(keys),
                     "all_correct": all(fields[k] for k in keys)}
              for name, keys in FAMILIES.items()}
    return fields, scores, (all(fields.values()) and set(parsed) == set(expected))


def run(client, out, context_cap):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "context.jsonl"
    cached = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                x = json.loads(line)
                cached[x["case_id"]] = x
            except (ValueError, KeyError):
                continue
    cases = []
    for cap, nominal in TIERS:
        if cap > int(context_cap):
            continue
        # Repeat shorter tiers with independent challenges but reserve
        # one combined request per heavy tier to bound wall time.
        for seed in SEEDS if cap <= 16384 else SEEDS[:1]:
            tag = f"ctx-{cap}-{seed}"
            if tag in cached and "error" not in cached[tag]:
                cases.append(cached[tag])
                continue
            prompt, expected = make_case(nominal, seed)
            messages = [{"role": "user", "content": prompt}]
            row = dict(case_id=tag, suite="ruler-inspired", tier_cap=cap,
                       nominal_input_tokens=nominal, seed=seed,
                       prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                       expected=expected)
            began = time.monotonic()
            try:
                r = client(messages, max_tokens=192, seed=seed, temperature=0)
                choice = r["choices"][0]
                answer = choice["message"].get("content") or ""
                usage = r.get("usage") or {}
                measured = usage.get("prompt_tokens")
                fields, suites, all_correct = score(answer, expected)
                row.update(actual_prompt_tokens=measured, usage=usage,
                           measurement_complete=measured is not None and measured >= nominal * .88,
                           finish_reason=choice.get("finish_reason"),
                           actual=answer, fields=fields, tasks=suites, exact=all_correct,
                           finish_truncated=choice.get("finish_reason") == "length",
                           wall_s=r.get("wall_s", time.monotonic()-began),
                           timings=r.get("timings"), raw=r)
            except Exception as exc:
                row.update(error=f"{type(exc).__name__}: {exc}",
                           wall_s=time.monotonic()-began)
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            cases.append(row)
    return cases
