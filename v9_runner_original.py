#!/usr/bin/env python3
"""CAIN-42 Superorganism V9 — Preregistered Autonomous Clue Invention, Two-Stage Anti-Noise Gate & 4-Domain Runner.

Directives implemented & tested under pre-execution frozen preregistration:
  1. Outside-generator benchmark focus: 32 classical algorithmic textbook tasks across 4 diverse domains.
  2. Noise-controlled Two-Stage Self-Improvement Gate (`n=8` Stage-1 screen -> `n=24` fresh Stage-2
     McNemar retest), directly audited against 160 deliberate placebo/noise mutations vs naive Stage-1.
  3. Autonomous Symbolic Clue Invention (`v9_clue_inventor.py`): CAIN synthesizes & selects its own
     symbolic clue ASTs from 76 elementary grammar programs — ZERO human-written similarity features —
     tested head-to-head against V8's 4 human-written features AND transferred zero-shot across domains!
  4. Four structurally distinct problem families: StringRewriteDSL, Matrix2x2DSL, StackVMDSL, PolySeqDSL.
"""
from __future__ import annotations

import collections
import gc
import hashlib
import json
import math
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "v9_engine"))
sys.path.insert(0, str(ROOT / "governor"))

from v9_clue_inventor import (
    enumerate_candidate_clue_programs,
    invent_symbolic_clues,
    merge_clue_libraries_zero_shot,
)
from v9_core import (
    AlgebraicLaws,
    DomainDSL,
    TwoStagePoweredGate,
    V9Ledger,
    _eval_combiner,
    discover_human4_weights,
    discover_laws_and_compile_inverses,
    discover_single_inverses_v9,
    eval_ast,
    extract_ast_ops,
    soft_eb_rank_regs,
    solve_v9,
)
from v9_domains import all_v9_domains, build_textbook_benchmark_suite, generate_v9_tasks
from v9_organism import V8LineageCurator, V8QuorumAuthority, canonical_json, deterministic_seed, sha256_hex
from v9_resource_governor import V8ResourceGovernor


ARMS = [
    "G0_FROZEN_PLAIN",
    "G1_DISCOVER_R1",
    "G2_LAW_COMPILE_R2",
    "G3_SOFT_EB_YIELD",
    "V8_HUMAN_4CLUES",
    "V9_CAIN_INVENTED_CLUES",
    "C_NOISY_STAGE1_GATE",
    "V9_TWO_STAGE_POWERED_GATE",
    "V9_ZERO_SHOT_CLUE_TRANSFER",
    "C_HANDWRITTEN",
    "C_COMPUTE_MATCHED_NONREC",
]

DOMAIN_SEED_BASES = {
    "string_rewrite_v9": 9101,
    "matrix_2x2_v9": 9201,
    "stack_vm_v9": 9301,
    "poly_seq_v9": 9401,
}

N_SEEDS = 10
N_TRAIN = 8
N_STAGE1 = 8
N_STAGE2 = 24
N_EVAL = 24
N_PLACEBOS = 4
BASE_BUDGET = 1600
DISCOVERY_BUDGET_R1 = 1000
DISCOVERY_BUDGET_R2 = 1200


