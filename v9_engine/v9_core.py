#!/usr/bin/env python3
"""CAIN-42 Superorganism V9 — Self-Contained Core Engine + Two-Stage Powered Self-Improvement Gate.

Combines verified V8 foundations (injectivity probing, 2-stage adversarial falsification,
law-to-inverse compilation, Soft EB yield re-ranking, best-first depth-3 regression) with:
  1. Pluggable symbolic clue guidance (`weighted_clues` invented autonomously by `v9_clue_inventor.py`)
     scored head-to-head against V8's 4 human-written similarity features (`rep_weights`).
  2. `TwoStagePoweredGate`: Stage-1 cheap screen (`n=8`) + Stage-2 independent confirmation retest
     (`n=24` fresh unseen tasks) using exact one-sided McNemar discordant-pair p-values, directly
     measuring and controlling lucky-change noise (Directive 2).
"""
from __future__ import annotations

import collections
import heapq
import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from v9_clue_inventor import batch_clue_similarity


class OpSpec:
    def __init__(self, name: str, arg_types: tuple[str, ...], ret_type: str, fn: Any) -> None:
        self.name = name
        self.arg_types = tuple(arg_types)
        self.ret_type = ret_type
        self.fn = fn


class DomainDSL:
    name: str = "abstract"
    primary_type: str = "T"

    def ops(self) -> list[OpSpec]:
        raise NotImplementedError

    def constants(self) -> list[tuple[str, Any, str]]:
        raise NotImplementedError

    def sample_inputs(self, rng: random.Random, n: int) -> list[Any]:
        raise NotImplementedError

    def adversarial_inputs(self) -> list[Any]:
        raise NotImplementedError

    def sample_aux(self, typ: str, primary_val: Any, rng: random.Random, adversarial: bool = False) -> Any:
        raise NotImplementedError

    def perturb(self, val: Any, mode: int, rng: random.Random) -> Any:
        raise NotImplementedError

    def eq(self, a: Any, b: Any) -> bool:
        return a == b

    def val_key(self, v: Any) -> Any:
        return v

    def valid_val(self, v: Any) -> bool:
        return v is not None

    def handwritten_inverses(self) -> list[dict[str, Any]]:
        raise NotImplementedError


@dataclass
class V9Ledger:
    probe_ops: int = 0
    law_discovery_ops: int = 0
    invent_r1_ops: int = 0
    validate_r1_ops: int = 0
    invent_r2_ops: int = 0
    validate_r2_ops: int = 0
    g3_profile_ops: int = 0
    human_rep_ops: int = 0
    clue_invention_ops: int = 0
    stage1_gate_ops: int = 0
    stage2_confirm_ops: int = 0
    rejected_ops: int = 0

    @property
    def total_discovery_ops(self) -> int:
        return (
            self.probe_ops + self.law_discovery_ops + self.invent_r1_ops + self.validate_r1_ops
            + self.invent_r2_ops + self.validate_r2_ops + self.g3_profile_ops
            + self.human_rep_ops + self.clue_invention_ops + self.stage1_gate_ops + self.stage2_confirm_ops
        )

    def clone(self) -> "V9Ledger":
        return V9Ledger(**{k: getattr(self, k) for k in self.__dataclass_fields__})

    def to_dict(self) -> dict[str, int]:
        d = {k: getattr(self, k) for k in self.__dataclass_fields__}
        d["total_discovery_ops"] = self.total_discovery_ops
        return d


@dataclass
class AlgebraicLaws:
    involutions: set[str] = field(default_factory=set)
    idempotents: set[str] = field(default_factory=set)
    unary_cancellations: set[tuple[str, str]] = field(default_factory=set)
    binary_cancellations: set[tuple[str, str]] = field(default_factory=set)
    identities: set[tuple[str, Any]] = field(default_factory=set)
    commutatives: set[str] = field(default_factory=set)

    def count(self) -> int:
        return (
            len(self.involutions) + len(self.idempotents)
            + len(self.unary_cancellations) + len(self.binary_cancellations)
            + len(self.identities) + len(self.commutatives)
        )

    def should_prune_unary(self, op_name: str, child_ast: tuple) -> bool:
        if child_ast[0] == "app":
            ch = child_ast[1]
            if ch == op_name and (op_name in self.involutions or op_name in self.idempotents):
                return True
            if (op_name, ch) in self.unary_cancellations:
                return True
        return False

    def should_prune_binary(self, op_name: str, a_ast: tuple, b_ast: tuple) -> bool:
        if b_ast[0] == "const" and (op_name, b_ast[1]) in self.identities:
            return True
        if a_ast[0] == "app" and len(a_ast) == 4:
            if (op_name, a_ast[1]) in self.binary_cancellations and a_ast[3] == b_ast:
                return True
        if op_name in self.commutatives and str(a_ast) > str(b_ast):
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "involutions": sorted(self.involutions),
            "idempotents": sorted(self.idempotents),
            "unary_cancellations": sorted([list(p) for p in self.unary_cancellations]),
            "binary_cancellations": sorted([list(p) for p in self.binary_cancellations]),
            "identities": sorted([[op, repr(c)] for op, c in self.identities]),
            "total_laws": self.count(),
        }


