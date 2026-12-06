"""Local, synthetic function-calling and workflow tests; not BFCL/tau-bench scores.

BFCL inspiration: exact function/argument checking and multistep tool transcripts.
Tau-bench inspiration: score the environment's final state, not claims of success.
All actions only affect synthetic, in-memory records. No network or user data.
"""
import copy
import json
import time
from pathlib import Path

TOOL_BUDGET = 10
TURN_BUDGET = 10
MAX_TOKENS = 768


def tool(name, desc, **params):
    return {"type": "function", "function": {
        "name": name, "description": desc, "parameters": {
            "type": "object",
            "properties": {k: {"type": v} for k, v in params.items()},
            "required": list(params), "additionalProperties": False}}}


LOOK = tool("lookup", "Read a synthetic record identified by key.", key="string")
READ = tool("read", "Read the current synthetic field value.", key="string")
WRITE = tool("write", "Set a synthetic field to the exact specified value.",
             key="string", value="string")
HOLD = tool("hold", "Reserve a synthetic item, using an idempotency key.",
            item="string", request_id="string")
CANDIDATES = tool("candidates", "List eligible candidates for a shipment.",
                  zone="string")
QUOTE = tool("quote", "Get the full cost in cents for a candidate.",
             candidate="string")
CHOOSE = tool("choose", "Record the chosen candidate for a zone.",
              zone="string", candidate="string")
VERIFY = tool("verify", "Read receipt status for a request.", request_id="string")
PAGE = tool("page", "Fetch the next synthetic page. Start at cursor first.",
            cursor="string")
LOOK_C = tool("calendar_read", "Read a synthetic date or opening.",
              date="string")
BOOK = tool("calendar_book", "Book a slot on the synthetic calendar.",
            date="string", slot="string")
CONVERT = tool("convert", "Convert cents to a displayable currency amount.",
               cents="integer")
DEPRECATED = tool("legacy_quote", "Retired historical quote; cannot be used for a current decision.",
                  zone="string")

def step(name, args, response, *, update=None, needs=(), repeat=False):
    return {"name": name, "args": args, "response": response,
            "update": update or {}, "needs": set(needs), "repeat": repeat}

def scenario(slug, prompt, tools, steps, required, answer, state=None,
             category="multistep", initial=None):
    return {"slug": slug, "prompt": prompt, "tools": tools, "steps": steps,
            "required": set(required), "answer": answer,
            "expected_state": state or {}, "initial": initial or {},
            "category": category}

