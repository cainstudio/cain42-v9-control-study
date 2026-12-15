#!/usr/bin/env python3
"""CAIN-42 Superorganism V9 — Four Structurally Diverse Domains + 32-Task Textbook Benchmark Suite (Directive 4).

Domains (4 structurally distinct computational representations):
  1. StringRewriteDSL (NEW): Character-string ciphers, case flips, half-mirroring, half-interleave, Atbash, Caesar.
  2. Matrix2x2DSL (NEW): 2D 2x2 modular-16 matrix/grid dihedral symmetries (transpose, rot90, flip_h/v, row/col swap) + modular row shear!
  3. StackVMDSL (NEW): 4-register reversible bytecode micro-VM with Feistel CNOT (`xor_r0_r1`), 3-register stack rotation, register arithmetic!
  4. PolySeqDSL (V8 continuity): Non-modular signed discrete-calculus sequences (`prefix_sum`/`adj_diff`, pair swaps, affine shifts).

Strictly Disjoint Splits per Seed:
  - `train` (8 tasks): G3 Soft EB yield profiling
  - `stage1_dev` (8 tasks): Cheap Stage-1 screening of candidate self-improvements
  - `stage2_confirm` (24 FRESH tasks): Statistically powered Stage-2 confirmation retest!
  - `eval` (24 FRESH held-out tasks): Untouched final evaluation split

Outside-Generator Classical Textbook Suite (`build_textbook_benchmark_suite`):
  32 canonical tasks (8 per domain, depth 3-5) modeled on standard textbook algorithms (Rail-Fence,
  Atbash-Caesar, 2D dihedral+shear, Feistel CNOT micro-VM, discrete calculus) — NEVER produced by
  `random_program()`. Honestly documented as author-transcribed textbook specifications (NOT third-party
  authored; unaffiliated external-author benchmarks remain an explicit Gate-G requirement).
"""
from __future__ import annotations

import random
import sys
from pathlib import Path
from typing import Any

# Self-contained imports from v9_core
_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from v9_core import DomainDSL, OpSpec, eval_ast


# ============================================================================
# DOMAIN 4 (V8 Continuity): PolySeqDSL — Signed Integer-Sequence Discrete Calculus
# ============================================================================

def _prefix_sum(s: tuple[int, ...]) -> tuple[int, ...]:
    out = []
    acc = 0
    for v in s:
        acc += v
        out.append(acc)
    return tuple(out)


def _adj_diff(s: tuple[int, ...]) -> tuple[int, ...]:
    return (s[0],) + tuple(s[i] - s[i - 1] for i in range(1, len(s))) if s else s


def _swap_pairs(s: tuple[int, ...]) -> tuple[int, ...]:
    lst = list(s)
    for i in range(0, len(lst) - 1, 2):
        lst[i], lst[i + 1] = lst[i + 1], lst[i]
    return tuple(lst)


def _seq_rotl(s: tuple[int, ...], k: int) -> tuple[int, ...]:
    if not s:
        return s
    r = k % len(s)
    return s[r:] + s[:r]


def _seq_rotr(s: tuple[int, ...], k: int) -> tuple[int, ...]:
    if not s:
        return s
    r = k % len(s)
    return s[-r:] + s[:-r] if r else s


def _max_pool2(s: tuple[int, ...]) -> tuple[int, ...]:
    if len(s) < 2:
        return s
    out = []
    for i in range(0, len(s) - 1, 2):
        m = max(s[i], s[i + 1])
        out.extend([m, m])
    if len(s) % 2 == 1:
        out.append(s[-1])
    return tuple(out)