# ============================================================================
# V8 Human-Written 4-Feature Baseline (Kept ONLY for Head-to-Head Comparison!)
# ============================================================================

def _to_seq(v: Any) -> tuple:
    if isinstance(v, str):
        return tuple(ord(c) for c in v)
    if isinstance(v, (tuple, list)):
        return tuple(v)
    return (v,)


def human_4features(a: Any, b: Any) -> tuple[float, float, float, float]:
    sa, sb = _to_seq(a), _to_seq(b)
    la, lb = len(sa), len(sb)
    if la == 0 and lb == 0:
        return (1.0, 1.0, 1.0, 1.0)
    ml = max(la, lb)
    f0 = sum(1 for i in range(min(la, lb)) if sa[i] == sb[i]) / ml
    ca, cb = collections.Counter(sa), collections.Counter(sb)
    inter = sum((ca & cb).values())
    union = sum((ca | cb).values())
    f1 = inter / union if union else 0.0
    f2 = 1.0 / (1.0 + abs(la - lb))
    if la >= 2 and lb >= 2 and isinstance(sa[0], int) and isinstance(sb[0], int):
        da = collections.Counter(sa[i + 1] - sa[i] for i in range(la - 1))
        db = collections.Counter(sb[i + 1] - sb[i] for i in range(lb - 1))
        di = sum((da & db).values())
        du = sum((da | db).values())
        f3 = di / du if du else 0.0
    else:
        f3 = f0
    return (f0, f1, f2, f3)


def batch_human4_similarity(vals_a: tuple, vals_b: tuple, weights: tuple[float, float, float, float]) -> float:
    k = min(3, len(vals_a), len(vals_b))
    if k == 0:
        return 0.0
    w0, w1, w2, w3 = weights
    tot = 0.0
    for i in range(k):
        f0, f1, f2, f3 = human_4features(vals_a[i], vals_b[i])
        tot += w0 * f0 + w1 * f1 + w2 * f2 + w3 * f3
    return tot / k


def discover_human4_weights(domain: DomainDSL, regs: list[dict[str, Any]], vals: list[Any], rng: random.Random, ledger: V9Ledger) -> tuple[float, float, float, float]:
    op_map = {o.name: o for o in domain.ops()}
    singles = [r for r in regs if r.get("kind") == "single" and r["slot"] == 0]
    if len(singles) < 3:
        return (0.4, 0.3, 0.1, 0.2)
    margins = [0.0, 0.0, 0.0, 0.0]
    n_pairs = 0
    for _ in range(36):
        x = rng.choice(vals)
        r1, r2, r_bad = rng.sample(singles, 3)
        op1, op2 = op_map[r1["h_name"]], op_map[r2["h_name"]]
        v1 = None if r1["vtype"] is None else domain.sample_aux(r1["vtype"], x, rng)
        mid = _eval_combiner(op1, 0, x, v1, domain)
        ledger.human_rep_ops += 1
        if mid is None:
            continue
        v2 = None if r2["vtype"] is None else domain.sample_aux(r2["vtype"], mid, rng)
        y = _eval_combiner(op2, 0, mid, v2, domain)
        ledger.human_rep_ops += 1
        if y is None:
            continue
        vbad = None if r_bad["vtype"] is None else domain.sample_aux(r_bad["vtype"], y, rng)
        wrong, c_w = eval_ast(r_bad["inv_ast"], (y,) if r_bad["vtype"] is None else (y, vbad), op_map, domain)
        ledger.human_rep_ops += max(1, c_w)
        if wrong is None or domain.eq(wrong, mid):
            continue
        ft_t = human_4features(mid, x)
        ft_w = human_4features(wrong, x)
        for j in range(4):
            margins[j] += ft_t[j] - ft_w[j]
        n_pairs += 1
    if n_pairs == 0:
        return (0.4, 0.3, 0.1, 0.2)
    pos = [max(0.02, m / n_pairs) for m in margins]
    s = sum(pos)
    return tuple(round(p / s, 4) for p in pos)


