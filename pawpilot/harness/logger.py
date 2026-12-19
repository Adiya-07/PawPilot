"""Append-only JSONL audit log (observation, decision, policy verdict, tool result)."""
from __future__ import annotations
import json, threading, time
from pathlib import Path


class AuditLog:
    def __init__(self, path, max_bytes: int = 1_000_000):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes
        self._lock = threading.Lock()

    def log(self, event: str, **fields):
        rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event, **fields}
        line = json.dumps(rec, ensure_ascii=False, default=str)
        with self._lock:
            try:
                if self.path.exists() and self.path.stat().st_size > self.max_bytes:
                    self.path.replace(self.path.with_suffix(".1.jsonl"))
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except OSError:
                pass  # logging must never crash the agent

    def tail(self, n: int = 200) -> list[str]:
        try:
            lines = self.path.read_text("utf-8").splitlines()[-n:]
        except OSError:
            return []
        out = []
        for ln in lines:
            try:
                r = json.loads(ln)
                ts, ev = r.pop("ts", ""), r.pop("event", "")
                out.append(f"{ts}  {ev:<12} " + " ".join(f"{k}={v}" for k, v in r.items()))
            except ValueError:
                out.append(ln)
        return out