class PolySeqDSL(DomainDSL):
    name = "poly_seq_v9"
    primary_type = "P"

    def ops(self) -> list[OpSpec]:
        return [
            OpSpec("rev_seq", ("P",), "P", lambda s: s[::-1]),
            OpSpec("neg_seq", ("P",), "P", lambda s: tuple(-v for v in s)),
            OpSpec("inc_seq", ("P",), "P", lambda s: tuple(v + 1 for v in s)),
            OpSpec("dec_seq", ("P",), "P", lambda s: tuple(v - 1 for v in s)),
            OpSpec("rotl1", ("P",), "P", lambda s: s[1:] + s[:1] if s else s),
            OpSpec("rotr1", ("P",), "P", lambda s: s[-1:] + s[:-1] if s else s),
            OpSpec("swap_pairs", ("P",), "P", _swap_pairs),
            OpSpec("prefix_sum", ("P",), "P", _prefix_sum),
            OpSpec("adj_diff", ("P",), "P", _adj_diff),
            OpSpec("shift_k", ("P", "S"), "P", lambda s, k: tuple(v + k for v in s)),
            OpSpec("unshift_k", ("P", "S"), "P", lambda s, k: tuple(v - k for v in s)),
            OpSpec("srot_k", ("P", "S"), "P", _seq_rotl),
            OpSpec("sunrot_k", ("P", "S"), "P", _seq_rotr),
            OpSpec("affine_neg", ("P", "S"), "P", lambda s, k: tuple(-(v + k) for v in s)),
            OpSpec("rev_shift", ("P", "S"), "P", lambda s, k: tuple(v + k for v in s)[::-1]),
            OpSpec("diff_rev", ("P",), "P", lambda s: _adj_diff(s)[::-1]),
            OpSpec("abs_seq", ("P",), "P", lambda s: tuple(abs(v) for v in s)),
            OpSpec("clip_pos", ("P",), "P", lambda s: tuple(v if v > 0 else 0 for v in s)),
            OpSpec("drop_first", ("P",), "P", lambda s: s[1:] if len(s) > 1 else s),
            OpSpec("max_pool2", ("P",), "P", _max_pool2),
        ]

    def constants(self) -> list[tuple[str, Any, str]]:
        return [("S", 0, "0"), ("S", 1, "1"), ("S", 2, "2"), ("S", 3, "3"), ("S", -2, "-2"), ("S", 5, "5")]

    def sample_inputs(self, rng: random.Random, n: int) -> list[tuple[int, ...]]:
        out = []
        for _ in range(n):
            ln = rng.randint(4, 6)
            arr = [rng.randint(-9, 9) for _ in range(ln)]
            arr[0] = rng.randint(-8, -1)
            arr[-1] = rng.randint(1, 8)
            out.append(tuple(arr))
        return out

    def adversarial_inputs(self) -> list[tuple[int, ...]]:
        return [
            (0,), (-1,), (1,), (0, 0, 0, 0), (-5, 5, -5, 5), (1, -2, 3, -4),
            (-4, 3, -2, 1), (10, -10, 0, 5, -5), (1, 1, 1, 1, 1), (-3, -2, -1, 0),
            (7, 0, -7, 14), (-8, 4, -2, 1, 0), (2, 4, 6, 8), (-1, -1, 2, 2),
            (9, -3, 6, -9, 3), (0, 1, -1, 2, -2, 3), (-6, 6, 0, -6), (5, -1, -2, 4),
        ]

    def sample_aux(self, typ: str, primary_val: Any, rng: random.Random, adversarial: bool = False) -> Any:
        return rng.choice([-3, -2, -1, 1, 2, 3, 5] if adversarial else [-2, 1, 2, 3, 5]) if typ == "S" else None

    def perturb(self, val: tuple[int, ...], mode: int, rng: random.Random) -> tuple[int, ...]:
        if not val:
            return (1,)
        lst = list(val)
        if mode == 0:
            lst[0] = lst[0] + 1 if lst[0] != 0 else -1
            return tuple(lst)
        if mode == 1:
            lst[-1] = lst[-1] + 1
            return tuple(lst)
        if mode == 2:
            for i, v in enumerate(lst):
                if v != 0:
                    lst[i] = -v
                    return tuple(lst)
            lst[0] = -2
            return tuple(lst)
        if mode == 3:
            for i, v in enumerate(lst):
                if v <= 0:
                    lst[i] = v - 1
                    return tuple(lst)
            lst[0] = -1
            return tuple(lst)
        if mode == 4:
            if len(lst) >= 2:
                idx = 0 if lst[0] <= lst[1] else 1
                lst[idx] -= 1
                return tuple(lst)
            lst[0] -= 1
            return tuple(lst)
        lst[len(lst) // 2] += 2
        return tuple(lst)

    def valid_val(self, v: Any) -> bool:
        if v is None:
            return False
        if isinstance(v, tuple):
            return 1 <= len(v) <= 10 and all(isinstance(e, int) and -2000 <= e <= 2000 for e in v)
        if isinstance(v, int):
            return -500 <= v <= 500
        return True

    def handwritten_inverses(self) -> list[dict[str, Any]]:
        return [
            {"id": "hand:rev_seq:0", "kind": "single", "h_name": "rev_seq", "slot": 0, "vtype": None, "inv_ast": ("app", "rev_seq", ("var", 0))},
            {"id": "hand:neg_seq:0", "kind": "single", "h_name": "neg_seq", "slot": 0, "vtype": None, "inv_ast": ("app", "neg_seq", ("var", 0))},
            {"id": "hand:inc_seq:0", "kind": "single", "h_name": "inc_seq", "slot": 0, "vtype": None, "inv_ast": ("app", "dec_seq", ("var", 0))},
            {"id": "hand:dec_seq:0", "kind": "single", "h_name": "dec_seq", "slot": 0, "vtype": None, "inv_ast": ("app", "inc_seq", ("var", 0))},
            {"id": "hand:rotl1:0", "kind": "single", "h_name": "rotl1", "slot": 0, "vtype": None, "inv_ast": ("app", "rotr1", ("var", 0))},
            {"id": "hand:rotr1:0", "kind": "single", "h_name": "rotr1", "slot": 0, "vtype": None, "inv_ast": ("app", "rotl1", ("var", 0))},
            {"id": "hand:swap_pairs:0", "kind": "single", "h_name": "swap_pairs", "slot": 0, "vtype": None, "inv_ast": ("app", "swap_pairs", ("var", 0))},
            {"id": "hand:prefix_sum:0", "kind": "single", "h_name": "prefix_sum", "slot": 0, "vtype": None, "inv_ast": ("app", "adj_diff", ("var", 0))},
            {"id": "hand:adj_diff:0", "kind": "single", "h_name": "adj_diff", "slot": 0, "vtype": None, "inv_ast": ("app", "prefix_sum", ("var", 0))},
            {"id": "hand:shift_k:0", "kind": "single", "h_name": "shift_k", "slot": 0, "vtype": "S", "inv_ast": ("app", "unshift_k", ("var", 0), ("var", 1))},
            {"id": "hand:unshift_k:0", "kind": "single", "h_name": "unshift_k", "slot": 0, "vtype": "S", "inv_ast": ("app", "shift_k", ("var", 0), ("var", 1))},
            {"id": "hand:srot_k:0", "kind": "single", "h_name": "srot_k", "slot": 0, "vtype": "S", "inv_ast": ("app", "sunrot_k", ("var", 0), ("var", 1))},
            {"id": "hand:sunrot_k:0", "kind": "single", "h_name": "sunrot_k", "slot": 0, "vtype": "S", "inv_ast": ("app", "srot_k", ("var", 0), ("var", 1))},
        ]


# ============================================================================
# DOMAIN 1 (NEW): StringRewriteDSL — Character String & Cipher Transformations
# ============================================================================

_ALPHA = "abcdefghijklmnopqrstuvwxyz"


def _caesar(s: str, k: int) -> str:
    out = []
    for ch in s:
        if "a" <= ch <= "z":
            out.append(chr(ord("a") + (ord(ch) - ord("a") + k) % 26))
        elif "A" <= ch <= "Z":
            out.append(chr(ord("A") + (ord(ch) - ord("A") + k) % 26))
        else:
            out.append(ch)
    return "".join(out)


def _atbash(s: str) -> str:
    out = []
    for ch in s:
        if "a" <= ch <= "z":
            out.append(chr(ord("z") - (ord(ch) - ord("a"))))
        elif "A" <= ch <= "Z":
            out.append(chr(ord("Z") - (ord(ch) - ord("A"))))
        else:
            out.append(ch)
    return "".join(out)


def _srot_l(s: str, k: int) -> str:
    if not s:
        return s
    r = k % len(s)
    return s[r:] + s[:r]


def _srot_r(s: str, k: int) -> str:
    if not s:
        return s
    r = k % len(s)
    return s[-r:] + s[:-r] if r else s


def _mirror_halves(s: str) -> str:
    m = len(s) // 2
    return s[:m][::-1] + s[m:][::-1]


def _interleave_halves(s: str) -> str:
    m = (len(s) + 1) // 2
    left, right = s[:m], s[m:]
    out = []
    for i in range(len(left)):
        out.append(left[i])
        if i < len(right):
            out.append(right[i])
    return "".join(out)


def _deinterleave_halves(s: str) -> str:
    return s[0::2] + s[1::2]


def _dedup_adj(s: str) -> str:
    if not s:
        return s
    out = [s[0]]
    for ch in s[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


class StringRewriteDSL(DomainDSL):
    name = "string_rewrite_v9"
    primary_type = "STR"

    def ops(self) -> list[OpSpec]:
        return [
            OpSpec("rev_str", ("STR",), "STR", lambda s: s[::-1]),
            OpSpec("swap_case", ("STR",), "STR", lambda s: s.swapcase()),
            OpSpec("srotl1", ("STR",), "STR", lambda s: s[1:] + s[:1] if s else s),
            OpSpec("srotr1", ("STR",), "STR", lambda s: s[-1:] + s[:-1] if s else s),
            OpSpec("mirror_halves", ("STR",), "STR", _mirror_halves),
            OpSpec("interleave", ("STR",), "STR", _interleave_halves),
            OpSpec("deinterleave", ("STR",), "STR", _deinterleave_halves),
            OpSpec("atbash", ("STR",), "STR", _atbash),
            OpSpec("caesar_k", ("STR", "SH"), "STR", _caesar),
            OpSpec("uncaesar_k", ("STR", "SH"), "STR", lambda s, k: _caesar(s, -k)),
            OpSpec("rot_k", ("STR", "SH"), "STR", _srot_l),
            OpSpec("unrot_k", ("STR", "SH"), "STR", _srot_r),
            # Composite injective targets (multi-op inverses for R2 discovery!)
            OpSpec("caesar_rev", ("STR", "SH"), "STR", lambda s, k: _caesar(s, k)[::-1]),
            OpSpec("atbash_rot", ("STR", "SH"), "STR", lambda s, k: _srot_l(_atbash(s), k)),
            OpSpec("case_caesar", ("STR", "SH"), "STR", lambda s, k: _caesar(s.swapcase(), k)),
            # Lossy distractors (MUST all be rejected by probe_injectivity!)
            OpSpec("lower_only", ("STR",), "STR", lambda s: s.lower()),
            OpSpec("dedup_adj", ("STR",), "STR", _dedup_adj),
            OpSpec("drop_first", ("STR",), "STR", lambda s: s[1:] if len(s) > 1 else s),
            OpSpec("trunc_half", ("STR",), "STR", lambda s: s[: max(1, len(s) // 2)]),
        ]

    def constants(self) -> list[tuple[str, Any, str]]:
        return [("SH", 0, "0"), ("SH", 1, "1"), ("SH", 2, "2"), ("SH", 3, "3"), ("SH", 5, "5"), ("SH", 7, "7")]

    def sample_inputs(self, rng: random.Random, n: int) -> list[str]:
        out = []
        for _ in range(n):
            ln = rng.choice([4, 6, 6, 8])
            chars = [rng.choice("abcdefghijklmABCDEFGHIJKLM") for _ in range(ln)]
            # Include one adjacent duplicate sometimes so dedup_adj collides cleanly
            if ln >= 4:
                chars[2] = chars[1]
            out.append("".join(chars))
        return out

    def adversarial_inputs(self) -> list[str]:
        return [
            "a", "Ab", "aaBB", "abcDEF", "zZaA", "mMnNoO", "helloW", "xXyYzZ",
            "abBAcd", "qWeRtY", "aabbcc", "ABCDEF", "abcdef", "AzByCx",
            "pQrStU", "jkLMno", "cdEFgh", "uvWXyz",
        ]

    def sample_aux(self, typ: str, primary_val: Any, rng: random.Random, adversarial: bool = False) -> Any:
        return rng.choice([1, 2, 3, 5, 7, 13] if adversarial else [1, 2, 3, 5, 7]) if typ == "SH" else None

    def perturb(self, val: str, mode: int, rng: random.Random) -> str:
        if not val:
            return "a"
        if mode == 0:
            # Mutate first char -> catches drop_first
            c0 = "b" if val[0] != "b" else "c"
            return c0 + val[1:]
        if mode == 1:
            # Mutate last char -> catches trunc_half
            cl = "x" if val[-1] != "x" else "y"
            return val[:-1] + cl
        if mode == 2:
            # Flip case of first char -> catches lower_only
            return val[0].swapcase() + val[1:]
        if mode == 3:
            # Duplicate first char -> catches dedup_adj!
            return val[0] + val
        if mode == 4:
            return val[::-1] if val[::-1] != val else ("z" + val[1:])
        mid = len(val) // 2
        cm = "m" if val[mid] != "m" else "n"
        return val[:mid] + cm + val[mid + 1 :]

    def valid_val(self, v: Any) -> bool:
        if v is None:
            return False
        if isinstance(v, str):
            return 1 <= len(v) <= 16
        if isinstance(v, int):
            return -26 <= v <= 26
        return True

    def handwritten_inverses(self) -> list[dict[str, Any]]:
        return [
            {"id": "hand:rev_str:0", "kind": "single", "h_name": "rev_str", "slot": 0, "vtype": None, "inv_ast": ("app", "rev_str", ("var", 0))},
            {"id": "hand:swap_case:0", "kind": "single", "h_name": "swap_case", "slot": 0, "vtype": None, "inv_ast": ("app", "swap_case", ("var", 0))},
            {"id": "hand:srotl1:0", "kind": "single", "h_name": "srotl1", "slot": 0, "vtype": None, "inv_ast": ("app", "srotr1", ("var", 0))},
            {"id": "hand:srotr1:0", "kind": "single", "h_name": "srotr1", "slot": 0, "vtype": None, "inv_ast": ("app", "srotl1", ("var", 0))},
            {"id": "hand:mirror_halves:0", "kind": "single", "h_name": "mirror_halves", "slot": 0, "vtype": None, "inv_ast": ("app", "mirror_halves", ("var", 0))},
            {"id": "hand:interleave:0", "kind": "single", "h_name": "interleave", "slot": 0, "vtype": None, "inv_ast": ("app", "deinterleave", ("var", 0))},
            {"id": "hand:deinterleave:0", "kind": "single", "h_name": "deinterleave", "slot": 0, "vtype": None, "inv_ast": ("app", "interleave", ("var", 0))},
            {"id": "hand:atbash:0", "kind": "single", "h_name": "atbash", "slot": 0, "vtype": None, "inv_ast": ("app", "atbash", ("var", 0))},
            {"id": "hand:caesar_k:0", "kind": "single", "h_name": "caesar_k", "slot": 0, "vtype": "SH", "inv_ast": ("app", "uncaesar_k", ("var", 0), ("var", 1))},
            {"id": "hand:uncaesar_k:0", "kind": "single", "h_name": "uncaesar_k", "slot": 0, "vtype": "SH", "inv_ast": ("app", "caesar_k", ("var", 0), ("var", 1))},
            {"id": "hand:rot_k:0", "kind": "single", "h_name": "rot_k", "slot": 0, "vtype": "SH", "inv_ast": ("app", "unrot_k", ("var", 0), ("var", 1))},
            {"id": "hand:unrot_k:0", "kind": "single", "h_name": "unrot_k", "slot": 0, "vtype": "SH", "inv_ast": ("app", "rot_k", ("var", 0), ("var", 1))},
        ]


# ============================================================================
# DOMAIN 2 (NEW): Matrix2x2DSL — 2D 2x2 Modular-16 Dihedral & Shear Algebra
# ============================================================================

class Matrix2x2DSL(DomainDSL):
    """2x2 matrix [[a,b],[c,d]] mod 16 represented as (a,b,c,d)."""
    name = "matrix_2x2_v9"
    primary_type = "MAT"

    def ops(self) -> list[OpSpec]:
        return [
            OpSpec("transpose", ("MAT",), "MAT", lambda m: (m[0], m[2], m[1], m[3])),
            OpSpec("rot90_cw", ("MAT",), "MAT", lambda m: (m[2], m[0], m[3], m[1])),
            OpSpec("rot90_ccw", ("MAT",), "MAT", lambda m: (m[1], m[3], m[0], m[2])),
            OpSpec("flip_h", ("MAT",), "MAT", lambda m: (m[1], m[0], m[3], m[2])),
            OpSpec("flip_v", ("MAT",), "MAT", lambda m: (m[2], m[3], m[0], m[1])),
            OpSpec("shear_r", ("MAT",), "MAT", lambda m: (m[0], m[1], (m[2] + m[0]) & 15, (m[3] + m[1]) & 15)),
            OpSpec("unshear_r", ("MAT",), "MAT", lambda m: (m[0], m[1], (m[2] - m[0]) & 15, (m[3] - m[1]) & 15)),
            OpSpec("shear_c", ("MAT",), "MAT", lambda m: (m[0], (m[1] + m[0]) & 15, m[2], (m[3] + m[2]) & 15)),
            OpSpec("unshear_c", ("MAT",), "MAT", lambda m: (m[0], (m[1] - m[0]) & 15, m[2], (m[3] - m[2]) & 15)),
            OpSpec("neg_mat", ("MAT",), "MAT", lambda m: tuple((15 - v) for v in m)),
            OpSpec("add_m_k", ("MAT", "MK"), "MAT", lambda m, k: tuple((v + k) & 15 for v in m)),
            OpSpec("sub_m_k", ("MAT", "MK"), "MAT", lambda m, k: tuple((v - k) & 15 for v in m)),
            OpSpec("xor_m_k", ("MAT", "MK"), "MAT", lambda m, k: tuple((v ^ (k & 15)) for v in m)),
            # Composite injective targets
            OpSpec("rot_add", ("MAT", "MK"), "MAT", lambda m, k: tuple((v + k) & 15 for v in (m[2], m[0], m[3], m[1]))),
            OpSpec("shear_flip", ("MAT",), "MAT", lambda m: ((m[2] + m[0]) & 15, (m[3] + m[1]) & 15, m[0], m[1])),
            OpSpec("trans_xor", ("MAT", "MK"), "MAT", lambda m, k: tuple((v ^ (k & 15)) for v in (m[0], m[2], m[1], m[3]))),
            # Lossy distractors (MUST all be rejected!)
            OpSpec("zero_diag", ("MAT",), "MAT", lambda m: (0, m[1], m[2], 0)),
            OpSpec("max_rows", ("MAT",), "MAT", lambda m: (max(m[0], m[1]), max(m[0], m[1]), max(m[2], m[3]), max(m[2], m[3]))),
            OpSpec("clamp7_m", ("MAT",), "MAT", lambda m: tuple(min(v, 7) for v in m)),
            OpSpec("mask_m_k", ("MAT", "MK"), "MAT", lambda m, k: tuple((v & (k & 15)) for v in m)),
        ]

    def constants(self) -> list[tuple[str, Any, str]]:
        return [("MK", 0, "0"), ("MK", 1, "1"), ("MK", 2, "2"), ("MK", 3, "3"), ("MK", 5, "5"), ("MK", 7, "7")]

    def sample_inputs(self, rng: random.Random, n: int) -> list[tuple[int, ...]]:
        return [tuple(rng.randrange(0, 16) for _ in range(4)) for _ in range(n)]

    def adversarial_inputs(self) -> list[tuple[int, ...]]:
        return [
            (0, 0, 0, 0), (15, 15, 15, 15), (1, 2, 3, 4), (4, 3, 2, 1),
            (0, 15, 15, 0), (15, 0, 0, 15), (7, 8, 9, 10), (1, 1, 2, 2),
            (5, 10, 15, 0), (8, 4, 2, 1), (12, 3, 9, 6), (14, 13, 12, 11),
            (0, 1, 0, 1), (3, 7, 11, 15), (2, 4, 8, 14), (9, 9, 3, 3),
            (6, 5, 4, 3), (10, 2, 13, 7),
        ]

    def sample_aux(self, typ: str, primary_val: Any, rng: random.Random, adversarial: bool = False) -> Any:
        return rng.choice([1, 2, 3, 5, 7, 11, 15] if adversarial else [1, 2, 3, 5, 7]) if typ == "MK" else None

    def perturb(self, val: tuple[int, ...], mode: int, rng: random.Random) -> tuple[int, ...]:
        if mode == 0:
            # Mutate diagonal m[0] -> catches zero_diag
            return ((val[0] ^ 1), val[1], val[2], val[3])
        if mode == 1:
            # Toggle high bit 8 on m[0] -> catches clamp7_m & mask_m_k
            return ((val[0] ^ 8), val[1], val[2], val[3])
        if mode == 2:
            # Lower smaller of row 0 -> catches max_rows!
            if val[0] <= val[1]:
                return ((val[0] - 1) if val[0] > 0 else 0, val[1], val[2], val[3]) if val[0] > 0 else (val[0], val[1], (val[2] - 1) & 15, val[3])
            return (val[0], val[1] - 1, val[2], val[3])
        if mode == 3:
            # Swap row 0 elements if unequal -> catches max_rows cleanly!
            return (val[1], val[0], val[2], val[3]) if val[0] != val[1] else ((val[0] ^ 4), val[1], val[2], val[3])
        if mode == 4:
            return tuple((v + 1) & 15 for v in val)
        return (val[0], val[1], val[2], (val[3] ^ 3))

    def valid_val(self, v: Any) -> bool:
        if v is None:
            return False
        if isinstance(v, tuple):
            return len(v) == 4
        if isinstance(v, int):
            return 0 <= v <= 15
        return True

    def handwritten_inverses(self) -> list[dict[str, Any]]:
        return [
            {"id": "hand:transpose:0", "kind": "single", "h_name": "transpose", "slot": 0, "vtype": None, "inv_ast": ("app", "transpose", ("var", 0))},
            {"id": "hand:rot90_cw:0", "kind": "single", "h_name": "rot90_cw", "slot": 0, "vtype": None, "inv_ast": ("app", "rot90_ccw", ("var", 0))},
            {"id": "hand:rot90_ccw:0", "kind": "single", "h_name": "rot90_ccw", "slot": 0, "vtype": None, "inv_ast": ("app", "rot90_cw", ("var", 0))},
            {"id": "hand:flip_h:0", "kind": "single", "h_name": "flip_h", "slot": 0, "vtype": None, "inv_ast": ("app", "flip_h", ("var", 0))},
            {"id": "hand:flip_v:0", "kind": "single", "h_name": "flip_v", "slot": 0, "vtype": None, "inv_ast": ("app", "flip_v", ("var", 0))},
            {"id": "hand:shear_r:0", "kind": "single", "h_name": "shear_r", "slot": 0, "vtype": None, "inv_ast": ("app", "unshear_r", ("var", 0))},
            {"id": "hand:unshear_r:0", "kind": "single", "h_name": "unshear_r", "slot": 0, "vtype": None, "inv_ast": ("app", "shear_r", ("var", 0))},
            {"id": "hand:shear_c:0", "kind": "single", "h_name": "shear_c", "slot": 0, "vtype": None, "inv_ast": ("app", "unshear_c", ("var", 0))},
            {"id": "hand:unshear_c:0", "kind": "single", "h_name": "unshear_c", "slot": 0, "vtype": None, "inv_ast": ("app", "shear_c", ("var", 0))},
            {"id": "hand:neg_mat:0", "kind": "single", "h_name": "neg_mat", "slot": 0, "vtype": None, "inv_ast": ("app", "neg_mat", ("var", 0))},
            {"id": "hand:add_m_k:0", "kind": "single", "h_name": "add_m_k", "slot": 0, "vtype": "MK", "inv_ast": ("app", "sub_m_k", ("var", 0), ("var", 1))},
            {"id": "hand:sub_m_k:0", "kind": "single", "h_name": "sub_m_k", "slot": 0, "vtype": "MK", "inv_ast": ("app", "add_m_k", ("var", 0), ("var", 1))},
            {"id": "hand:xor_m_k:0", "kind": "single", "h_name": "xor_m_k", "slot": 0, "vtype": "MK", "inv_ast": ("app", "xor_m_k", ("var", 0), ("var", 1))},
        ]


# ============================================================================
# DOMAIN 3 (NEW): StackVMDSL — 4-Register Reversible Bytecode Micro-VM
# ============================================================================

class StackVMDSL(DomainDSL):
    """4-register 8-bit reversible bytecode micro-VM (r0, r1, r2, r3) with Feistel CNOT."""
    name = "stack_vm_v9"
    primary_type = "VM"

    def ops(self) -> list[OpSpec]:
        return [
            OpSpec("swap_top", ("VM",), "VM", lambda r: (r[1], r[0], r[2], r[3])),
            OpSpec("rot3_up", ("VM",), "VM", lambda r: (r[1], r[2], r[0], r[3])),
            OpSpec("rot3_dn", ("VM",), "VM", lambda r: (r[2], r[0], r[1], r[3])),
            OpSpec("flip_stk", ("VM",), "VM", lambda r: (r[3], r[2], r[1], r[0])),
            OpSpec("feistel_xor", ("VM",), "VM", lambda r: (r[0], r[1] ^ r[0], r[2], r[3])),
            OpSpec("add_r23", ("VM",), "VM", lambda r: (r[0], r[1], r[2], (r[3] + r[2]) & 0xFF)),
            OpSpec("sub_r23", ("VM",), "VM", lambda r: (r[0], r[1], r[2], (r[3] - r[2]) & 0xFF)),
            OpSpec("inc_regs", ("VM",), "VM", lambda r: tuple((v + 1) & 0xFF for v in r)),
            OpSpec("dec_regs", ("VM",), "VM", lambda r: tuple((v - 1) & 0xFF for v in r)),
            OpSpec("not_regs", ("VM",), "VM", lambda r: tuple(255 - v for v in r)),
            OpSpec("add_r0_k", ("VM", "IMM"), "VM", lambda r, k: ((r[0] + k) & 0xFF, r[1], r[2], r[3])),
            OpSpec("sub_r0_k", ("VM", "IMM"), "VM", lambda r, k: ((r[0] - k) & 0xFF, r[1], r[2], r[3])),
            OpSpec("xor_all_k", ("VM", "IMM"), "VM", lambda r, k: tuple(v ^ (k & 0xFF) for v in r)),
            # Composite injective targets
            OpSpec("feistel_rot", ("VM",), "VM", lambda r: (r[1] ^ r[0], r[2], r[0], r[3])),
            OpSpec("swap_add_k", ("VM", "IMM"), "VM", lambda r, k: (((r[1] + k) & 0xFF), r[0], r[2], r[3])),
            OpSpec("flip_xor_k", ("VM", "IMM"), "VM", lambda r, k: tuple(v ^ (k & 0xFF) for v in r[::-1])),
            # Lossy distractors (MUST all be rejected!)
            OpSpec("zero_r0", ("VM",), "VM", lambda r: (0, r[1], r[2], r[3])),
            OpSpec("dup_r0_r1", ("VM",), "VM", lambda r: (r[0], r[0], r[2], r[3])),
            OpSpec("max_r0_r1", ("VM",), "VM", lambda r: (max(r[0], r[1]), max(r[0], r[1]), r[2], r[3])),
            OpSpec("mask_regs_k", ("VM", "IMM"), "VM", lambda r, k: tuple(v & (k & 0xFF) for v in r)),
        ]

    def constants(self) -> list[tuple[str, Any, str]]:
        return [("IMM", 0, "0"), ("IMM", 1, "1"), ("IMM", 3, "3"), ("IMM", 7, "7"), ("IMM", 15, "15"), ("IMM", 85, "85")]

    def sample_inputs(self, rng: random.Random, n: int) -> list[tuple[int, ...]]:
        return [tuple(rng.randrange(0, 256) for _ in range(4)) for _ in range(n)]

    def adversarial_inputs(self) -> list[tuple[int, ...]]:
        return [
            (0, 0, 0, 0), (255, 255, 255, 255), (1, 2, 3, 4), (4, 3, 2, 1),
            (0, 255, 128, 64), (17, 34, 51, 68), (85, 170, 15, 240), (127, 128, 129, 130),
            (9, 9, 9, 9), (10, 20, 30, 40), (200, 100, 50, 25), (1, 0, 0, 0),
            (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (254, 1, 253, 2),
            (33, 66, 99, 132), (192, 64, 128, 32),
        ]

    def sample_aux(self, typ: str, primary_val: Any, rng: random.Random, adversarial: bool = False) -> Any:
        return rng.choice([1, 3, 7, 15, 85, 128, 255] if adversarial else [1, 3, 7, 15, 85]) if typ == "IMM" else None

    def perturb(self, val: tuple[int, ...], mode: int, rng: random.Random) -> tuple[int, ...]:
        if mode == 0:
            # Mutate r0 -> catches zero_r0
            return ((val[0] ^ 1), val[1], val[2], val[3])
        if mode == 1:
            # Mutate r1 -> catches dup_r0_r1
            return (val[0], (val[1] ^ 1), val[2], val[3])
        if mode == 2:
            # Swap r0 and r1 -> catches max_r0_r1!
            return (val[1], val[0], val[2], val[3]) if val[0] != val[1] else (val[0], (val[1] ^ 2), val[2], val[3])
        if mode == 3:
            # Toggle high bit 128 on all regs -> catches mask_regs_k
            return tuple(v ^ 128 for v in val)
        if mode == 4:
            return tuple((v + 1) & 0xFF for v in val)
        return (val[0], val[1], (val[2] ^ 15), val[3])

    def valid_val(self, v: Any) -> bool:
        if v is None:
            return False
        if isinstance(v, tuple):
            return len(v) == 4
        if isinstance(v, int):
            return 0 <= v <= 255
        return True

    def handwritten_inverses(self) -> list[dict[str, Any]]:
        return [
            {"id": "hand:swap_top:0", "kind": "single", "h_name": "swap_top", "slot": 0, "vtype": None, "inv_ast": ("app", "swap_top", ("var", 0))},
            {"id": "hand:rot3_up:0", "kind": "single", "h_name": "rot3_up", "slot": 0, "vtype": None, "inv_ast": ("app", "rot3_dn", ("var", 0))},
            {"id": "hand:rot3_dn:0", "kind": "single", "h_name": "rot3_dn", "slot": 0, "vtype": None, "inv_ast": ("app", "rot3_up", ("var", 0))},
            {"id": "hand:flip_stk:0", "kind": "single", "h_name": "flip_stk", "slot": 0, "vtype": None, "inv_ast": ("app", "flip_stk", ("var", 0))},
            {"id": "hand:feistel_xor:0", "kind": "single", "h_name": "feistel_xor", "slot": 0, "vtype": None, "inv_ast": ("app", "feistel_xor", ("var", 0))},
            {"id": "hand:add_r23:0", "kind": "single", "h_name": "add_r23", "slot": 0, "vtype": None, "inv_ast": ("app", "sub_r23", ("var", 0))},
            {"id": "hand:sub_r23:0", "kind": "single", "h_name": "sub_r23", "slot": 0, "vtype": None, "inv_ast": ("app", "add_r23", ("var", 0))},
            {"id": "hand:inc_regs:0", "kind": "single", "h_name": "inc_regs", "slot": 0, "vtype": None, "inv_ast": ("app", "dec_regs", ("var", 0))},
            {"id": "hand:dec_regs:0", "kind": "single", "h_name": "dec_regs", "slot": 0, "vtype": None, "inv_ast": ("app", "inc_regs", ("var", 0))},
            {"id": "hand:not_regs:0", "kind": "single", "h_name": "not_regs", "slot": 0, "vtype": None, "inv_ast": ("app", "not_regs", ("var", 0))},
            {"id": "hand:add_r0_k:0", "kind": "single", "h_name": "add_r0_k", "slot": 0, "vtype": "IMM", "inv_ast": ("app", "sub_r0_k", ("var", 0), ("var", 1))},
            {"id": "hand:sub_r0_k:0", "kind": "single", "h_name": "sub_r0_k", "slot": 0, "vtype": "IMM", "inv_ast": ("app", "add_r0_k", ("var", 0), ("var", 1))},
            {"id": "hand:xor_all_k:0", "kind": "single", "h_name": "xor_all_k", "slot": 0, "vtype": "IMM", "inv_ast": ("app", "xor_all_k", ("var", 0), ("var", 1))},
        ]


# ============================================================================
# Disjoint 4-Split Generator: train(8) / stage1_dev(8) / stage2_confirm(24) / eval(24)
# ============================================================================

def generate_v9_tasks(
    domain: DomainDSL,
    seed: int,
    n_train: int = 8,
    n_stage1: int = 8,
    n_stage2: int = 24,
    n_eval: int = 24,
) -> dict[str, list[dict[str, Any]]]:
    rng = random.Random(seed * 7919 + sum(ord(c) for c in domain.name))
    op_map = {o.name: o for o in domain.ops()}
    primary_ops = [o for o in domain.ops() if o.ret_type == domain.primary_type and o.arg_types[0] == domain.primary_type]
    consts: dict[str, list[tuple[Any, str]]] = {}
    for ct, cv, cr in domain.constants():
        if cv != 0:
            consts.setdefault(ct, []).append((cv, cr))

    def random_program(depth: int) -> tuple:
        ast: tuple = ("var", 0)
        used = []
        for _ in range(depth):
            op = rng.choice(primary_ops)
            if used and op.name == used[-1]:
                op = rng.choice(primary_ops)
            used.append(op.name)
            if len(op.arg_types) == 1:
                ast = ("app", op.name, ast)
            else:
                vt = op.arg_types[1]
                cv, cr = rng.choice(consts[vt])
                ast = ("app", op.name, ast, ("const", cv, cr))
        return ast

    global_seen_sigs: set[tuple] = set()

    def make_split(count: int, prefix: str) -> list[dict[str, Any]]:
        tasks = []
        attempts = 0
        while len(tasks) < count and attempts < count * 80:
            attempts += 1
            depth = rng.choice([3, 4, 4, 5, 5])
            prog = random_program(depth)
            inps = domain.sample_inputs(rng, 10)
            pairs = []
            ok = True
            for x in inps:
                y, _ = eval_ast(prog, (x,), op_map, domain)
                if y is None:
                    ok = False
                    break
                pairs.append(((x,), y))
            if not ok or all(domain.eq(x[0], y) for x, y in pairs):
                continue
            if len({domain.val_key(y) for _, y in pairs}) < 4:
                continue
            sig = tuple(domain.val_key(y) for _, y in pairs[:4])
            if sig in global_seen_sigs:
                continue
            global_seen_sigs.add(sig)
            tasks.append({"id": f"{domain.name}_{prefix}_{seed}_{len(tasks):02d}", "depth": depth, "train": pairs[:6], "test": pairs[6:]})
        return tasks

    return {
        "train": make_split(n_train, "tr"),
        "stage1_dev": make_split(n_stage1, "s1"),
        "stage2_confirm": make_split(n_stage2, "s2"),
        "eval": make_split(n_eval, "ev"),
    }


# ============================================================================
# 32-Task Outside-Generator Classical Algorithmic Suite (8 per domain, depth 3-5)
# ============================================================================

def _compile_tb(domain: DomainDSL, tid: str, desc: str, ast: tuple, depth: int, inps: list[Any]) -> dict[str, Any]:
    op_map = {o.name: o for o in domain.ops()}
    pairs = []
    for x in inps:
        y, _ = eval_ast(ast, (x,), op_map, domain)
        assert y is not None, f"Textbook task {tid} failed on {x}"
        pairs.append(((x,), y))
    return {"id": tid, "description": desc, "depth": depth, "textbook": True, "train": pairs[:6], "test": pairs[6:]}


def build_textbook_benchmark_suite() -> dict[str, list[dict[str, Any]]]:
    sr = StringRewriteDSL()
    mt = Matrix2x2DSL()
    vm = StackVMDSL()
    ps = PolySeqDSL()

    sr_inps = ["aBcDeF", "HelloW", "xYzAbC", "mNoPqR", "qWeRtY", "AbCdEf", "zYxWvU", "jKlMnO", "pQrStU", "dEfGhI"]
    mt_inps = [(1, 2, 3, 4), (15, 0, 8, 4), (7, 1, 9, 2), (0, 3, 6, 9), (11, 5, 13, 2), (4, 8, 12, 1), (10, 3, 7, 15), (2, 14, 6, 0), (9, 4, 1, 13), (5, 11, 2, 8)]
    vm_inps = [(12, 45, 90, 201), (0, 255, 128, 64), (17, 34, 51, 68), (250, 10, 5, 199), (1, 2, 3, 4), (99, 100, 101, 102), (7, 14, 28, 56), (240, 15, 170, 85), (33, 66, 99, 132), (211, 19, 77, 144)]
    ps_inps = [(-3, 2, -1, 4, 5), (-6, 1, 3, -2, 7), (-1, -4, 2, 6), (-5, 0, 2, -3, 8, 1), (-2, 5, -7, 3, 4), (-8, 4, -1, 2, 6), (-4, 3, 1, -5, 2), (-7, 2, 0, 5, 3), (-3, -2, 4, 1, 7), (-5, 6, -2, 0, 4)]

    sr_specs = [
        ("tb_sr_01", "Atbash + Caesar(3) + Reverse", 3, ("app", "rev_str", ("app", "caesar_k", ("app", "atbash", ("var", 0)), ("const", 3, "3")))),
        ("tb_sr_02", "Rail-fence interleave + swap_case + rot1", 3, ("app", "srotl1", ("app", "swap_case", ("app", "interleave", ("var", 0))))),
        ("tb_sr_03", "Mirror halves + caesar_rev(5) + swap_case + srotr1", 4, ("app", "srotr1", ("app", "swap_case", ("app", "caesar_rev", ("app", "mirror_halves", ("var", 0)), ("const", 5, "5"))))),
        ("tb_sr_04", "Deinterleave + atbash_rot(2) + caesar(7) + rev", 4, ("app", "rev_str", ("app", "caesar_k", ("app", "atbash_rot", ("app", "deinterleave", ("var", 0)), ("const", 2, "2")), ("const", 7, "7")))),
        ("tb_sr_05", "Deep 5-step cipher: case_caesar(3)->interleave->mirror_halves->rot_k(2)->atbash", 5, ("app", "atbash", ("app", "rot_k", ("app", "mirror_halves", ("app", "interleave", ("app", "case_caesar", ("var", 0), ("const", 3, "3")))), ("const", 2, "2")))),
        ("tb_sr_06", "Deep 5-step cipher: swap_case->caesar(5)->srotl1->interleave->rev", 5, ("app", "rev_str", ("app", "interleave", ("app", "srotl1", ("app", "caesar_k", ("app", "swap_case", ("var", 0)), ("const", 5, "5")))))),
        ("tb_sr_07", "Lossy-prefix normalize+cipher: lower_only->caesar(3)->rev->interleave", 4, ("app", "interleave", ("app", "rev_str", ("app", "caesar_k", ("app", "lower_only", ("var", 0)), ("const", 3, "3"))))),
        ("tb_sr_08", "Deep 5-step lossy-prefix: drop_first->atbash->srotl1->swap_case->caesar(2)", 5, ("app", "caesar_k", ("app", "swap_case", ("app", "srotl1", ("app", "atbash", ("app", "drop_first", ("var", 0))))), ("const", 2, "2"))),
    ]

    mt_specs = [
        ("tb_mt_01", "Dihedral transpose + shear_r + neg_mat", 3, ("app", "neg_mat", ("app", "shear_r", ("app", "transpose", ("var", 0))))),
        ("tb_mt_02", "Rot90 CW + modular add(5) + flip_h", 3, ("app", "flip_h", ("app", "add_m_k", ("app", "rot90_cw", ("var", 0)), ("const", 5, "5")))),
        ("tb_mt_03", "Composite rot_add(3) + shear_c + flip_v + xor(7)", 4, ("app", "xor_m_k", ("app", "flip_v", ("app", "shear_c", ("app", "rot_add", ("var", 0), ("const", 3, "3")))), ("const", 7, "7"))),
        ("tb_mt_04", "Composite shear_flip + transpose + add(2) + rot90_ccw", 4, ("app", "rot90_ccw", ("app", "add_m_k", ("app", "transpose", ("app", "shear_flip", ("var", 0))), ("const", 2, "2")))),
        ("tb_mt_05", "Deep 5-step affine grid: trans_xor(5)->shear_r->rot90_cw->neg_mat->sub(1)", 5, ("app", "sub_m_k", ("app", "neg_mat", ("app", "rot90_cw", ("app", "shear_r", ("app", "trans_xor", ("var", 0), ("const", 5, "5"))))), ("const", 1, "1"))),
        ("tb_mt_06", "Deep 5-step Arnold-like shear: shear_r->shear_c->flip_h->add(3)->transpose", 5, ("app", "transpose", ("app", "add_m_k", ("app", "flip_h", ("app", "shear_c", ("app", "shear_r", ("var", 0)))), ("const", 3, "3")))),
        ("tb_mt_07", "Lossy-prefix grid filter: clamp7_m->shear_r->rot90_cw->xor(5)", 4, ("app", "xor_m_k", ("app", "rot90_cw", ("app", "shear_r", ("app", "clamp7_m", ("var", 0)))), ("const", 5, "5"))),
        ("tb_mt_08", "Deep 5-step lossy-prefix: zero_diag->add(3)->shear_c->flip_v->neg_mat", 5, ("app", "neg_mat", ("app", "flip_v", ("app", "shear_c", ("app", "add_m_k", ("app", "zero_diag", ("var", 0)), ("const", 3, "3")))))),
    ]

    vm_specs = [
        ("tb_vm_01", "Feistel CNOT + rot3_up + not_regs", 3, ("app", "not_regs", ("app", "rot3_up", ("app", "feistel_xor", ("var", 0))))),
        ("tb_vm_02", "Add r0(15) + swap_top + add_r23", 3, ("app", "add_r23", ("app", "swap_top", ("app", "add_r0_k", ("var", 0), ("const", 15, "15"))))),
        ("tb_vm_03", "Composite feistel_rot + xor_all(85) + add_r23 + inc_regs", 4, ("app", "inc_regs", ("app", "add_r23", ("app", "xor_all_k", ("app", "feistel_rot", ("var", 0)), ("const", 85, "85"))))),
        ("tb_vm_04", "Composite swap_add(7) + feistel_xor + flip_stk + dec_regs", 4, ("app", "dec_regs", ("app", "flip_stk", ("app", "feistel_xor", ("app", "swap_add_k", ("var", 0), ("const", 7, "7")))))),
        ("tb_vm_05", "Deep 5-step Feistel VM cipher: flip_xor(15)->feistel_xor->rot3_up->add_r23->not_regs", 5, ("app", "not_regs", ("app", "add_r23", ("app", "rot3_up", ("app", "feistel_xor", ("app", "flip_xor_k", ("var", 0), ("const", 15, "15"))))))),
        ("tb_vm_06", "Deep 5-step stack bytecode: swap_top->add_r0(3)->rot3_dn->feistel_xor->xor_all(7)", 5, ("app", "xor_all_k", ("app", "feistel_xor", ("app", "rot3_dn", ("app", "add_r0_k", ("app", "swap_top", ("var", 0)), ("const", 3, "3")))), ("const", 7, "7"))),
        ("tb_vm_07", "Lossy-prefix VM reset+encrypt: zero_r0->add_r0(15)->feistel_xor->rot3_up", 4, ("app", "rot3_up", ("app", "feistel_xor", ("app", "add_r0_k", ("app", "zero_r0", ("var", 0)), ("const", 15, "15"))))),
        ("tb_vm_08", "Deep 5-step lossy-prefix VM: dup_r0_r1->add_r23->swap_top->xor_all(85)->flip_stk", 5, ("app", "flip_stk", ("app", "xor_all_k", ("app", "swap_top", ("app", "add_r23", ("app", "dup_r0_r1", ("var", 0)))), ("const", 85, "85")))),
    ]

    ps_specs = [
        ("tb_ps_01", "Discrete integral + sign flip + shift(3)", 3, ("app", "shift_k", ("app", "neg_seq", ("app", "prefix_sum", ("var", 0))), ("const", 3, "3"))),
        ("tb_ps_02", "Discrete derivative + pair swap + rotl1", 3, ("app", "rotl1", ("app", "swap_pairs", ("app", "adj_diff", ("var", 0))))),
        ("tb_ps_03", "Composite affine_neg(2) + srot(3) + swap_pairs + inc", 4, ("app", "inc_seq", ("app", "swap_pairs", ("app", "srot_k", ("app", "affine_neg", ("var", 0), ("const", 2, "2")), ("const", 3, "3"))))),
        ("tb_ps_04", "Composite diff_rev + shift(-2) + neg + rotr1", 4, ("app", "rotr1", ("app", "neg_seq", ("app", "shift_k", ("app", "diff_rev", ("var", 0)), ("const", -2, "-2"))))),
        ("tb_ps_05", "Deep 5-step signal: prefix_sum->rev_shift(5)->swap_pairs->rotl1->neg", 5, ("app", "neg_seq", ("app", "rotl1", ("app", "swap_pairs", ("app", "rev_shift", ("app", "prefix_sum", ("var", 0)), ("const", 5, "5")))))),
        ("tb_ps_06", "Deep 5-step calculus: adj_diff->shift(2)->srot(1)->neg->dec", 5, ("app", "dec_seq", ("app", "neg_seq", ("app", "srot_k", ("app", "shift_k", ("app", "adj_diff", ("var", 0)), ("const", 2, "2")), ("const", 1, "1"))))),
        ("tb_ps_07", "Lossy-prefix rectifier: abs_seq->shift(3)->rev->neg", 4, ("app", "neg_seq", ("app", "rev_seq", ("app", "shift_k", ("app", "abs_seq", ("var", 0)), ("const", 3, "3"))))),
        ("tb_ps_08", "Deep 5-step lossy-prefix: clip_pos->prefix_sum->swap_pairs->shift(2)->rev", 5, ("app", "rev_seq", ("app", "shift_k", ("app", "swap_pairs", ("app", "prefix_sum", ("app", "clip_pos", ("var", 0)))), ("const", 2, "2")))),
    ]

    return {
        sr.name: [_compile_tb(sr, tid, desc, ast, d, sr_inps) for tid, desc, d, ast in sr_specs],
        mt.name: [_compile_tb(mt, tid, desc, ast, d, mt_inps) for tid, desc, d, ast in mt_specs],
        vm.name: [_compile_tb(vm, tid, desc, ast, d, vm_inps) for tid, desc, d, ast in vm_specs],
        ps.name: [_compile_tb(ps, tid, desc, ast, d, ps_inps) for tid, desc, d, ast in ps_specs],
    }


def all_v9_domains() -> list[DomainDSL]:
    return [StringRewriteDSL(), Matrix2x2DSL(), StackVMDSL(), PolySeqDSL()]


if __name__ == "__main__":
    tb = build_textbook_benchmark_suite()
    for d in all_v9_domains():
        tks = generate_v9_tasks(d, 9001, n_train=4, n_stage1=4, n_stage2=8, n_eval=8)
        print(f"{d.name}: ops={len(d.ops())}, hand={len(d.handwritten_inverses())}, textbook={len(tb[d.name])}, splits={[len(v) for v in tks.values()]}")