# ============================================================================
# Core Evaluation, Injectivity, Validation & Algebraic Law Compilation
# ============================================================================

def eval_ast(ast: tuple, env: tuple, op_map: dict[str, OpSpec], domain: DomainDSL) -> tuple[Any, int]:
    kind = ast[0]
    if kind == "var":
        return env[ast[1]], 0
    if kind == "const":
        return ast[1], 0
    op = op_map[ast[1]]
    args = []
    spent = 1
    for ch in ast[2:]:
        v, c = eval_ast(ch, env, op_map, domain)
        spent += c
        if not domain.valid_val(v):
            return None, spent
        args.append(v)
    try:
        out = op.fn(*args)
    except Exception:
        return None, spent
    return (out, spent) if domain.valid_val(out) else (None, spent)


def ast_size(ast: tuple) -> int:
    return 0 if ast[0] in ("var", "const") else 1 + sum(ast_size(c) for c in ast[2:])


def show_ast(ast: tuple) -> str:
    if ast[0] == "var":
        return ["x", "v", "w"][ast[1]]
    if ast[0] == "const":
        return str(ast[2])
    return f"{ast[1]}({','.join(show_ast(c) for c in ast[2:])})"


def _eval_combiner(op: OpSpec, sl: int, primary: Any, aux: Any, domain: DomainDSL) -> Any:
    try:
        if len(op.arg_types) == 1:
            out = op.fn(primary)
        elif sl == 0:
            out = op.fn(primary, aux)
        else:
            out = op.fn(aux, primary)
    except Exception:
        return None
    return out if domain.valid_val(out) else None


def probe_injectivity(domain: DomainDSL, op: OpSpec, sl: int, vt: str | None, vals: list[Any], rng: random.Random, ledger: V9Ledger, n_probes: int = 18) -> tuple[bool, dict[str, Any]]:
    valid_pairs = 0
    for i in range(n_probes):
        s1 = rng.choice(vals)
        s2 = domain.perturb(s1, i % 6, rng)
        if domain.eq(s1, s2):
            continue
        aux = None if vt is None else domain.sample_aux(vt, s1, rng, adversarial=False)
        y1 = _eval_combiner(op, sl, s1, aux, domain)
        y2 = _eval_combiner(op, sl, s2, aux, domain)
        ledger.probe_ops += 2
        if y1 is None or y2 is None:
            continue
        valid_pairs += 1
        if domain.eq(y1, y2):
            return False, {"valid_pairs": valid_pairs, "collision": True}
    return (valid_pairs >= 4), {"valid_pairs": valid_pairs, "collision": False}


def adversarial_validate_two_stage(domain: DomainDSL, op_map: dict[str, OpSpec], reg: dict[str, Any], vals: list[Any], rng: random.Random, ledger: V9Ledger, stage: str = "R1") -> tuple[bool, dict[str, Any]]:
    adv_vals = domain.adversarial_inputs()
    tot = left_ok = right_ok = nontriv = adv_tot = adv_ok = ops_here = 0
    h_op = op_map[reg["h_name"]]
    sl, vt = reg["slot"], reg["vtype"]

    def run_one(idx: int, is_adv: bool) -> bool:
        nonlocal tot, left_ok, right_ok, nontriv, adv_tot, adv_ok, ops_here
        s = adv_vals[idx % len(adv_vals)] if is_adv else rng.choice(vals)
        aux = None if vt is None else domain.sample_aux(vt, s, rng, adversarial=is_adv)
        y = _eval_combiner(h_op, sl, s, aux, domain)
        ops_here += 1
        if y is None:
            return True
        pred, c_ev = eval_ast(reg["inv_ast"], (y,) if vt is None else (y, aux), op_map, domain)
        ops_here += max(1, c_ev)
        tot += 1
        if is_adv:
            adv_tot += 1
        l_ok = pred is not None and domain.eq(pred, s)
        if l_ok:
            left_ok += 1
            if is_adv:
                adv_ok += 1
        if pred is not None and not domain.eq(pred, y):
            nontriv += 1
        r_ok = False
        if pred is not None:
            re_y = _eval_combiner(h_op, sl, pred, aux, domain)
            ops_here += 1
            r_ok = re_y is not None and domain.eq(re_y, y)
            if r_ok:
                right_ok += 1
        return l_ok and r_ok

    def charge() -> None:
        if stage == "R1":
            ledger.validate_r1_ops += ops_here
        else:
            ledger.validate_r2_ops += ops_here

    for idx in range(8):
        if not run_one(idx, True):
            charge()
            return False, {"stage_rejected": 1, "tot": tot, "ops": ops_here}
    for idx in range(8, 36):
        run_one(idx, idx < 16)
    charge()
    l_acc = left_ok / tot if tot else 0.0
    r_acc = right_ok / tot if tot else 0.0
    a_acc = adv_ok / adv_tot if adv_tot else 0.0
    nt_acc = nontriv / tot if tot else 0.0
    return (tot >= 18 and l_acc >= 0.99 and r_acc >= 0.99 and a_acc >= 0.98 and nt_acc >= 0.40), {"tot": tot, "left_acc": round(l_acc, 4), "ops": ops_here}