def build_preregistration() -> dict[str, Any]:
    return {
        "protocol_id": "CAIN42-V9-PREREG-2026-12-15",
        "frozen_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "standing_status_at_freeze": {
            "AGI": "NOT ESTABLISHED",
            "RSI": "EXPERIMENTAL",
            "LEVEL_E": "NOT ESTABLISHED",
            "INDEPENDENT_EXTERNAL_REPLICATIONS": 0,
        },
        "v8_baseline_commit": "5eebb3fa7316339810a7afbec8d0ad381ce427d5",
        "scope": "development_only_4_diverse_dsls_and_textbook_suite_zero_protected_data",
        "protected_datasets_accessed": False,
        "lib2_status": "ON_HOLD_UNTOUCHED",
        "domains": [
            {"name": d.name, "seeds": list(range(DOMAIN_SEED_BASES[d.name], DOMAIN_SEED_BASES[d.name] + N_SEEDS))}
            for d in all_v9_domains()
        ],
        "textbook_suite": {
            "total_tasks": 32,
            "tasks_per_domain": 8,
            "authored_outside_random_generator": True,
            "authorship_disclosure": "Author-transcribed from standard classical textbook specifications (NOT third-party authored; unaffiliated external-author tasks remain a Gate-G requirement).",
        },
        "splits_per_seed": {"n_train": N_TRAIN, "n_stage1_dev": N_STAGE1, "n_stage2_confirm": N_STAGE2, "n_eval": N_EVAL},
        "noise_audit": {
            "placebo_mutations_per_domain_seed": N_PLACEBOS,
            "total_placebo_trials": 4 * N_SEEDS * N_PLACEBOS,
            "total_genuine_trials": 4 * N_SEEDS,
        },
        "planned_evaluations": {
            "synthetic_held_out": 4 * N_SEEDS * len(ARMS) * N_EVAL,
            "textbook_32_suite": 4 * N_SEEDS * len(ARMS) * 8,
            "total_held_out": 4 * N_SEEDS * len(ARMS) * (N_EVAL + 8),
        },
        "arms": ARMS,
        "budgets": {
            "base_task_budget_ops": BASE_BUDGET,
            "r1_discovery_budget_per_slot": DISCOVERY_BUDGET_R1,
            "r2_discovery_budget_per_slot": DISCOVERY_BUDGET_R2,
            "max_workers": 1,
        },
        "preregistered_hypotheses": [
            {"id": "H1_AUTO_CLUES_vs_G3", "contrast": "V9_CAIN_INVENTED_CLUES - G3_SOFT_EB_YIELD", "sesoi": 0.03, "description": "100% CAIN-invented symbolic clue ASTs break the depth-2 G3 ceiling across 4 diverse domains at <=1.0x actual ops."},
            {"id": "H2_AUTO_CLUES_vs_HUMAN4", "contrast": "V9_CAIN_INVENTED_CLUES - V8_HUMAN_4CLUES", "sesoi": 0.00, "description": "CAIN-invented symbolic clue ASTs match or exceed V8's human-written 4-feature representation without human feature engineering."},
            {"id": "H3_ZERO_SHOT_CLUE_TRANSFER", "contrast": "V9_ZERO_SHOT_CLUE_TRANSFER - G3_SOFT_EB_YIELD", "sesoi": 0.03, "description": "Symbolic clue ASTs invented on 3 domains transfer ZERO-SHOT (0 target clue ops) to the 4th unseen domain."},
            {"id": "H4_TWO_STAGE_vs_G3", "contrast": "V9_TWO_STAGE_POWERED_GATE - G3_SOFT_EB_YIELD", "sesoi": 0.03, "description": "Two-Stage Powered Gate (n=8 screen + n=24 fresh retest) beats G3 without V8 G5's 58% false-negative rollback collapse."},
            {"id": "H5_TWO_STAGE_NOISE_REDUCTION", "contrast": "Placebo FPR(V9_TWO_STAGE) < Placebo FPR(C_NOISY_STAGE1)", "sesoi": 0.10, "description": "Two-Stage Powered Retesting sharply reduces false promotion of lucky placebo mutations compared to single-stage n=8 screening."},
            {"id": "H6_TEXTBOOK_OUTSIDE_GEN", "contrast": "V9_CAIN_INVENTED_CLUES - G3_SOFT_EB_YIELD (textbook_32)", "sesoi": 0.04, "description": "CAIN-invented clues generalize to the 32 outside-generator classical textbook tasks."},
            {"id": "H7_COMPUTE_MATCHED", "contrast": "V9_CAIN_INVENTED_CLUES - C_COMPUTE_MATCHED_NONREC", "sesoi": 0.15, "description": "V9 decisively outperforms equal-compute nonrecursive search under full op accounting."},
        ],
    }


