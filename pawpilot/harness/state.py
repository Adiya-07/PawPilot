"""Session/agent state with JSON persistence of history."""
from __future__ import annotations
import json, time
from pathlib import Path
from ..config import data_dir


class AgentState:
    def __init__(self, path=None, clock=time.time):
        self.path = Path(path) if path else data_dir() / "state.json"
        self.clock = clock
        self.history: list[dict] = []
        self.lifetime_distractions = 0
        self._load()
        self.reset_runtime()

    def reset_runtime(self):
        self.active = False
        self.task = ""
        self.started = 0.0
        self.ends = 0.0
        self.planned_s = 0
        self.distractions = 0
        self.offences: dict[str, int] = {}
        self.cooldowns: dict[str, float] = {}
        self.last_key: str | None = None
        self.last_event_ts = 0.0
        self.emergency = False

    def start(self, task: str, minutes: int):
        self.reset_runtime()
        now = self.clock()
        self.active, self.task = True, (task.strip() or "something important")
        self.started, self.planned_s = now, int(minutes * 60)
        self.ends = now + self.planned_s

    def remaining(self) -> float:
        return max(0.0, self.ends - self.clock()) if self.active else 0.0

    def end(self, reason: str) -> dict:
        now = self.clock()
        summary = {"task": self.task, "started": self.started, "planned_s": self.planned_s,
                   "actual_s": int(now - self.started), "distractions": self.distractions,
                   "reason": reason, "completed": reason == "completed"}
        if self.active:
            self.history.append(summary)
            self.history = self.history[-200:]
            self.lifetime_distractions += self.distractions
            self._save()
        self.active = False
        return summary

    def emergency_stop(self) -> dict:
        summary = self.end("emergency_stop")
        self.emergency = True
        return summary

    def set_cooldown(self, key: str, seconds: float):
        self.cooldowns[key] = self.clock() + seconds

    def in_cooldown(self, key: str) -> bool:
        return self.clock() < self.cooldowns.get(key, 0)

    def completed_sessions(self) -> int:
        return sum(1 for h in self.history if h.get("completed"))

    def _load(self):
        try:
            d = json.loads(self.path.read_text("utf-8"))
            self.history = list(d.get("history", []))
            self.lifetime_distractions = int(d.get("lifetime_distractions", 0))
        except (OSError, ValueError, TypeError):
            pass

    def _save(self):
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"history": self.history,
                                       "lifetime_distractions": self.lifetime_distractions}, indent=1), "utf-8")
            tmp.replace(self.path)
        except OSError:
            pass
