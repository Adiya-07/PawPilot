import os, tempfile
from pathlib import Path
from pawpilot.config import Config
from pawpilot.models import Observation
from pawpilot.harness import AgentState, AuditLog, Executor, Policy
from pawpilot.harness.builtin_tools import build_registry
from pawpilot.personality import Personality
from pawpilot.agent import PawAgent


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t
    def advance(self, s): self.t += s


class FakeBackend:
    def __init__(self):
        self.obs, self.calls = None, []
    def observe(self): return self.obs
    def minimize(self, hwnd): self.calls.append(("minimize", hwnd)); return True, "ok"
    def close(self, hwnd): self.calls.append(("close", hwnd)); return True, "ok"
    def close_tab(self, hwnd): self.calls.append(("close_tab", hwnd)); return True, "ok"


class Hooks:
    def __init__(self): self.said, self.states = [], []
    def speak(self, t): self.said.append(t)
    def set_state(self, s): self.states.append(s)


def make_world(**cfg_over):
    tmp = Path(tempfile.mkdtemp())
    cfg = Config(tmp / "config.json")
    for k, v in cfg_over.items():
        cfg[k] = v
    clock, backend, hooks = Clock(), FakeBackend(), Hooks()
    state = AgentState(tmp / "state.json", clock=clock)
    audit = AuditLog(tmp / "audit.jsonl")
    policy = Policy(cfg, self_pid=4242, system_root=r"C:\Windows")
    ex = Executor(build_registry(backend, hooks), policy, state, audit)
    agent = PawAgent(cfg, state, ex, backend, Personality(cfg), audit, clock=clock)
    return type("W", (), dict(cfg=cfg, clock=clock, backend=backend, hooks=hooks, state=state,
                              audit=audit, policy=policy, ex=ex, agent=agent, tmp=tmp))


def win(process, title="Window", pid=100, hwnd=1, cls="Chrome_WidgetWin_1", exe=""):
    return Observation(hwnd, pid, process, title, cls, exe, 0.0)
