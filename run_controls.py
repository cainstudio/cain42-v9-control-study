#!/usr/bin/env python3
"""V9-CTRL-1: does clue content matter, or only depth-3 best-first search?
usage: run_controls.py START END OUT   (batch indices; 0-9 = V9's own seeds, 100-119 = fresh)"""
import sys, json, time, random, hashlib, math
from pathlib import Path
R = Path(__file__).resolve().parent
for p in (R, R/"v9_engine", R/"governor"): sys.path.insert(0, str(p))
import collections
import v9_runner_original as V
import v9_core as K, v9_clue_inventor as CI
from v9_domains import all_v9_domains, generate_v9_tasks, build_textbook_benchmark_suite
from v9_organism import deterministic_seed

CANDS = CI.enumerate_candidate_clue_programs()
BY = {c["expr"]: c for c in CANDS}
CALLS = [0]
_orig = CI.clue_similarity
def counted(cl, a, b):
    CALLS[0] += 1
    return _orig(cl, a, b)
CI.clue_similarity = counted

def discover(dom, seed, tasks):
    """Same statements and RNG order as run_domain_v9_pipeline up to clue invention; gate skipped."""
    rng = random.Random(deterministic_seed(seed, f"{dom.name}:v9_disc"))
    vals = dom.sample_inputs(rng, 24)
    L = K.V9Ledger(); have = set()
    g1 = K.discover_single_inverses_v9(dom, vals, rng, L, [], None, have, V.DISCOVERY_BUDGET_R1, stage="R1")
    laws, comp = K.discover_laws_and_compile_inverses(dom, vals, rng, L, have)
    r2 = K.discover_single_inverses_v9(dom, vals, rng, L, list(g1)+list(comp), laws, have, V.DISCOVERY_BUDGET_R2, stage="R2")
    g2 = list(g1)+list(comp)+list(r2)
    usage = {}; cnt = collections.Counter()
    for tk in tasks["train"]:
        ast, st = K.solve_v9(dom, tk["train"], (dom.primary_type,), regs=g2, laws=laws, max_reg_depth=2, budget=950, max_cost=4, reg_usage_out=usage)
        if ast is not None:
            for nm in K.extract_ast_ops(ast): cnt[nm] += 1
    g3 = K.soft_eb_rank_regs(g2, usage)
    order = [n for n, _ in cnt.most_common()] if cnt else None
    h4 = K.discover_human4_weights(dom, g3, vals, rng, K.V9Ledger())
    clues, _ = CI.invent_symbolic_clues(dom, g3, vals, rng, K._eval_combiner, K.eval_ast, lambda n: None, top_k=6, n_probes=36, max_corr=0.85)
    return laws, g3, order, h4, clues

def uniform(cs): return [(1/len(cs), c) for c in cs]

def main():
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    tb = build_textbook_benchmark_suite()
    with out.open("x") as fh:
        for idx in range(a, b):
            t = time.monotonic()
            for dom in all_v9_domains():
                seed = V.DOMAIN_SEED_BASES[dom.name] + idx * (1 if idx < 100 else 1000)
                tk = generate_v9_tasks(dom, seed, 8, 8, 24, 24)
                laws, g3, order, h4, clues = discover(dom, seed, tk)
                B = V.BASE_BUDGET
                arms = [("G3", None, None, 2, B), ("G3_BUDGET_x2.5", None, None, 2, int(B*2.5)),
                        ("PLAIN_D3", None, None, 3, B), ("BF_D3_NO_CLUE", None, [], 3, B),
                        ("V8_HUMAN4", h4, None, 3, B), ("V9_SELECTED", None, clues, 3, B),
                        ("V9_SELECTED_D2", None, clues, 2, B),
                        ("ONE_CLUE_multiset_id", None, uniform([BY["multiset(id(x))"]]), 3, B)]
                for k in range(5):
                    r = random.Random(deterministic_seed(seed, f"{dom.name}:ctrl_random_{k}"))
                    arms.append((f"RANDOM6_{k}", None, uniform(r.sample(CANDS, 6)), 3, B))
                for suite, tasks in (("synthetic", tk["eval"]), ("textbook", tb[dom.name])):
                    for nm, hw, wc, d, bud in arms:
                        CALLS[0] = 0
                        e = V.evaluate_arm(dom, tasks, g3, laws, order, hw, wc, d, bud, seed, nm)
                        fh.write(json.dumps({"suite": suite, "domain": dom.name, "seed": seed, "batch": idx, "arm": nm,
                            "n": e["n_tasks"], "solved": e["solved"], "solved_vec": [int(x) for x in e["solved_vec"]], "fp": e["false_positives"],
                            "d3": e["depth3_hits"], "ops": e["eval_ops"], "clue_calls": CALLS[0], "wall_s": e["wall_s"]}) + "\n")
                fh.flush()
            print(f"batch {idx} {time.monotonic()-t:.1f}s", flush=True)
main()