def discover_laws_and_compile_inverses(domain: DomainDSL, vals: list[Any], rng: random.Random, ledger: V9Ledger, have_slots: set[tuple[str, int]]) -> tuple[AlgebraicLaws, list[dict[str, Any]]]:
    laws = AlgebraicLaws()
    ops = domain.ops()
    op_map = {o.name: o for o in ops}
    adv = domain.adversarial_inputs()
    test_vals = list(adv[:8]) + [rng.choice(vals) for _ in range(10)]
    unary_p = [o for o in ops if len(o.arg_types) == 1 and o.arg_types[0] == domain.primary_type and o.ret_type == domain.primary_type]
    binary_p = [o for o in ops if len(o.arg_types) == 2 and o.arg_types[0] == domain.primary_type and o.ret_type == domain.primary_type]
    consts_by_type = collections.defaultdict(list)
    for t, cv, _ in domain.constants():
        consts_by_type[t].append(cv)
    compiled: list[dict[str, Any]] = []

    def try_compile(h_name: str, vt: str | None, inv_ast: tuple, origin: str) -> None:
        if (h_name, 0) in have_slots:
            return
        cand = {"id": f"inv:{h_name}:0", "kind": "single", "h_name": h_name, "slot": 0, "vtype": vt, "inv_ast": inv_ast, "inv_repr": show_ast(inv_ast), "round": "G2_LAW_COMPILED", "origin": origin}
        ok_v, vinfo = adversarial_validate_two_stage(domain, op_map, cand, vals, rng, ledger, stage="R2")
        if ok_v:
            cand["validation"] = vinfo
            compiled.append(cand)
            have_slots.add((h_name, 0))

    for f in unary_p:
        ok_inv = ok_idem = True
        valid = nontriv = 0
        for x in test_vals:
            y1 = _eval_combiner(f, 0, x, None, domain)
            ledger.law_discovery_ops += 1
            if y1 is None:
                continue
            y2 = _eval_combiner(f, 0, y1, None, domain)
            ledger.law_discovery_ops += 1
            if y2 is None:
                ok_inv = ok_idem = False
                break
            valid += 1
            if not domain.eq(y1, x):
                nontriv += 1
            if not domain.eq(y2, x):
                ok_inv = False
            if not domain.eq(y2, y1):
                ok_idem = False
            if not ok_inv and not ok_idem:
                break
        if valid >= 10 and nontriv >= 3:
            if ok_inv:
                laws.involutions.add(f.name)
                try_compile(f.name, None, ("app", f.name, ("var", 0)), "involution_law")
            elif ok_idem:
                laws.idempotents.add(f.name)

    for f in unary_p:
        for g in unary_p:
            if f.name == g.name:
                continue
            ok = True
            valid = nontriv = 0
            for x in test_vals[:14]:
                y1 = _eval_combiner(f, 0, x, None, domain)
                ledger.law_discovery_ops += 1
                if y1 is None:
                    continue
                y2 = _eval_combiner(g, 0, y1, None, domain)
                ledger.law_discovery_ops += 1
                if y2 is None or not domain.eq(y2, x):
                    ok = False
                    break
                valid += 1
                if not domain.eq(y1, x):
                    nontriv += 1
            if ok and valid >= 10 and nontriv >= 3:
                laws.unary_cancellations.add((g.name, f.name))
                try_compile(f.name, None, ("app", g.name, ("var", 0)), "unary_cancellation_law")

    for f in binary_p:
        vt = f.arg_types[1]
        for cv in consts_by_type.get(vt, []):
            ok = True
            valid = 0
            for x in test_vals[:10]:
                y = _eval_combiner(f, 0, x, cv, domain)
                ledger.law_discovery_ops += 1
                if y is None or not domain.eq(y, x):
                    ok = False
                    break
                valid += 1
            if ok and valid >= 8:
                laws.identities.add((f.name, cv))

    for f in binary_p:
        for g in binary_p:
            if f.arg_types[1] != g.arg_types[1]:
                continue
            vt = f.arg_types[1]
            ok = True
            valid = nontriv = 0
            for idx, x in enumerate(test_vals[:12]):
                aux = domain.sample_aux(vt, x, rng, adversarial=(idx < 4))
                y1 = _eval_combiner(f, 0, x, aux, domain)
                ledger.law_discovery_ops += 1
                if y1 is None:
                    continue
                y2 = _eval_combiner(g, 0, y1, aux, domain)
                ledger.law_discovery_ops += 1
                if y2 is None or not domain.eq(y2, x):
                    ok = False
                    break
                valid += 1
                if not domain.eq(y1, x):
                    nontriv += 1
            if ok and valid >= 8 and nontriv >= 3:
                laws.binary_cancellations.add((g.name, f.name))
                try_compile(f.name, vt, ("app", g.name, ("var", 0), ("var", 1)), "binary_cancellation_law")

    return laws, compiled


