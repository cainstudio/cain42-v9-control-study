#!/usr/bin/env python3
"""CAIN-42 Superorganism V8 — Swap-Aware Checkpointing Resource Governor & Feasibility Estimator."""
from __future__ import annotations

import gc
import hashlib
import json
import os
import resource
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


class ResourceViolation(RuntimeError):
    """Fail-closed exception raised when any hardware/storage/memory guardrail is breached."""


class V8ResourceGovernor:
    def __init__(
        self,
        workspace_root: Path,
        min_free_disk_gb: float = 12.0,
        max_workspace_gb: float = 10.0,
        max_workers: int = 1,
        min_avail_ram_mb: float = 250.0,
        max_rss_mb: float = 512.0,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.min_free_disk_gb = float(min_free_disk_gb)
        self.max_workspace_gb = float(max_workspace_gb)
        self.max_workers = min(int(max_workers), 2)
        self.min_avail_ram_mb = float(min_avail_ram_mb)
        self.max_rss_mb = float(max_rss_mb)
        self.tmp_disk = self.workspace_root / "tmp_disk"
        self.tmp_disk.mkdir(parents=True, exist_ok=True)
        self.ckpt_dir = self.workspace_root / "governor" / "checkpoints"
        self.ckpt_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.workspace_root / "governor" / "v8_resource_telemetry.jsonl"
        os.environ["TMPDIR"] = str(self.tmp_disk)

    @staticmethod
    def _meminfo_mb() -> dict[str, float]:
        out: dict[str, float] = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                p = line.split()
                if len(p) >= 2:
                    out[p[0].rstrip(":")] = int(p[1]) / 1024.0
        except OSError:
            pass
        return out

    def dir_size_bytes(self, path: Path) -> int:
        tot = 0
        if not path.exists():
            return 0
        for p in path.rglob("*"):
            if p.is_file() and not p.is_symlink():
                try:
                    tot += p.stat().st_size
                except OSError:
                    pass
        return tot

    def current_rss_mb(self) -> float:
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)

    def snapshot(self) -> dict[str, Any]:
        du = shutil.disk_usage("/")
        tmp_du = shutil.disk_usage("/tmp") if Path("/tmp").exists() else None
        mem = self._meminfo_mb()
        ws_b = self.dir_size_bytes(self.workspace_root)
        return {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "root_disk_total_gb": round(du.total / (1024 ** 3), 3),
            "root_disk_free_gb": round(du.free / (1024 ** 3), 3),
            "tmpfs_free_mb": round(tmp_du.free / (1024 ** 2), 1) if tmp_du else None,
            "ram_total_mb": round(mem.get("MemTotal", 0.0), 1),
            "ram_available_mb": round(mem.get("MemAvailable", 0.0), 1),
            "swap_total_mb": round(mem.get("SwapTotal", 0.0), 1),
            "swap_free_mb": round(mem.get("SwapFree", 0.0), 1),
            "cpu_count": os.cpu_count() or 1,
            "peak_rss_mb": self.current_rss_mb(),
            "workspace_bytes": ws_b,
            "workspace_mb": round(ws_b / (1024 ** 2), 3),
            "tmpdir_env": os.environ.get("TMPDIR", ""),
        }

    def check_preflight(self, requested_workers: int = 1) -> dict[str, Any]:
        gc.collect()
        snap = self.snapshot()
        if requested_workers > self.max_workers:
            raise ResourceViolation(f"requested_workers={requested_workers} > max_workers={self.max_workers}")
        if snap["root_disk_free_gb"] < self.min_free_disk_gb:
            raise ResourceViolation(f"free_disk={snap['root_disk_free_gb']}GB < floor={self.min_free_disk_gb}GB")
        if snap["workspace_bytes"] / (1024 ** 3) > self.max_workspace_gb:
            raise ResourceViolation(f"workspace exceeds {self.max_workspace_gb}GB cap")
        if snap["ram_available_mb"] < self.min_avail_ram_mb:
            raise ResourceViolation(f"avail_ram={snap['ram_available_mb']}MB < floor={self.min_avail_ram_mb}MB")
        if snap["peak_rss_mb"] > self.max_rss_mb:
            raise ResourceViolation(f"peak_rss={snap['peak_rss_mb']}MB > cap={self.max_rss_mb}MB")
        if os.environ.get("TMPDIR", "").startswith("/tmp"):
            raise ResourceViolation("TMPDIR must not point inside RAM-backed /tmp")
        return snap

    def write_checkpoint(self, name: str, payload: dict[str, Any]) -> Path:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        wrapped = {"checkpoint_name": name, "payload_sha256": digest, "payload": payload}
        tmp_p = self.ckpt_dir / f".{name}.tmp"
        dst_p = self.ckpt_dir / f"{name}.ckpt.json"
        tmp_p.write_text(json.dumps(wrapped, indent=2) + "\n")
        tmp_p.replace(dst_p)
        return dst_p

    def load_checkpoint(self, name: str) -> dict[str, Any]:
        dst_p = self.ckpt_dir / f"{name}.ckpt.json"
        if not dst_p.is_file():
            raise FileNotFoundError(f"Checkpoint not found: {dst_p}")
        wrapped = json.loads(dst_p.read_text())
        raw = json.dumps(wrapped.get("payload"), sort_keys=True, separators=(",", ":")).encode("utf-8")
        got = hashlib.sha256(raw).hexdigest()
        if got != wrapped.get("payload_sha256"):
            raise ResourceViolation(f"CORRUPTED_CHECKPOINT:{name}")
        return wrapped["payload"]

    def run_monitored(self, label: str, fn: Callable[[], Any], requested_workers: int = 1) -> tuple[Any, dict[str, Any]]:
        pre = self.check_preflight(requested_workers=requested_workers)
        t0 = time.monotonic()
        c0 = time.process_time()
        res = fn()
        wall_s = time.monotonic() - t0
        cpu_s = time.process_time() - c0
        post = self.snapshot()
        rec = {
            "label": label,
            "workers": requested_workers,
            "wall_s": round(wall_s, 4),
            "cpu_s": round(cpu_s, 4),
            "peak_rss_mb": post["peak_rss_mb"],
            "disk_delta_bytes": post["workspace_bytes"] - pre["workspace_bytes"],
            "pre_free_disk_gb": pre["root_disk_free_gb"],
            "post_free_disk_gb": post["root_disk_free_gb"],
            "post_ram_avail_mb": post["ram_available_mb"],
            "post_swap_free_mb": post["swap_free_mb"],
            "status": "OK",
        }
        with self.ledger_path.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
        return res, rec


if __name__ == "__main__":
    gov = V8ResourceGovernor(Path("/root/cain-work/superorganism-v8-20261215"))
    print(json.dumps(gov.check_preflight(requested_workers=1), indent=2))