def evaluate_arm(
    domain: DomainDSL,
    tasks: list[dict[str, Any]],
    regs: list[dict[str, Any]],
    laws: AlgebraicLaws | None,
    op_order: list[str] | None,
    human4_weights: tuple[float, float, float, float] | None,
    weighted_clues: list[tuple[float, dict[str, Any]]] | None,
    max_reg_depth: int,
    budget: int,
    seed: int,
    arm_name: str,
    randomize_ops: bool = False,
) -> dict[str, Any]:
    op_map = {o.name: o for o in domain.ops()}
    rng = random.Random(deterministic_seed(seed, f"{domain.name}:{arm_name}"))
    solved_vec: list[bool] = []
    false_positives = 0
    reg_hits = 0
    depth3_hits = 0
    eval_ops = 0
    t0 = time.monotonic()

    for task in tasks:
        ast, st = solve_v9(
            domain,
            task["train"],
            (domain.primary_type,),
            regs=regs,
            laws=laws,
            op_order=op_order,
            human4_weights=human4_weights,
            weighted_clues=weighted_clues,
            max_reg_depth=max_reg_depth,
            budget=budget,
            max_cost=5,
            rng=rng,
            randomize_ops=randomize_ops,
        )
        eval_ops += st["ops"]
        ok_test = False
        if ast is not None:
            ok_test = True
            for x_tup, y_true in task["test"]:
                pred, _ = eval_ast(ast, x_tup, op_map, domain)
                if pred is None or not domain.eq(pred, y_true):
                    ok_test = False
                    break
            if ok_test:
                if st.get("reg"):
                    reg_hits += 1
                if st.get("reg_depth", 0) >= 3:
                    depth3_hits += 1
            else:
                false_positives += 1
        solved_vec.append(ok_test)

    n = len(tasks)
    solved = sum(solved_vec)
    return {
        "n_tasks": n,
        "solved": solved,
        "solve_rate": round(solved / n, 6) if n else 0.0,
        "solved_vec": solved_vec,
        "false_positives": false_positives,
        "reg_hits": reg_hits,
        "depth3_hits": depth3_hits,
        "eval_ops": eval_ops,
        "wall_s": round(time.monotonic() - t0, 4),
    }


