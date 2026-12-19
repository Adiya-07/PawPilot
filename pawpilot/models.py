"""Plain data types shared across the agent and harness."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Observation:
    hwnd: int
    pid: int
    process: str
    title: str
    cls: str = ""
    exe: str = ""
    ts: float = 0.0


@dataclass(frozen=True)
class Verdict:
    label: str            # focus | neutral | distraction | ignored
    reason: str = ""
    matched: str = ""


@dataclass
class ToolCall:
    tool: str
    args: dict[str, Any] = field(default_factory=dict)
    reason: str = ""


@dataclass(frozen=True)
class PolicyResult:
    allowed: bool
    code: str = "OK"
    reason: str = ""


@dataclass
class ToolResult:
    ok: bool
    tool: str
    code: str
    message: str = ""


@dataclass
class Context:
    obs: Observation | None
    now: float
