"""PawAgent: observe -> decide -> act. All actions go through the harness Executor."""
from __future__ import annotations
import threading, time
from dataclasses import dataclass, field
from .models import Context, Observation, ToolCall, ToolResult, Verdict
from .personality import mood_for_event


def classify(obs: Observation, cfg) -> Verdict:
    p, t = obs.process.lower(), obs.title.lower()
    if not p:
        return Verdict("ignored", "unknown process")
    browsers = cfg["browser_apps"]
    if p in browsers:
        for k in cfg["allow_keywords"]:
            if k in t:
                return Verdict("focus", f"allowed keyword '{k}'", k)
        for k in cfg["block_keywords"]:
            if k in t:
                return Verdict("distraction", f"blocked keyword '{k}'", k)
        if p in cfg["allow_apps"]:
            return Verdict("focus", "allowlisted browser")
    elif p in cfg["allow_apps"]:
        return Verdict("focus", "allowlisted app")
    if p in cfg["block_apps"]:
        return Verdict("distraction", "blocklisted app", p)
    if cfg["mode"] == "strict":
        return Verdict("distraction", "not on allowlist (strict mode)", p)
    return Verdict("neutral", "unlisted")


@dataclass
class TickResult:
    remaining: float = 0.0
    obs: Observation | None = None
    verdict: Verdict | None = None
    results: list[ToolResult] = field(default_factory=list)
    new_distraction: bool = False
    completed: bool = False


class PawAgent:
    def __init__(self, config, state, executor, backend, personality, audit, clock=time.time):
        self.cfg, self.state, self.executor = config, state, executor
        self.backend, self.personality, self.audit, self.clock = backend, personality, audit, clock

    # ---- session control ------------------------------------------------
    def start_session(self, task: str, minutes: int):
        self.state.start(task, minutes)
        self.audit.log("session", action="start", task=self.state.task, minutes=minutes)
        self._say("session_start", {"task": self.state.task}, "happy")

    def stop_session(self, reason: str = "stopped"):
        if not self.state.active:
            return None
        ctx = {"task": self.state.task, "count": self.state.distractions}
        summary = self.state.end(reason)
        self.audit.log("session", action="end", **summary)
        self._say("stopped" if reason == "stopped" else "session_complete", ctx, "sit")
        return summary

    def emergency_stop(self):
        summary = self.state.emergency_stop()
        self.audit.log("session", action="EMERGENCY_STOP", **summary)
        self._say("emergency", {}, "sit")
        return summary

    # ---- the loop -------------------------------------------------------
    def tick(self) -> TickResult:
        st, now = self.state, self.clock()
        if not st.active:
            return TickResult()
        if st.remaining() <= 0:
            ctx = {"task": st.task, "count": st.distractions}
            summary = st.end("completed")
            self.audit.log("session", action="end", **summary)
            self._say("session_complete", ctx, "happy")
            return TickResult(completed=True)
        obs = self.backend.observe()                                   # 1. OBSERVE
        res = TickResult(remaining=st.remaining(), obs=obs)
        if obs is None or obs.pid == getattr(self.executor.policy, "self_pid", -1):
            return res
        verdict = classify(obs, self.cfg)                              # 2. DECIDE
        res.verdict = verdict
        ctx = {"task": st.task, "app": obs.process, "title": obs.title,
               "site": verdict.matched, "count": st.distractions}
        if verdict.label != "distraction":
            if verdict.label == "focus" and st.last_key is not None:
                st.last_key = None
                self._say("back_on_task", ctx, "happy")
            return res
        key = f"{obs.process.lower()}:{verdict.matched}"
        if key == st.last_key and now - st.last_event_ts < self.cfg["repeat_seconds"]:
            return res                                                  # debounce
        st.last_key, st.last_event_ts = key, now
        st.distractions += 1
        n = st.offences[key] = st.offences.get(key, 0) + 1
        ladder = self.cfg["escalation"]
        step = ladder[min(n, len(ladder)) - 1]
        ctx["count"] = st.distractions
        ctx["offence"] = n
        res.new_distraction = True
        self.audit.log("decision", app=obs.process, title=obs.title[:80], verdict=verdict.reason,
                       offence=n, step=step, count=st.distractions)
        self._act(step, obs, verdict, ctx, res)                         # 3. ACT
        return res

    def _act(self, step, obs, verdict, ctx, res):
        if step == "warn":
            self._say("warn", ctx, "bark")
        elif step == "minimize":
            self._say("minimize", ctx, "bark")
            res.results.append(self._call("minimize_window", obs))
        else:
            is_browser = obs.process.lower() in self.cfg["browser_apps"] and bool(verdict.matched)
            r = self._call("close_browser_tab" if is_browser else "close_window_gracefully", obs)
            res.results.append(r)
            if r.ok:
                self._say("close", ctx, "bark")
            elif r.code == "UNSAVED":
                self._say("unsaved", ctx, "sit")
                res.results.append(self._call("minimize_window", obs))
            elif r.code in ("PROTECTED", "DIALOG", "SELF", "ALLOWLISTED"):
                self._say("protected", ctx, "bark")

    def _call(self, tool: str, obs: Observation) -> ToolResult:
        return self.executor.run(ToolCall(tool, {"hwnd": obs.hwnd}, "distraction escalation"),
                                 Context(obs, self.clock()))

    def _say(self, event: str, ctx: dict, pet_state: str | None = None):
        emotion = mood_for_event(event, ctx) or pet_state
        dialogue_event = ("repeat_distraction"
                          if event in ("warn", "minimize", "close") and ctx.get("offence", 1) > 1
                          else event)
        c = Context(None, self.clock())
        if emotion:
            self.executor.run(ToolCall("set_pet_state", {"state": emotion}), c)
        if self.cfg["llm"].get("enabled"):
            def work():
                self.executor.run(ToolCall("speak", {"text": self.personality.generate(dialogue_event, ctx)}), c)
            threading.Thread(target=work, daemon=True).start()
        else:
            self.executor.run(ToolCall("speak", {"text": self.personality.offline(dialogue_event, ctx)}), c)