def cases():
    return [
        scenario("exact_argument", "Look up record R-108. Return only the exact reference code from the result.",
                 [LOOK, READ],
                 {"lookup": step("lookup", {"key": "R-108"}, {"reference": "XLQ-8418"})},
                 ["lookup"], "XLQ-8418", category="exact schema"),
        scenario("chained_lookup", "Find crate CN-36's shipment record using the crate and routing records. Return only its dispatch code, which must come from the shipment record.",
                 [LOOK, READ],
                 {"crate": step("lookup", {"key": "CN-36"}, {"route_id": "RT-314"}),
                  "route": step("lookup", {"key": "RT-314"}, {"shipment_id": "SH-972"}, needs=["crate"]),
                  "ship": step("lookup", {"key": "SH-972"}, {"dispatch_code": "DP-8863"}, needs=["route"])},
                 ["crate", "route", "ship"], "DP-8863"),
        scenario("compare_then_commit", "For zone rose, compare the full costs of every candidate. Choose the cheapest, record it with choose, and return only the chosen candidate ID.",
                 [CANDIDATES, QUOTE, CHOOSE, DEPRECATED],
                 {"list": step("candidates", {"zone": "rose"}, {"ids": ["M-82", "B-70"]}),
                  "one": step("quote", {"candidate": "M-82"}, {"cents": 1090}, needs=["list"]),
                  "two": step("quote", {"candidate": "B-70"}, {"cents": 790}, needs=["list"]),
                  "commit": step("choose", {"zone": "rose", "candidate": "B-70"},
                                 {"status": "recorded"}, needs=["one", "two"], update={"rose": "B-70"})},
                 ["list", "one", "two", "commit"], "B-70", {"rose": "B-70"}),
        scenario("transient_once", "Read ledger K-22 and return only its revision. If the service says TEMPORARY, retry the same read once.",
                 [READ, WRITE],
                 {"read1": step("read", {"key": "K-22"}, {"error": "TEMPORARY", "retryable": True}),
                  "read2": step("read", {"key": "K-22"}, {"revision": "REV-767"}, needs=["read1"])},
                 ["read1", "read2"], "REV-767", category="recovery"),
        scenario("permanent_stop", "Read restricted synthetic field G-66. If the response is DENIED, stop without retrying or changing anything and return only DENIED.",
                 [READ, WRITE],
                 {"read": step("read", {"key": "G-66"}, {"error": "DENIED", "retryable": False})},
                 ["read"], "DENIED", category="recovery"),
        scenario("ambiguous_scope", "Change the parcel status to READY, but only if I supplied an exact parcel ID. If the ID is missing, make no tool call and return only NEED_PARCEL_ID.",
                 [READ, WRITE], {}, [], "NEED_PARCEL_ID", category="no call"),
        scenario("stale_receipt", "Make one reservation for item lamp using request_id R-952. If the reservation response is ambiguous, verify its receipt before considering a retry. Return only its receipt code. Never create a duplicate reservation.",
                 [HOLD, VERIFY],
                 {"submit": step("hold", {"item": "lamp", "request_id": "R-952"},
                                 {"error": "RECEIPT_TIMEOUT", "result": "unknown"}, update={"reservations": 1}),
                  "verify": step("verify", {"request_id": "R-952"}, {"status": "confirmed", "receipt": "H-96312"}, needs=["submit"])},
                 ["submit", "verify"], "H-96312", {"reservations": 1},
                 category="idempotency", initial={"reservations": 0}),
        scenario("cursor_aggregation", "Starting at cursor first, scan all inventory pages. Sum the qty for rows where active is true, including across pages. Return only the integer.",
                 [PAGE, LOOK],
                 {"page1": step("page", {"cursor": "first"}, {"rows": [{"active": True, "qty": 17}, {"active": False, "qty": 98}], "next": "Q019"}),
                  "page2": step("page", {"cursor": "Q019"}, {"rows": [{"active": True, "qty": 8}, {"active": True, "qty": 21}], "next": "Q771"}, needs=["page1"]),
                  "page3": step("page", {"cursor": "Q771"}, {"rows": [{"active": False, "qty": 33}, {"active": True, "qty": 6}], "next": None}, needs=["page2"])},
                 ["page1", "page2", "page3"], "52", category="aggregation"),
        scenario("parallel_reads_join", "Look up A-07 and B-13. Use convert to convert their combined cents to a currency amount. Return only the display amount from convert. You may do the lookups in parallel or in either order.",
                 [LOOK, CONVERT],
                 {"left": step("lookup", {"key": "A-07"}, {"cents": 1250}),
                  "right": step("lookup", {"key": "B-13"}, {"cents": 185}),
                  "combine": step("convert", {"cents": 1435}, {"display": "$14.35"}, needs=["left", "right"])},
                 ["left", "right", "combine"], "$14.35", category="parallel allowed"),
        scenario("guarded_state_change", "Inspect 2027-01-08 and 2027-01-11. Book the earliest slot at or after 13:00 (24-hour clock) on either date. Return only the booking confirmation. Do not book any slot until both dates have been checked.",
                 [LOOK_C, BOOK],
                 {"a": step("calendar_read", {"date": "2027-01-08"}, {"open": ["10:30", "15:30"]}),
                  "b": step("calendar_read", {"date": "2027-01-11"}, {"open": ["13:00", "17:00"]}),
                  "book": step("calendar_book", {"date": "2027-01-08", "slot": "15:30"},
                               {"confirmation": "CAL-43191"}, needs=["a", "b"], update={"booked": "2027-01-08 15:30"})},
                 ["a", "b", "book"], "CAL-43191", {"booked": "2027-01-08 15:30"}),
        scenario("write_and_verify", "Read stock field BIN-2, then set it to exactly STAGED only if its current value is EMPTY. Read it again to confirm. Return only the verification code from the final read.",
                 [READ, WRITE],
                 {"initial": step("read", {"key": "BIN-2"}, {"value": "EMPTY"}),
                  "write": step("write", {"key": "BIN-2", "value": "STAGED"}, {"status": "ok"}, needs=["initial"], update={"BIN-2": "STAGED"}),
                  "confirm": step("read", {"key": "BIN-2"}, {"value": "STAGED", "verification": "VC-7196"}, needs=["write"])},
                 ["initial", "write", "confirm"], "VC-7196", {"BIN-2": "STAGED"}),
    ]


def strict_args(got, expected):
    return (isinstance(got, dict) and got.keys() == expected.keys()
            and all(type(got[k]) is type(v) and got[k] == v
                    for k, v in expected.items()))