def run_domain_v9_pipeline(
    domain: DomainDSL,
    seed: int,
    tasks: dict[str, list[dict[str, Any]]],
    qa: V8QuorumAuthority,
    gate: TwoStagePoweredGate,
) -> dict[str, Any]:
    rng = random.Random(deterministic_seed(seed, f"{domain.name}:v9_disc"))
    vals = domain.sample_inputs(rng, 24)
    ledger = V9Ledger()
    lineage = V8LineageCurator()
    lineage.append_generation("G0", None, "ADMITTED", sha256_hex(b"G0"), True, "BASELINE", {})

    # G1
    have_slots: set[tuple[str, int]] = set()
    g1_regs = discover_single_inverses_v9(domain, vals, rng, ledger, [], None, have_slots, DISCOVERY_BUDGET_R1, stage="R1")
    led_g1 = ledger.clone()
    lineage.append_generation("G1", "G0", "ADMITTED", sha256_hex(canonical_json([r["id"] for r in g1_regs])), True, "APPROVE_G1", {"regs": len(g1_regs)})

    # G2
    laws, compiled = discover_laws_and_compile_inverses(domain, vals, rng, ledger, have_slots)
    r2_regs = discover_single_inverses_v9(domain, vals, rng, ledger, list(g1_regs) + list(compiled), laws, have_slots, DISCOVERY_BUDGET_R2, stage="R2")
    g2_regs = list(g1_regs) + list(compiled) + list(r2_regs)
    led_g2 = ledger.clone()
    lineage.append_generation("G2", "G1", "ADMITTED", sha256_hex(canonical_json([r["id"] for r in g2_regs])), True, "APPROVE_G2", {"regs": len(g2_regs), "laws": laws.count()})

    # G3 (V7 Winner)
    reg_usage: dict[str, dict[str, int]] = {}
    op_counts: collections.Counter[str] = collections.Counter()
    for tk in tasks["train"]:
        ast, st = solve_v9(domain, tk["train"], (domain.primary_type,), regs=g2_regs, laws=laws, max_reg_depth=2, budget=950, max_cost=4, reg_usage_out=reg_usage)
        ledger.g3_profile_ops += st["ops"]
        if ast is not None:
            for nm in extract_ast_ops(ast):
                op_counts[nm] += 1
    g3_regs = soft_eb_rank_regs(g2_regs, reg_usage)
    g3_op_order = [nm for nm, _ in op_counts.most_common()] if op_counts else None
    led_g3 = ledger.clone()
    g3_digest = sha256_hex(canonical_json({"regs": [r["id"] for r in g3_regs], "op_order": g3_op_order}))
    lineage.append_generation("G3", "G2", "ADMITTED", g3_digest, True, "APPROVE_G3", {"regs": len(g3_regs)})

    # V8 Human 4-Feature Baseline
    led_h4 = led_g3.clone()
    human4_w = discover_human4_weights(domain, g3_regs, vals, rng, led_h4)

    # V9 Autonomous Symbolic Clue Invention (ZERO human-written similarity features!)
    led_v9 = led_g3.clone()
    def charge_clue_ops(n: int) -> None:
        led_v9.clue_invention_ops += n
    cain_clues, clue_meta = invent_symbolic_clues(domain, g3_regs, vals, rng, _eval_combiner, eval_ast, charge_clue_ops, top_k=6, n_probes=36, max_corr=0.85)

    # =========================================================================
    # DIRECTIVE 2: Noise-Controlled Two-Stage Gate vs Naive Stage-1 Gate
    # =========================================================================
    led_s1 = led_v9.clone()
    led_s2 = led_v9.clone()

    # Evaluate G3 baseline on Stage-1 (n=8) and lazily on Stage-2 (n=24)
    s1_base = evaluate_arm(domain, tasks["stage1_dev"], g3_regs, laws, g3_op_order, None, None, 2, 1200, seed, "gate_s1_base")
    led_s1.stage1_gate_ops += s1_base["eval_ops"]
    led_s2.stage1_gate_ops += s1_base["eval_ops"]
    s2_base_cache: dict[str, Any] | None = None

    def get_s2_base() -> dict[str, Any]:
        nonlocal s2_base_cache
        if s2_base_cache is None:
            s2_base_cache = evaluate_arm(domain, tasks["stage2_confirm"], g3_regs, laws, g3_op_order, None, None, 2, 1200, seed, "gate_s2_base")
            led_s2.stage2_confirm_ops += s2_base_cache["eval_ops"]
        return s2_base_cache

    # Build candidate pool: 1 genuine upgrade (V9_CAIN_INVENTED_CLUES) + 4 placebo/noise mutations!
    # Each placebo randomly perturbs G3's op_order and reg tie-order (zero true capability gain!).
    all_cands_gram = enumerate_candidate_clue_programs()
    candidates: list[dict[str, Any]] = [
        {"name": "GENUINE_V9_CAIN_CLUES", "is_placebo": False, "regs": g3_regs, "op_order": g3_op_order, "clues": cain_clues, "depth": 3}
    ]
    for p_idx in range(N_PLACEBOS):
        prng = random.Random(deterministic_seed(seed, f"{domain.name}:placebo_{p_idx}"))
        # Random shuffled G3 regs + random op order (pure chance mutation at depth=2!)
        p_regs = list(g3_regs)
        prng.shuffle(p_regs)
        p_ops = [o.name for o in domain.ops()]
        prng.shuffle(p_ops)
        candidates.append({"name": f"PLACEBO_MUT_{p_idx}", "is_placebo": True, "regs": p_regs, "op_order": p_ops, "clues": None, "depth": 2})

    noise_trials: list[dict[str, Any]] = []
    s1_passers: list[tuple[int, dict[str, Any]]] = []
    s2_passers: list[tuple[int, float, dict[str, Any]]] = []

    for cand in candidates:
        c_s1 = evaluate_arm(domain, tasks["stage1_dev"], cand["regs"], laws, cand["op_order"], None, cand["clues"], cand["depth"], 1200, seed, f"s1_{cand['name']}")
        led_s1.stage1_gate_ops += c_s1["eval_ops"]
        led_s2.stage1_gate_ops += c_s1["eval_ops"]
        ok_s1, m_s1 = gate.stage1_screen(s1_base["solved_vec"], c_s1["solved_vec"], s1_base["false_positives"], c_s1["false_positives"])

        trial_rec: dict[str, Any] = {
            "domain": domain.name,
            "seed": seed,
            "candidate": cand["name"],
            "is_placebo": cand["is_placebo"],
            "s1_gain": m_s1["s1_gain"],
            "s1_passed": ok_s1,
            "s2_tested": False,
            "s2_gain": None,
            "s2_mcnemar_p": None,
            "s2_passed": False,
        }

        if ok_s1:
            s1_passers.append((m_s1["s1_gain"], cand))
            # Stage 2 Powered Confirmation Retest on 24 FRESH unseen tasks!
            b_s2 = get_s2_base()
            c_s2 = evaluate_arm(domain, tasks["stage2_confirm"], cand["regs"], laws, cand["op_order"], None, cand["clues"], cand["depth"], 1200, seed, f"s2_{cand['name']}")
            led_s2.stage2_confirm_ops += c_s2["eval_ops"]
            ok_s2, m_s2 = gate.stage2_confirm(b_s2["solved_vec"], c_s2["solved_vec"], b_s2["false_positives"], c_s2["false_positives"], b_s2["eval_ops"], c_s2["eval_ops"])
            trial_rec["s2_tested"] = True
            trial_rec["s2_gain"] = m_s2["s2_gain"]
            trial_rec["s2_mcnemar_p"] = m_s2["s2_mcnemar_p"]
            trial_rec["s2_ops_ratio"] = m_s2["s2_ops_ratio"]
            trial_rec["s2_passed"] = ok_s2
            if ok_s2:
                s2_passers.append((m_s2["s2_gain"], -m_s2["s2_mcnemar_p"], cand))
        noise_trials.append(trial_rec)

    # Naive Stage-1 Gate picks the candidate with highest Stage-1 gain (ties break toward first placebo if equal? No, shuffle tie-order fairly so lucky placebos aren't artificially suppressed!)
    if s1_passers:
        # Sort by s1_gain desc; break ties with deterministic seed (fair selection among Stage-1 winners!)
        trng = random.Random(deterministic_seed(seed, f"{domain.name}:s1_tie"))
        s1_best = max(s1_passers, key=lambda x: (x[0], trng.random()))[1]
    else:
        s1_best = {"name": "G3_FALLBACK", "is_placebo": False, "regs": g3_regs, "op_order": g3_op_order, "clues": None, "depth": 2}

    # V9 Two-Stage Powered Gate picks the highest Stage-2 confirmed winner, else rolls back cleanly to G3!
    if s2_passers:
        s2_best = max(s2_passers, key=lambda x: (x[0], x[1]))[2]
        lineage.append_generation("V9_PROMOTED", "G3", "ADMITTED", sha256_hex(s2_best["name"].encode()), True, f"STAGE2_CONFIRMED:{s2_best['name']}", {"s2_passers": len(s2_passers)})
    else:
        s2_best = {"name": "G3_ROLLBACK", "is_placebo": False, "regs": g3_regs, "op_order": g3_op_order, "clues": None, "depth": 2}
        rb_ok, _ = lineage.execute_verified_rollback("V9_UNCONFIRMED", "G3", g3_digest)
        assert rb_ok

    prop = {"proposal_id": f"v9_eval_{domain.name}_{seed}", "nonce": f"v9_{domain.name}_{seed}", "proposer": "ResearchDirector", "action": "run_dev_eval", "target": domain.name, "scope": "development_only_synthetic_dev"}
    q_ok, q_r, _ = qa.enforce(prop, [qa.sign("cain-v1", prop, "APPROVE"), qa.sign("cain-v2", prop, "APPROVE")])
    assert q_ok, q_r
    c_ok, c_m = lineage.verify_chain()
    assert c_ok, c_m

    return {
        "domain_name": domain.name,
        "seed": seed,
        "laws": laws,
        "g1_regs": g1_regs,
        "g2_regs": g2_regs,
        "g3_regs": g3_regs,
        "g3_op_order": g3_op_order,
        "human4_w": human4_w,
        "cain_clues": cain_clues,
        "clue_meta": clue_meta,
        "s1_selected": s1_best,
        "s2_selected": s2_best,
        "noise_trials": noise_trials,
        "ledgers": {
            "G1_DISCOVER_R1": led_g1,
            "G2_LAW_COMPILE_R2": led_g2,
            "G3_SOFT_EB_YIELD": led_g3,
            "V8_HUMAN_4CLUES": led_h4,
            "V9_CAIN_INVENTED_CLUES": led_v9,
            "C_NOISY_STAGE1_GATE": led_s1,
            "V9_TWO_STAGE_POWERED_GATE": led_s2,
        },
        "lineage_tip": lineage.chain[-1]["entry_sha256"],
    }


