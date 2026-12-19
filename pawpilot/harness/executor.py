"""Executor: lookup -> validate -> policy -> execute -> log."""
from __future__ import annotations
from ..models import ToolCall, ToolResult, Context
from .tools import validate_args
from .policy import CLOSE_TOOLS


class Executor:
    def __init__(self, registry, policy, state, audit):
        self.registry, self.policy, self.state, self.audit = registry, policy, state, audit

    def run(self, call: ToolCall, ctx: Context) -> ToolResult:
        spec = self.registry.get(call.tool)
        if spec is None:
            return self._done(call, ToolResult(False, call.tool, "UNKNOWN_TOOL", "tool not registered"))
        ok, args, err = validate_args(spec, call.args)
        if not ok:
            return self._done(call, ToolResult(False, call.tool, "INVALID_ARGS", err))
        verdict = self.policy.evaluate(spec, args, ctx, self.state)
        if not verdict.allowed:
            return self._done(call, ToolResult(False, call.tool, verdict.code, verdict.reason))
        try:
            success, msg = spec.handler(**args)
        except Exception as exc:                      # tool failures must not crash the agent
            return self._done(call, ToolResult(False, call.tool, "ERROR", f"{type(exc).__name__}: {exc}"))
        if success and call.tool in CLOSE_TOOLS and ctx.obs is not None:
            self.state.set_cooldown(f"{ctx.obs.pid}:{ctx.obs.hwnd}", self.policy.cfg["action_cooldown_seconds"])
        return self._done(call, ToolResult(bool(success), call.tool, "OK" if success else "FAILED", msg))

    def _done(self, call: ToolCall, res: ToolResult) -> ToolResult:
        self.audit.log("tool", tool=call.tool, args=call.args, ok=res.ok, code=res.code,
                       msg=res.message, why=call.reason)
        return res
