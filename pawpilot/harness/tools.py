"""Tool registration and argument validation."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable

_TYPES = {"str": str, "int": int, "float": (int, float), "bool": bool}


@dataclass
class ToolSpec:
    name: str
    description: str
    params: dict[str, dict]            # name -> {type, required, enum, max_len, min}
    handler: Callable[..., tuple[bool, str]]
    risk: str = "safe"                 # "safe" | "window_action"


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec):
        if spec.name in self._tools:
            raise ValueError(f"tool '{spec.name}' already registered")
        if spec.risk not in ("safe", "window_action"):
            raise ValueError("invalid risk level")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def describe(self) -> list[dict]:
        return [{"name": s.name, "description": s.description, "risk": s.risk,
                 "parameters": s.params} for s in self._tools.values()]


def validate_args(spec: ToolSpec, args: Any) -> tuple[bool, dict, str]:
    if not isinstance(args, dict):
        return False, {}, "arguments must be an object"
    for k in args:
        if k not in spec.params:
            return False, {}, f"unknown argument '{k}'"
    clean: dict = {}
    for name, rule in spec.params.items():
        if name not in args:
            if rule.get("required"):
                return False, {}, f"missing argument '{name}'"
            continue
        v, t = args[name], rule["type"]
        if not isinstance(v, _TYPES[t]) or (t != "bool" and isinstance(v, bool)):
            return False, {}, f"argument '{name}' must be {t}"
        if "enum" in rule and v not in rule["enum"]:
            return False, {}, f"argument '{name}' must be one of {rule['enum']}"
        if t == "str" and len(v) > rule.get("max_len", 500):
            return False, {}, f"argument '{name}' too long"
        if t in ("int", "float") and "min" in rule and v < rule["min"]:
            return False, {}, f"argument '{name}' below minimum"
        clean[name] = v
    return True, clean, ""