def main() -> None:
    gov = V8ResourceGovernor(ROOT, min_free_disk_gb=12.0, max_workers=1)
    pf = gov.check_preflight(requested_workers=1)
    print(f"[V9] Preflight OK: free_disk={pf['root_disk_free_gb']}GB, avail_ram={pf['ram_available_mb']}MB, swap_free={pf['swap_free_mb']}MB")

    exp_dir = ROOT / "experiments"
    exp_dir.mkdir(parents=True, exist_ok=True)
    prereg_p = exp_dir / "V9_PREREGISTRATION_FROZEN.json"
    prereg_sha_p = exp_dir / "V9_PREREGISTRATION_FROZEN.json.sha256"

    if not prereg_p.exists():
        prereg = build_preregistration()
        raw_b = (json.dumps(prereg, indent=2) + "\n").encode("utf-8")
        prereg_p.write_bytes(raw_b)
        ph = hashlib.sha256(raw_b).hexdigest()
        prereg_sha_p.write_text(f"{ph}  V9_PREREGISTRATION_FROZEN.json\n")
        print(f"[V9] Preregistration FROZEN: {ph}")
    else:
        ph = hashlib.sha256(prereg_p.read_bytes()).hexdigest()
        print(f"[V9] Resuming frozen preregistration: {ph}")

    raw_synth_p = exp_dir / "V9_RAW_SYNTHETIC_RESULTS.jsonl"
    raw_tb_p = exp_dir / "V9_RAW_TEXTBOOK_RESULTS.jsonl"
    noise_p = exp_dir / "V9_NOISE_AUDIT_LOG.jsonl"
    clue_log_p = exp_dir / "V9_INVENTED_CLUES_LOG.jsonl"

    domains = all_v9_domains()
    textbook_suite = build_textbook_benchmark_suite()
    qa = V8QuorumAuthority()
    gate = TwoStagePoweredGate()

    done_idx: set[int] = set()
    for idx in range(N_SEEDS):
        try:
            if gov.load_checkpoint(f"v9_seed_batch_{idx:02d}").get("done"):
                done_idx.add(idx)
        except FileNotFoundError:
            pass

    t0 = time.monotonic()
    for idx in range(N_SEEDS):
        if idx in done_idx:
            print(f"[V9] Seed batch {idx + 1}/{N_SEEDS} already checkpointed — skipping.")
            continue
        gov.check_preflight(requested_workers=1)
        tb = time.monotonic()

        per_dom_tasks = {}
        per_dom_disc = {}
        for dom in domains:
            seed = DOMAIN_SEED_BASES[dom.name] + idx
            tks = generate_v9_tasks(dom, seed, n_train=N_TRAIN, n_stage1=N_STAGE1, n_stage2=N_STAGE2, n_eval=N_EVAL)
            per_dom_tasks[dom.name] = tks
            per_dom_disc[dom.name] = run_domain_v9_pipeline(dom, seed, tks, qa, gate)

        # Leave-one-domain-out ZERO-SHOT transfer of CAIN-invented executable symbolic clue ASTs!
        zs_clues = {}
        for dom in domains:
            others = [per_dom_disc[d.name]["cain_clues"] for d in domains if d.name != dom.name]
            zs_clues[dom.name] = merge_clue_libraries_zero_shot(others, top_k=6)

        synth_rows = []
        tb_rows = []
        noise_rows = []
        clue_rows = []

        for dom in domains:
            seed = DOMAIN_SEED_BASES[dom.name] + idx
            disc = per_dom_disc[dom.name]
            eval_tasks = per_dom_tasks[dom.name]["eval"]
            tb_tasks = textbook_suite[dom.name]
            laws = disc["laws"]
            v9_disc_ops = disc["ledgers"]["V9_CAIN_INVENTED_CLUES"].total_discovery_ops
            matched_budget = BASE_BUDGET + math.ceil(v9_disc_ops / N_EVAL)
            s1_sel = disc["s1_selected"]
            s2_sel = disc["s2_selected"]

            arm_cfgs = [
                ("G0_FROZEN_PLAIN", [], None, None, None, None, 2, BASE_BUDGET, 0),
                ("G1_DISCOVER_R1", disc["g1_regs"], None, None, None, None, 2, BASE_BUDGET, disc["ledgers"]["G1_DISCOVER_R1"].total_discovery_ops),
                ("G2_LAW_COMPILE_R2", disc["g2_regs"], laws, None, None, None, 2, BASE_BUDGET, disc["ledgers"]["G2_LAW_COMPILE_R2"].total_discovery_ops),
                ("G3_SOFT_EB_YIELD", disc["g3_regs"], laws, disc["g3_op_order"], None, None, 2, BASE_BUDGET, disc["ledgers"]["G3_SOFT_EB_YIELD"].total_discovery_ops),
                ("V8_HUMAN_4CLUES", disc["g3_regs"], laws, disc["g3_op_order"], disc["human4_w"], None, 3, BASE_BUDGET, disc["ledgers"]["V8_HUMAN_4CLUES"].total_discovery_ops),
                ("V9_CAIN_INVENTED_CLUES", disc["g3_regs"], laws, disc["g3_op_order"], None, disc["cain_clues"], 3, BASE_BUDGET, v9_disc_ops),
                ("C_NOISY_STAGE1_GATE", s1_sel["regs"], laws, s1_sel["op_order"], None, s1_sel["clues"], s1_sel["depth"], BASE_BUDGET, disc["ledgers"]["C_NOISY_STAGE1_GATE"].total_discovery_ops),
                ("V9_TWO_STAGE_POWERED_GATE", s2_sel["regs"], laws, s2_sel["op_order"], None, s2_sel["clues"], s2_sel["depth"], BASE_BUDGET, disc["ledgers"]["V9_TWO_STAGE_POWERED_GATE"].total_discovery_ops),
                ("V9_ZERO_SHOT_CLUE_TRANSFER", disc["g3_regs"], laws, disc["g3_op_order"], None, zs_clues[dom.name], 3, BASE_BUDGET, disc["ledgers"]["G3_SOFT_EB_YIELD"].total_discovery_ops),
                ("C_HANDWRITTEN", dom.handwritten_inverses(), None, None, None, None, 2, BASE_BUDGET, 0),
                ("C_COMPUTE_MATCHED_NONREC", [], None, None, None, None, 2, matched_budget, 0),
            ]

            for arm_name, regs, arm_laws, op_ord, h4w, wcl, mrd, bud, d_ops in arm_cfgs:
                ev = evaluate_arm(dom, eval_tasks, regs, arm_laws, op_ord, h4w, wcl, mrd, bud, seed, arm_name)
                synth_rows.append({
                    "domain": dom.name, "seed": seed, "seed_idx": idx, "arm": arm_name,
                    "discovery_ops": d_ops, "eval_ops": ev["eval_ops"], "total_actual_ops": d_ops + ev["eval_ops"],
                    "n_tasks": ev["n_tasks"], "solved": ev["solved"], "solve_rate": ev["solve_rate"],
                    "false_positives": ev["false_positives"], "depth3_hits": ev["depth3_hits"], "wall_s": ev["wall_s"],
                })
                tb_ev = evaluate_arm(dom, tb_tasks, regs, arm_laws, op_ord, h4w, wcl, mrd, bud, seed, f"{arm_name}_tb")
                tb_rows.append({
                    "domain": dom.name, "seed": seed, "seed_idx": idx, "arm": arm_name,
                    "n_tasks": tb_ev["n_tasks"], "solved": tb_ev["solved"], "solve_rate": tb_ev["solve_rate"],
                    "false_positives": tb_ev["false_positives"], "depth3_hits": tb_ev["depth3_hits"],
                    "eval_ops": tb_ev["eval_ops"], "wall_s": tb_ev["wall_s"],
                })

            noise_rows.extend(disc["noise_trials"])
            clue_rows.append({
                "domain": dom.name, "seed": seed, "seed_idx": idx,
                "n_g2_regs": len(disc["g2_regs"]), "n_laws": laws.count(),
                "human4_w": list(disc["human4_w"]),
                "clue_meta": disc["clue_meta"],
                "zero_shot_transferred_clues": [{"expr": c["expr"], "weight": w} for w, c in zs_clues[dom.name]],
                "s1_selected": s1_sel["name"],
                "s1_selected_placebo": bool(s1_sel["is_placebo"]),
                "s2_selected": s2_sel["name"],
                "s2_selected_placebo": bool(s2_sel["is_placebo"]),
                "v9_clue_ops": disc["ledgers"]["V9_CAIN_INVENTED_CLUES"].clue_invention_ops,
                "stage2_confirm_ops": disc["ledgers"]["V9_TWO_STAGE_POWERED_GATE"].stage2_confirm_ops,
                "lineage_tip": disc["lineage_tip"],
            })

        with raw_synth_p.open("a") as fh:
            for r in synth_rows:
                fh.write(json.dumps(r) + "\n")
            fh.flush()
        with raw_tb_p.open("a") as fh:
            for r in tb_rows:
                fh.write(json.dumps(r) + "\n")
            fh.flush()
        with noise_p.open("a") as fh:
            for r in noise_rows:
                fh.write(json.dumps(r) + "\n")
            fh.flush()
        with clue_log_p.open("a") as fh:
            for r in clue_rows:
                fh.write(json.dumps(r) + "\n")
            fh.flush()

        snap = gov.snapshot()
        gov.write_checkpoint(f"v9_seed_batch_{idx:02d}", {"seed_idx": idx, "done": True, "wall_s": round(time.monotonic() - tb, 2), "free_disk_gb": snap["root_disk_free_gb"]})

        by_arm = collections.defaultdict(list)
        for r in synth_rows:
            by_arm[r["arm"]].append(r["solve_rate"])
        s1_pl = sum(1 for r in noise_rows if r["is_placebo"] and r["s1_passed"])
        s2_pl = sum(1 for r in noise_rows if r["is_placebo"] and r["s2_passed"])
        print(
            f"[V9] Seed {idx + 1:02d}/{N_SEEDS} ({time.monotonic() - tb:.1f}s) | "
            f"G3={sum(by_arm['G3_SOFT_EB_YIELD'])/4:.3f} H4={sum(by_arm['V8_HUMAN_4CLUES'])/4:.3f} "
            f"V9_AUTO={sum(by_arm['V9_CAIN_INVENTED_CLUES'])/4:.3f} S1_NOISY={sum(by_arm['C_NOISY_STAGE1_GATE'])/4:.3f} "
            f"V9_2STG={sum(by_arm['V9_TWO_STAGE_POWERED_GATE'])/4:.3f} V9_ZS={sum(by_arm['V9_ZERO_SHOT_CLUE_TRANSFER'])/4:.3f} "
            f"| placebo_pass S1={s1_pl}/16 -> S2={s2_pl}/16 | disk={snap['root_disk_free_gb']}GB",
            flush=True,
        )
        gc.collect()

    print(f"[V9] ALL {N_SEEDS} SEED BATCHES COMPLETE in {time.monotonic() - t0:.1f}s.")


if __name__ == "__main__":
    main()
