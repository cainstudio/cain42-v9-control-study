#!/usr/bin/env python3
"""Independent analysis for V9-CTRL-1. Stdlib only, no engine imports, exact integer sign-flip test."""
import collections
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent
RND = [f"RANDOM6_{k}" for k in range(5)]
PRIMARY = [("C1 selected - random6 mean", "V9_SELECTED", "RND"), ("C2 selected - no clue", "V9_SELECTED", "BF_D3_NO_CLUE"),
           ("C3 selected - V8 human", "V9_SELECTED", "V8_HUMAN4"), ("C4 selected - G3", "V9_SELECTED", "G3")]
SECONDARY = [("no clue - G3", "BF_D3_NO_CLUE", "G3"), ("random6 mean - G3", "RND", "G3"),
             ("random6 mean - no clue", "RND", "BF_D3_NO_CLUE"), ("plain depth 3 - G3", "PLAIN_D3", "G3"),
             ("G3 budget x2.5 - G3", "G3_BUDGET_x2.5", "G3"), ("selected - G3 budget x2.5", "V9_SELECTED", "G3_BUDGET_x2.5"),
             ("selected - multiset(id) alone", "V9_SELECTED", "ONE_CLUE_multiset_id"), ("selected - selected depth 2", "V9_SELECTED", "V9_SELECTED_D2")]


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def signflip(d):
    dist = collections.Counter({0: 1})
    for x in d:
        nxt = collections.Counter()
        for s, c in dist.items():
            nxt[s + x] += c
            nxt[s - x] += c
        dist = nxt
    return sum(c for s, c in dist.items() if abs(s) >= abs(sum(d))) / 2 ** len(d)


def analyse(rows, suite):
    rows = [r for r in rows if r["suite"] == suite]
    keys = {(r["domain"], r["batch"], r["arm"]) for r in rows}
    assert len(keys) == len(rows), "duplicate rows"
    batches = sorted({r["batch"] for r in rows})
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    assert len(rows) == 4 * len(batches) * len(arms), "missing rows"
    S, N = collections.Counter(), collections.Counter()
    tot = {a: collections.Counter() for a in arms}
    for r in rows:
        assert sum(r["solved_vec"]) == r["solved"] and len(r["solved_vec"]) == r["n"]
        S[r["arm"], r["batch"]] += r["solved"]
        N[r["arm"], r["batch"]] += r["n"]
        for k in ("solved", "n", "fp", "d3", "ops", "clue_calls", "wall_s"):
            tot[r["arm"]][k] += r[k]
    n1 = N["G3", batches[0]]
    # counts scaled by 5 so that the mean of five random draws stays an integer
    val = lambda a, b: sum(S[x, b] for x in RND) if a == "RND" else 5 * S[a, b]
    out = {"n_batches": len(batches), "arms": {}, "primary": [], "secondary": []}
    g = tot["G3"]
    for a in arms:
        t = tot[a]
        out["arms"][a] = {"solved": t["solved"], "n": t["n"], "rate": round(t["solved"] / t["n"], 4), "fp": t["fp"], "d3": t["d3"],
                          "ops_vs_G3": round(t["ops"] / g["ops"], 3), "clue_calls": t["clue_calls"], "wall_vs_G3": round(t["wall_s"] / g["wall_s"], 2)}
    for name, group in (("primary", PRIMARY), ("secondary", SECONDARY)):
        for cid, a, b in group:
            d = [val(a, k) - val(b, k) for k in batches]
            out[name].append({"contrast": cid, "diff_pp": round(100 * sum(d) / len(d) / 5 / n1, 2), "p": round(signflip(d), 6),
                              "wtl": [sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)]})
    order = sorted(range(len(PRIMARY)), key=lambda i: out["primary"][i]["p"])
    prev = 0
    for rank, i in enumerate(order):
        prev = min(1, max(prev, out["primary"][i]["p"] * (len(order) - rank)))
        out["primary"][i]["p_holm"] = round(prev, 6)
    return out


def replay_check(rows, v9dir):
    m = {"G3": "G3_SOFT_EB_YIELD", "V8_HUMAN4": "V8_HUMAN_4CLUES", "V9_SELECTED": "V9_CAIN_INVENTED_CLUES"}
    bad = n = 0
    for suite, f in (("synthetic", "V9_RAW_SYNTHETIC_RESULTS.jsonl"), ("textbook", "V9_RAW_TEXTBOOK_RESULTS.jsonl")):
        raw = {(r["domain"], r["seed"], r["arm"]): (r["solved"], r["eval_ops"], r["false_positives"]) for r in load(Path(v9dir) / f)}
        for r in rows:
            if r["suite"] == suite and r["arm"] in m:
                n += 1
                bad += raw[r["domain"], r["seed"], m[r["arm"]]] != (r["solved"], r["ops"], r["fp"])
    return {"cells_compared": n, "mismatches": bad}


old, new = load(R / "ctrl_v9seeds.jsonl"), load(R / "ctrl_fresh.jsonl")
rep = {"fresh_confirmatory": {s: analyse(new, s) for s in ("synthetic", "textbook")},
       "v9_seeds_exploratory": {s: analyse(old, s) for s in ("synthetic", "textbook")},
       "replay_of_v9_raw": replay_check(old, sys.argv[1] if len(sys.argv) > 1 else R / "v9_raw")}
(R / "ANALYSIS.json").write_text(json.dumps(rep, indent=1) + "\n")
print("replay", rep["replay_of_v9_raw"])
for k in ("fresh_confirmatory", "v9_seeds_exploratory"):
    for s, a in rep[k].items():
        print(f"\n== {k} / {s} / batches={a['n_batches']}")
        for n, t in a["arms"].items():
            print(f"  {n:22s} {100*t['rate']:6.2f}% {t['solved']}/{t['n']} fp={t['fp']} d3={t['d3']} ops={t['ops_vs_G3']} wall={t['wall_vs_G3']} calls={t['clue_calls']}")
        for c in a["primary"] + a["secondary"]:
            print("  ", c)
