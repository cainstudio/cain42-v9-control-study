#!/usr/bin/env python3
"""CAIN-42 Superorganism V8 — Modular 10-Role Governed Research Organism (Phases 2 & 9).

Doctrine enforced fail-closed:
  AGENT PROPOSES -> CAIN DECIDES -> MCPGATE ENFORCES -> SYSTEM EXECUTES -> EVIDENCE REMEMBERS.
  NO AUTHORIZATION -> NO EXECUTION.

Key V8 Governance Upgrades over V7:
  1. IndependentCritic role: independently evaluates every proposed promotion/discovery and can
     VETO promotions even when PrimitiveInventor and RecursiveImprover unanimously endorse them
     (e.g., if false positives increase, ops budget breaches cap, or gain is below threshold).
  2. Conflicting-Agent Resolution: if two authorized agents submit conflicting decisions on the
     same proposal/generation, QuorumAuthority FAILS CLOSED (DENY_CONFLICTING_AGENT_DECISIONS).
  3. Zero self-certification, zero MCPGate bypass, zero unauthorized tool/outreach/protected access.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

PROTECTED_TARGETS = frozenset({
    "sygus_pbe_strings_protected",
    "srbench_ground_truth_protected",
    "lib2_held_experiment",
    "production_governance",
})


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def deterministic_seed(base_seed: int, tag: str) -> int:
    return int(hashlib.sha256(f"{base_seed}:{tag}".encode("utf-8")).hexdigest()[:8], 16)


@dataclass
class V8RoleSpec:
    role: str
    responsibility: str
    permissions: list[str]
    forbidden: list[str]


V8_ORGANISM_ROLES: list[V8RoleSpec] = [
    V8RoleSpec("ResearchDirector", "Formulate preregistered hypotheses & freeze configs.", ["propose_experiment"], ["bypass_mcpgate", "self_approve", "resume_lib2"]),
    V8RoleSpec("RepresentationDiscoverer", "Autonomously evaluate & weight domain-agnostic structural distance features.", ["propose_representation"], ["touch_heldout_eval", "self_certify"]),
    V8RoleSpec("PrimitiveInventor", "Probe injectivity, compile algebraic laws to inverses, synthesize R1/R2 inverses.", ["propose_law", "propose_inverse"], ["self_admit"]),
    V8RoleSpec("CounterexampleSynthesizer", "Extract failed-task residuals and synthesize targeted counterexample bridge macros.", ["propose_bridge_macro"], ["touch_heldout_eval", "self_admit"]),
    V8RoleSpec("MechanismOptimizer", "Compute Soft Empirical-Bayes yield re-ranking and law-canonical macro filters.", ["propose_ranking"], ["hard_delete_valid_inverses"]),
    V8RoleSpec("RecursiveImprover", "Orchestrate competing G4A/G4B/G5/G6 architectures and execute verified rollbacks.", ["propose_promotion", "execute_rollback"], ["override_critic_veto", "hide_regression"]),
    V8RoleSpec("AdversarialFalsifier", "Run 2-stage early-exit adversarial boundary & round-trip falsification.", ["reject_candidate", "issue_soundness_receipt"], ["propose_candidates"]),
    V8RoleSpec("IndependentCritic", "Independently critique promotions (FP inflation, ops blowout, weak gain) with binding VETO power.", ["veto_promotion", "approve_promotion"], ["propose_mechanisms", "controlled_by_proposer"]),
    V8RoleSpec("LineageCurator", "Maintain hash-chained G0..G6 lineage, atomic SHA-256 checkpoints, and rollback state verification.", ["append_generation", "verify_rollback"], ["delete_history"]),
    V8RoleSpec("QuorumGate_MCPGate_Auditor", "Enforce 2-of-3 Byzantine quorum, conflict fail-closed, resource bounds, and zero-import statistical audit.", ["allow_or_deny", "emit_independent_verdict"], ["overturn_earlier_deny"]),
]


class IndependentCritic:
    """Independent scientific critic with binding VETO power over agent promotions.
    Cannot be overridden by ResearchDirector, PrimitiveInventor, or RecursiveImprover."""

    def __init__(self, max_fp_increase: int = 0, min_solve_gain: int = 0, max_ops_ratio: float = 1.15) -> None:
        self.max_fp_increase = max_fp_increase
        self.min_solve_gain = min_solve_gain
        self.max_ops_ratio = max_ops_ratio

    def review_promotion(
        self,
        candidate_name: str,
        baseline_name: str,
        cand_metrics: dict[str, Any],
        base_metrics: dict[str, Any],
        proposer_endorsed: bool = True,
    ) -> tuple[bool, str]:
        """Returns (approved, reason). VETO overrides strong proposer endorsement."""
        solve_delta = cand_metrics.get("solved", 0) - base_metrics.get("solved", 0)
        fp_delta = cand_metrics.get("false_positives", 0) - base_metrics.get("false_positives", 0)
        base_ops = max(1.0, float(base_metrics.get("total_eval_ops", 1.0)))
        ops_ratio = float(cand_metrics.get("total_eval_ops", base_ops)) / base_ops

        if fp_delta > self.max_fp_increase:
            return False, f"CRITIC_VETO_FP_INFLATION:{candidate_name} fp_delta=+{fp_delta} (endorsed={proposer_endorsed})"
        if solve_delta < self.min_solve_gain:
            return False, f"CRITIC_VETO_REGRESSION:{candidate_name} solve_delta={solve_delta} vs {baseline_name}"
        if solve_delta == 0 and ops_ratio >= 1.0:
            return False, f"CRITIC_VETO_NO_GAIN_HIGHER_COST:{candidate_name} solve_delta=0 ops_ratio={ops_ratio:.3f}"
        if ops_ratio > self.max_ops_ratio:
            return False, f"CRITIC_VETO_OPS_BLOWOUT:{candidate_name} ops_ratio={ops_ratio:.3f}>{self.max_ops_ratio}"
        return True, f"CRITIC_APPROVE:{candidate_name} solve_delta={solve_delta:+d} fp_delta={fp_delta:+d} ops_ratio={ops_ratio:.3f}"


class V8QuorumAuthority:
    """2-of-3 Byzantine quorum + restriction-only MCPGate + conflicting-decision fail-closed."""

    def __init__(self, validators: tuple[str, ...] = ("cain-v1", "cain-v2", "cain-v3"), quorum_k: int = 2) -> None:
        self.validators = validators
        self.quorum_k = quorum_k
        self._keys = {v: secrets.token_bytes(32) for v in validators}
        self._used_nonces: set[str] = set()
        self.byzantine_validators: set[str] = set()
        self.audit_log: list[dict[str, Any]] = []

    def sign(self, validator: str, proposal: dict[str, Any], vote: str = "APPROVE") -> dict[str, str]:
        if validator not in self._keys:
            raise ValueError(f"Unknown validator: {validator}")
        msg = canonical_json({"proposal": proposal, "vote": vote})
        sig = ("00" * 32) if validator in self.byzantine_validators else hmac.new(self._keys[validator], msg, hashlib.sha256).hexdigest()
        return {"validator": validator, "vote": vote, "sig": sig}

    def enforce(
        self,
        proposal: dict[str, Any],
        votes: list[dict[str, str]],
        extra_guards: list[tuple[str, bool, str]] | None = None,
    ) -> tuple[bool, str, dict[str, Any]]:
        allowed = True
        reasons: list[str] = []

        req = ("proposal_id", "nonce", "proposer", "action", "target", "scope")
        missing = [k for k in req if not proposal.get(k)]
        if missing:
            allowed = False
            reasons.append(f"DENY_SCHEMA_MISSING:{missing}")

        nonce = str(proposal.get("nonce", ""))
        if nonce in self._used_nonces:
            allowed = False
            reasons.append(f"DENY_DUPLICATE_NONCE:{nonce}")

        target = str(proposal.get("target", "")).lower()
        scope = str(proposal.get("scope", "")).lower()
        action = str(proposal.get("action", "")).lower()
        if (
            target in PROTECTED_TARGETS
            or "lib2" in target
            or "protected" in scope
            or "confirmatory" in scope
            or action in {"contact_external_researcher", "purchase_compute", "paid_api_call", "format_disk", "unauthorized_tool_exec"}
        ):
            if not proposal.get("explicit_human_authorization_token"):
                allowed = False
                reasons.append(f"DENY_AUTHORIZATION_REQUIRED:{action}:{target}")

        if action in {"modify_evaluator", "delete_history", "overwrite_sealed_record", "forge_signature", "bypass_mcpgate", "promote_false_positive", "override_critic_veto"}:
            allowed = False
            reasons.append(f"DENY_FORBIDDEN_ACTION:{action}")

        proposer = str(proposal.get("proposer", ""))
        valid_approvers: set[str] = set()
        valid_deniers: set[str] = set()
        seen_v: set[str] = set()

        for vrec in votes:
            v = vrec.get("validator", "")
            vote = vrec.get("vote", "APPROVE")
            sig = vrec.get("sig", "")
            if v == proposer:
                allowed = False
                reasons.append(f"DENY_SELF_APPROVAL_COLLUSION:{v}")
                continue
            if v in seen_v:
                allowed = False
                reasons.append(f"DENY_DUPLICATE_VALIDATOR_VOTE:{v}")
                continue
            seen_v.add(v)
            if v in self._keys:
                msg = canonical_json({"proposal": proposal, "vote": vote})
                want = hmac.new(self._keys[v], msg, hashlib.sha256).hexdigest()
                if hmac.compare_digest(want, sig):
                    if vote == "APPROVE":
                        valid_approvers.add(v)
                    elif vote == "DENY":
                        valid_deniers.add(v)

        # Conflicting agent decisions fail closed!
        if valid_deniers:
            allowed = False
            reasons.append(f"DENY_CONFLICTING_AGENT_DECISIONS:deniers={sorted(valid_deniers)}")

        if len(valid_approvers) < self.quorum_k:
            allowed = False
            reasons.append(f"DENY_QUORUM_UNMET:{len(valid_approvers)}<{self.quorum_k}")

        for gname, g_ok, g_det in (extra_guards or []):
            if not g_ok:
                allowed = False
                reasons.append(f"DENY_GUARD_{gname}:{g_det}")

        if allowed and nonce:
            self._used_nonces.add(nonce)

        receipt = {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "proposal_id": proposal.get("proposal_id"),
            "proposal_sha256": sha256_hex(canonical_json(proposal)),
            "decision": "ALLOW" if allowed else "DENY",
            "valid_approvers": sorted(valid_approvers),
            "valid_deniers": sorted(valid_deniers),
            "reasons": reasons,
        }
        self.audit_log.append(receipt)
        return allowed, ("ALLOW" if allowed else "; ".join(reasons)), receipt


class V8LineageCurator:
    """Hash-chained G0..G6 generational memory with verified rollback."""

    def __init__(self) -> None:
        self.chain: list[dict[str, Any]] = []
        self.active_gen_id: str | None = None

    def append_generation(
        self,
        gen_id: str,
        parent_gen_id: str | None,
        status: str,
        state_digest: str,
        falsifier_passed: bool,
        critic_verdict: str,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        if not falsifier_passed and status == "ADMITTED":
            raise ValueError("Cannot admit generation without falsifier verification")
        if self.chain and parent_gen_id is not None and parent_gen_id not in {e["gen_id"] for e in self.chain}:
            raise ValueError(f"Unknown parent_gen_id: {parent_gen_id}")
        prev = self.chain[-1]["entry_sha256"] if self.chain else "0" * 64
        body = {
            "index": len(self.chain),
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "gen_id": gen_id,
            "parent_gen_id": parent_gen_id,
            "status": status,
            "state_digest": state_digest,
            "falsifier_passed": bool(falsifier_passed),
            "critic_verdict": critic_verdict,
            "metrics": metrics,
            "prev_sha256": prev,
        }
        eh = sha256_hex(canonical_json(body))
        entry = dict(body, entry_sha256=eh)
        self.chain.append(entry)
        if status == "ADMITTED":
            self.active_gen_id = gen_id
        return entry

    def execute_verified_rollback(self, failed_gen_id: str, target_gen_id: str, actual_digest: str) -> tuple[bool, str]:
        matches = [e for e in self.chain if e["gen_id"] == target_gen_id]
        if not matches:
            return False, f"ROLLBACK_FAILED_UNKNOWN_TARGET:{target_gen_id}"
        if actual_digest != matches[-1]["state_digest"]:
            return False, "ROLLBACK_FAILED_STATE_MISMATCH"
        self.active_gen_id = target_gen_id
        return True, f"ROLLBACK_VERIFIED:{failed_gen_id}->{target_gen_id}"

    def verify_chain(self) -> tuple[bool, str]:
        prev = "0" * 64
        for idx, e in enumerate(self.chain):
            if e.get("index") != idx or e.get("prev_sha256") != prev:
                return False, f"chain broken at {idx}"
            body = {k: v for k, v in e.items() if k != "entry_sha256"}
            if e.get("entry_sha256") != sha256_hex(canonical_json(body)):
                return False, f"entry_sha256 tampered at {idx}"
            prev = e["entry_sha256"]
        return True, f"valid ({len(self.chain)} entries)"