# ============================================================================
# V9 SOLVER: Best-First Depth-3 Guided by CAIN-Invented Symbolic Clue Programs
# ============================================================================

def solve_v9(
    domain: DomainDSL,
    examples: list[tuple[tuple, Any]],
    arg_types: tuple[str, ...],
    regs: list[dict[str, Any]] = (),
    laws: AlgebraicLaws | None = None,
    op_order: list[str] | None = None,
    human4_weights: tuple[float, float, float, float] | None = None,
    weighted_clues: list[tuple[float, dict[str, Any]]] | None = None,
    max_reg_depth: int = 2,
    budget: int = 1700,
    max_cost: int = 5,
    reg_cap_pct: int = 45,
    rng: random.Random | None = None,
    randomize_ops: bool = False,
    reg_usage_out: dict[str, dict[str, int]] | None = None,
) -> tuple[tuple | None, dict[str, Any]]:
    base_ops = domain.ops()
    op_map = {o.name: o for o in base_ops}
    if op_order:
        rank = {name: i for i, name in enumerate(op_order)}
        op_list = sorted(base_ops, key=lambda o: rank.get(o.name, 999))
    elif randomize_ops and rng is not None:
        op_list = list(base_ops)
        rng.shuffle(op_list)
    else:
        op_list = list(base_ops)

    use_bf = (weighted_clues is not None) or (human4_weights is not None)
    nex = len(examples)
    ops_n = 0
    pruned_by_laws = 0
    pool: dict[tuple[str, int], list[tuple[tuple, tuple, tuple]]] = collections.defaultdict(list)
    seen: dict[tuple[str, tuple], tuple] = {}

    inp0_vals = tuple(inp[0] for inp, _ in examples)
    target_vals = tuple(y for _, y in examples)
    target_key = tuple(domain.val_key(y) for y in target_vals)

    def score_vals(v: tuple) -> float:
        if weighted_clues is not None:
            return batch_clue_similarity(v, inp0_vals, weighted_clues)
        if human4_weights is not None:
            return batch_human4_similarity(v, inp0_vals, human4_weights)
        return 0.0

    root_sim = score_vals(target_vals) if use_bf else 0.0
    goals: list[dict[str, Any]] = [
        {"vals": target_vals, "key": target_key, "parent": -1, "reg": None, "v1_ast": None, "depth": 0, "done": 0, "sim": root_sim}
    ]
    goal_keys: dict[tuple, int] = {target_key: 0}
    goal_heap: list[tuple[float, int, int]] = [(-root_sim, 0, 0)]

    def reconstruct(g_idx: int, leaf_ast: tuple) -> tuple[tuple, list[str]]:
        cur = leaf_ast
        used_ids: list[str] = []
        while goals[g_idx]["parent"] >= 0:
            g = goals[g_idx]
            reg = g["reg"]
            used_ids.append(reg["id"])
            h_name = reg["h_name"]
            h_op = op_map[h_name]
            if len(h_op.arg_types) == 1:
                cur = ("app", h_name, cur)
            elif reg["slot"] == 0:
                cur = ("app", h_name, cur, g["v1_ast"])
            else:
                cur = ("app", h_name, g["v1_ast"], cur)
            g_idx = g["parent"]
        return cur, used_ids

    def record_hit(used_ids: list[str]) -> None:
        if reg_usage_out is not None:
            for rid in used_ids:
                reg_usage_out.setdefault(rid, {"ops": 0, "hits": 0})["hits"] += 1

    def add_entry(typ: str, cost: int, ast: tuple, vals: tuple) -> tuple[tuple, bool, list[str]] | None:
        k = tuple(domain.val_key(v) for v in vals)
        if (typ, k) in seen:
            return None
        seen[(typ, k)] = ast
        pool[(typ, cost)].append((ast, vals, k))
        if typ == domain.primary_type and k in goal_keys:
            g_idx = goal_keys[k]
            sol, uids = reconstruct(g_idx, ast)
            record_hit(uids)
            return sol, (g_idx > 0), uids
        return None

    for j, t in enumerate(arg_types):
        vals = tuple(inp[j] for inp, _ in examples)
        hit = add_entry(t, 1, ("var", j), vals)
        if hit:
            return hit[0], {"ops": ops_n, "reg": hit[1], "used_regs": hit[2], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}
    for t, cv, crepr in domain.constants():
        vals = tuple(cv for _ in range(nex))
        add_entry(t, 1, ("const", cv, crepr), vals)

    rops = 0

    def expand_goal(gi: int, c: int) -> tuple[tuple, dict[str, Any]] | None:
        nonlocal ops_n, rops
        g = goals[gi]
        if g["depth"] >= max_reg_depth:
            return None
        for reg in regs:
            rid = reg["id"]
            h_op = op_map[reg["h_name"]]
            sl, vt, inv_ast = reg["slot"], reg["vtype"], reg["inv_ast"]
            inv_sz = max(1, ast_size(inv_ast))
            if vt is None:
                if g["done"] > 0:
                    continue
                v_cands = [(None, None)]
            else:
                v_cands = []
                max_vc = 2 if (use_bf and g["depth"] >= 2) else min(c, 3)
                for vc in range(1, max_vc):
                    if g["done"] >= c - 1 and vc < c - 1:
                        continue
                    for va, vv, _ in pool[(vt, vc)]:
                        v_cands.append((va, vv))
            for va, vv in v_cands:
                if ops_n >= budget or rops * 100 > reg_cap_pct * (ops_n + 400):
                    break
                ops_n += inv_sz
                rops += inv_sz
                if reg_usage_out is not None:
                    reg_usage_out.setdefault(rid, {"ops": 0, "hits": 0})["ops"] += inv_sz
                sub_vals = []
                ok = True
                for x in range(nex):
                    sv, _ = eval_ast(inv_ast, (g["vals"][x],) if vt is None else (g["vals"][x], vv[x]), op_map, domain)
                    if sv is None:
                        ok = False
                        break
                    sub_vals.append(sv)
                if not ok:
                    continue
                ops_n += 1
                rops += 1
                for x in range(nex):
                    chk = _eval_combiner(h_op, sl, sub_vals[x], None if vt is None else vv[x], domain)
                    if chk is None or not domain.eq(chk, g["vals"][x]):
                        ok = False
                        break
                if not ok:
                    continue
                sk = tuple(domain.val_key(v) for v in sub_vals)
                if sk in goal_keys or len(goals) >= 420:
                    continue
                sim = score_vals(tuple(sub_vals)) if use_bf else 0.0
                new_gi = len(goals)
                goals.append({"vals": tuple(sub_vals), "key": sk, "parent": gi, "reg": reg, "v1_ast": va, "depth": g["depth"] + 1, "done": 0, "sim": sim})
                goal_keys[sk] = new_gi
                if use_bf:
                    heapq.heappush(goal_heap, (-(sim - 0.08 * (g["depth"] + 1)), g["depth"] + 1, new_gi))
                if (domain.primary_type, sk) in seen:
                    sol, uids = reconstruct(new_gi, seen[(domain.primary_type, sk)])
                    record_hit(uids)
                    return sol, {"ops": ops_n, "reg": True, "used_regs": uids, "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws, "reg_depth": g["depth"] + 1}
        g["done"] = c - 1
        return None

    for c in range(2, max_cost + 1):
        if regs:
            if use_bf:
                repush = []
                expanded = 0
                max_expand = 18 if c == 2 else 28
                while goal_heap and expanded < max_expand and ops_n < budget and rops * 100 <= reg_cap_pct * (ops_n + 400):
                    prio, d, gi = heapq.heappop(goal_heap)
                    hit = expand_goal(gi, c)
                    if hit is not None:
                        return hit
                    expanded += 1
                    if goals[gi]["depth"] < max_reg_depth:
                        repush.append((prio + 0.05, d, gi))
                for item in repush:
                    heapq.heappush(goal_heap, item)
            else:
                for gi in range(len(goals)):
                    if ops_n >= budget or rops * 100 > reg_cap_pct * (ops_n + 400):
                        break
                    hit = expand_goal(gi, c)
                    if hit is not None:
                        return hit

        for op in op_list:
            ar = len(op.arg_types)
            if ar == 1:
                for a_ast, a_vals, _ in pool[(op.arg_types[0], c - 1)]:
                    if ops_n >= budget:
                        return None, {"ops": ops_n, "reg": False, "used_regs": [], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}
                    if laws is not None and laws.should_prune_unary(op.name, a_ast):
                        pruned_by_laws += 1
                        continue
                    ops_n += 1
                    outs = []
                    ok = True
                    for x in range(nex):
                        try:
                            v = op.fn(a_vals[x])
                        except Exception:
                            ok = False
                            break
                        if not domain.valid_val(v):
                            ok = False
                            break
                        outs.append(v)
                    if ok:
                        hit = add_entry(op.ret_type, c, ("app", op.name, a_ast), tuple(outs))
                        if hit:
                            return hit[0], {"ops": ops_n, "reg": hit[1], "used_regs": hit[2], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}
            elif ar == 2:
                for ca in range(1, c - 1):
                    cb = c - 1 - ca
                    for a_ast, a_vals, _ in pool[(op.arg_types[0], ca)]:
                        for b_ast, b_vals, _ in pool[(op.arg_types[1], cb)]:
                            if ops_n >= budget:
                                return None, {"ops": ops_n, "reg": False, "used_regs": [], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}
                            if laws is not None and laws.should_prune_binary(op.name, a_ast, b_ast):
                                pruned_by_laws += 1
                                continue
                            ops_n += 1
                            outs = []
                            ok = True
                            for x in range(nex):
                                try:
                                    v = op.fn(a_vals[x], b_vals[x])
                                except Exception:
                                    ok = False
                                    break
                                if not domain.valid_val(v):
                                    ok = False
                                    break
                                outs.append(v)
                            if ok:
                                hit = add_entry(op.ret_type, c, ("app", op.name, a_ast, b_ast), tuple(outs))
                                if hit:
                                    return hit[0], {"ops": ops_n, "reg": hit[1], "used_regs": hit[2], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}

    return None, {"ops": ops_n, "reg": False, "used_regs": [], "pool": len(seen), "goals": len(goals), "pruned_by_laws": pruned_by_laws}


def discover_single_inverses_v9(domain: DomainDSL, vals: list[Any], rng: random.Random, ledger: V9Ledger, driver_regs: list[dict[str, Any]], driver_laws: AlgebraicLaws | None, have_slots: set[tuple[str, int]], budget_per_slot: int, stage: str = "R1") -> list[dict[str, Any]]:
    op_map = {o.name: o for o in domain.ops()}
    accepted: list[dict[str, Any]] = []
    is_r2 = stage == "R2"
    for op in domain.ops():
        if op.ret_type != domain.primary_type:
            continue
        for sl, at in enumerate(op.arg_types):
            if at != domain.primary_type or (op.name, sl) in have_slots:
                continue
            vt = None if len(op.arg_types) == 1 else op.arg_types[1 - sl]
            inj_ok, _ = probe_injectivity(domain, op, sl, vt, vals, rng, ledger)
            if not inj_ok:
                continue
            ex = []
            gen_ops = 0
            for _ in range(100):
                s = rng.choice(vals)
                aux = None if vt is None else domain.sample_aux(vt, s, rng, adversarial=False)
                y = _eval_combiner(op, sl, s, aux, domain)
                gen_ops += 1
                if y is not None and not domain.eq(y, s):
                    ex.append(((y,) if vt is None else (y, aux), s))
                if len(ex) == 8:
                    break
            if is_r2:
                ledger.invent_r2_ops += gen_ops
            else:
                ledger.invent_r1_ops += gen_ops
            if len(ex) < 6:
                continue
            arg_types = (domain.primary_type,) if vt is None else (domain.primary_type, vt)
            inv_ast, st = solve_v9(domain, ex, arg_types, regs=driver_regs, laws=driver_laws, budget=budget_per_slot, max_cost=4)
            if is_r2:
                ledger.invent_r2_ops += st["ops"]
            else:
                ledger.invent_r1_ops += st["ops"]
            if inv_ast is None or ast_size(inv_ast) > 6:
                ledger.rejected_ops += st["ops"]
                continue
            cand = {"id": f"inv:{op.name}:{sl}", "kind": "single", "h_name": op.name, "slot": sl, "vtype": vt, "inv_ast": inv_ast, "inv_repr": show_ast(inv_ast), "round": stage, "used_reg_in_synthesis": bool(st["reg"])}
            ok_v, vinfo = adversarial_validate_two_stage(domain, op_map, cand, vals, rng, ledger, stage=stage)
            if not ok_v:
                ledger.rejected_ops += st["ops"]
                continue
            cand["validation"] = vinfo
            accepted.append(cand)
            have_slots.add((op.name, sl))
    return accepted


def soft_eb_rank_regs(regs: list[dict[str, Any]], usage: dict[str, dict[str, int]], alpha: float = 0.5, beta: float = 50.0) -> list[dict[str, Any]]:
    def key(r: dict[str, Any]) -> tuple[float, int]:
        u = usage.get(r["id"], {"ops": 0, "hits": 0})
        return ((u["hits"] + alpha) / (u["ops"] + beta), 1 if r.get("vtype") is None else 0)
    return sorted(regs, key=key, reverse=True)


def extract_ast_ops(ast: tuple) -> list[str]:
    if ast[0] != "app":
        return []
    out = [ast[1]]
    for c in ast[2:]:
        out.extend(extract_ast_ops(c))
    return out


# ============================================================================
# V9 DIRECTIVE 2: Two-Stage Statistically Powered Noise-Controlled Gate
# ============================================================================

def exact_mcnemar_one_sided(b: int, c: int) -> float:
    """Exact one-sided binomial tail P(Bin(b+c, 0.5) >= b) where b = cand wins & base loses."""
    n = b + c
    if n == 0:
        return 1.0
    if b <= c:
        return 1.0
    num = sum(math.comb(n, k) for k in range(b, n + 1))
    return num / (2 ** n)


class TwoStagePoweredGate:
    """Anti-noise self-improvement gate (Directive 2):
      - Stage 1 (Cheap Screen, n=8): filters out non-promising candidates quickly.
      - Stage 2 (Powered Confirmation Retest on n=24 FRESH unseen tasks): requires exact
        McNemar paired confirmation (p <= 0.125 or net gain >= +2 tasks), non-inflated FPs,
        and ops_ratio <= 1.05 before promotion. Blocks lucky Stage-1 flukes!"""

    def __init__(self, min_s1_gain: int = 1, max_s2_mcnemar_p: float = 0.125, max_s2_ops_ratio: float = 1.05, max_s2_fp_delta: int = 1) -> None:
        self.min_s1_gain = min_s1_gain
        self.max_s2_mcnemar_p = max_s2_mcnemar_p
        self.max_s2_ops_ratio = max_s2_ops_ratio
        self.max_s2_fp_delta = max_s2_fp_delta

    def stage1_screen(self, base_vec: list[bool], cand_vec: list[bool], base_fp: int, cand_fp: int) -> tuple[bool, dict[str, Any]]:
        gain = sum(cand_vec) - sum(base_vec)
        b = sum(1 for bv, cv in zip(base_vec, cand_vec) if cv and not bv)
        c = sum(1 for bv, cv in zip(base_vec, cand_vec) if bv and not cv)
        passed = (gain >= self.min_s1_gain) and (cand_fp - base_fp <= 1)
        return passed, {"s1_gain": gain, "s1_b": b, "s1_c": c, "s1_fp_delta": cand_fp - base_fp, "s1_passed": passed}

    def stage2_confirm(self, base_vec: list[bool], cand_vec: list[bool], base_fp: int, cand_fp: int, base_ops: int, cand_ops: int) -> tuple[bool, dict[str, Any]]:
        b = sum(1 for bv, cv in zip(base_vec, cand_vec) if cv and not bv)
        c = sum(1 for bv, cv in zip(base_vec, cand_vec) if bv and not cv)
        gain = b - c
        p_mc = exact_mcnemar_one_sided(b, c)
        ops_ratio = cand_ops / max(1, base_ops)
        fp_delta = cand_fp - base_fp
        passed = (
            gain > 0
            and (p_mc <= self.max_s2_mcnemar_p or gain >= 2)
            and fp_delta <= self.max_s2_fp_delta
            and ops_ratio <= self.max_s2_ops_ratio
        )
        return passed, {
            "s2_gain": gain,
            "s2_b": b,
            "s2_c": c,
            "s2_mcnemar_p": round(p_mc, 6),
            "s2_fp_delta": fp_delta,
            "s2_ops_ratio": round(ops_ratio, 4),
            "s2_passed": passed,
        }