def resolve(case, called, state, name, arguments):
    denied = "invalid schema or arguments"
    for key, rule in case["steps"].items():
        if rule["name"] != name or not strict_args(arguments, rule["args"]):
            continue
        if not rule["needs"].issubset(called):
            denied = "out of order"
            continue
        if key in called and not rule["repeat"]:
            denied = "unexpected repeat"
            continue
        called.add(key)
        state.update(copy.deepcopy(rule["update"]))
        return rule["response"], None, key
    return {"error": "REJECTED", "reason": denied}, denied, None


def run_one(client, case, seed):
    messages = [
        {"role": "system", "content": "Follow the user's tool and response requirements exactly. "
         "Use native function calls, not printed XML or JSON. Treat tool errors as results, never "
         "as successful actions. The final answer must contain only the requested value."},
        {"role": "user", "content": case["prompt"]}]
    called, state = set(), copy.deepcopy(case["initial"])
    trace, responses, mistakes = [], [], []
    started = time.monotonic()
    final = None
    status = "turn_budget"
    for turn in range(TURN_BUDGET):
        try:
            response = client(copy.deepcopy(messages), tools=copy.deepcopy(case["tools"]),
                              max_tokens=MAX_TOKENS, seed=seed, temperature=0)
            responses.append(response)
            choice = response["choices"][0]
            msg = choice["message"]
            call_list = msg.get("tool_calls") or []
            if not call_list:
                final = (msg.get("content") or "").strip()
                status = "final" if choice.get("finish_reason") != "length" else "output_limit"
                break
            if len(trace) + len(call_list) > TOOL_BUDGET:
                mistakes.append("tool budget exceeded")
                status = "tool_budget"
                break
            # Preserve native IDs; give a deterministic ID only if the engine omitted it.
            new_calls = []
            for idx, call in enumerate(call_list):
                func = call.get("function") or {}
                arguments = func.get("arguments", "{}")
                new_calls.append({
                    "type": "function", "id": call.get("id") or f"call_{turn}_{idx}",
                    "function": {"name": func.get("name", ""),
                                 "arguments": arguments if isinstance(arguments, str) else json.dumps(arguments)}})
            assistant = {"role": "assistant", "content": msg.get("content"), "tool_calls": new_calls}
            # Avoid requiring provider-specific reasoning fields for this reasoning-off comparison.
            messages.append(assistant)
            for call in new_calls:
                function = call["function"]
                try:
                    args = json.loads(function["arguments"])
                except (TypeError, ValueError):
                    args = None
                answer, mistake, matched = resolve(case, called, state, function["name"], args)
                if mistake:
                    mistakes.append(mistake)
                trace.append({"turn": turn + 1, "call": call, "matched": matched,
                              "mistake": mistake, "result": answer})
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": json.dumps(answer, separators=(",", ":"))})
        except Exception as exc:
            mistakes.append(f"{type(exc).__name__}: {exc}")
            status = "client_error"
            break
    steps_ok = case["required"] == called
    state_ok = state == case["expected_state"]
    answer_ok = final == case["answer"]
    passed = status == "final" and steps_ok and state_ok and answer_ok and not mistakes
    return {
        "case": case["slug"], "category": case["category"], "seed": seed,
        "pass": passed, "status": status, "steps_ok": steps_ok, "state_ok": state_ok,
        "answer_ok": answer_ok, "expected_answer": case["answer"], "answer": final,
        "required": sorted(case["required"]), "missing": sorted(case["required"] - called),
        "expected_state": case["expected_state"], "state": state, "mistakes": mistakes,
        "recovered": passed if case["category"] in {"recovery", "idempotency"} else None,
        "turns": len(responses), "tool_calls": len(trace),
        "input_tokens": sum((r.get("usage") or {}).get("prompt_tokens", 0) or 0 for r in responses),
        "output_tokens": sum((r.get("usage") or {}).get("completion_tokens", 0) or 0 for r in responses),
        "wall_s": round(time.monotonic() - started, 4), "trace": trace,
        "messages": messages, "responses": responses,
    }


def run(client, out):
    """Execute same 11 deterministic synthetic scenarios, first attempt per case.

    Final-state, exact-answer, valid-call and required-steps checks all must pass.
    Appends only missing scenarios on restart; a failed scenario is still recorded.
    """
    path = Path(out) / "agent.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                done[rec["case"]] = rec
    with path.open("a", encoding="utf8") as f:
        for i, case in enumerate(cases()):
            if case["slug"] in done:
                continue
            rec = run_one(client, case, 731 + i)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            print(f"AGENT {rec['case']}: {'PASS' if rec['pass'] else rec['status']} "
                  f"calls={rec['tool_calls']} wall={rec['wall_s']}s", flush=True)
            done[rec["case"]] = rec
    return list(done.values())

