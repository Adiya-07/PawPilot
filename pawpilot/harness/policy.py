"""Policy enforcement: every window-affecting tool call must pass ALL rules."""
from __future__ import annotations
import os
from ..models import Context, PolicyResult
from .tools import ToolSpec

# Hard-coded; the user can only ADD to this via config["never_touch_apps"].
PROTECTED_PROCESSES = frozenset({
    "system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "svchost.exe", "dwm.exe", "explorer.exe", "taskmgr.exe", "fontdrvhost.exe",
    "sihost.exe", "ctfmon.exe", "searchhost.exe", "searchapp.exe", "startmenuexperiencehost.exe",
    "shellexperiencehost.exe", "runtimebroker.exe", "lockapp.exe", "systemsettings.exe",
    "securityhealthsystray.exe", "msmpeng.exe", "mmc.exe", "regedit.exe", "control.exe",
    "logonui.exe", "consent.exe", "werfault.exe",
})
# User-facing programs that happen to live under C:\Windows\System32.
SYSTEM_PATH_EXEMPT = frozenset({"notepad.exe", "mspaint.exe", "calc.exe", "cmd.exe", "wordpad.exe",
                                "powershell.exe", "snippingtool.exe", "mstsc.exe", "charmap.exe"})
DIALOG_CLASSES = frozenset({"#32770"})     # standard dialogs, incl. "Save changes?" prompts
CLOSE_TOOLS = frozenset({"close_window_gracefully", "close_browser_tab"})


def looks_unsaved(title: str) -> bool:
    t = (title or "").strip().lower()
    return (t.endswith("*") or t.startswith("*") or t.startswith("●") or t.startswith("• ")
            or " ● " in t or "unsaved" in t or "[modified]" in t or "(modified)" in t)


class Policy:
    def __init__(self, config, self_pid: int | None = None, system_root: str | None = None):
        self.cfg = config
        self.self_pid = self_pid if self_pid is not None else os.getpid()
        self.system_root = system_root

    def is_protected(self, process: str, exe: str = "") -> bool:
        p = (process or "").lower()
        if not p or p in PROTECTED_PROCESSES or p in self.cfg["never_touch_apps"]:
            return True
        root = (self.system_root or os.environ.get("SystemRoot", r"C:\Windows")).lower().rstrip("\\/")
        e = (exe or "").lower().replace("/", "\\")
        return e.startswith(root + "\\") and p not in SYSTEM_PATH_EXEMPT

    def evaluate(self, spec: ToolSpec, args: dict, ctx: Context, state) -> PolicyResult:
        if spec.risk == "safe":
            return PolicyResult(True, "OK", "safe tool")
        obs = ctx.obs
        if state.emergency:
            return PolicyResult(False, "EMERGENCY", "emergency stop is engaged")
        if not state.active:
            return PolicyResult(False, "NO_SESSION", "no active focus session")
        if obs is None or args.get("hwnd") != obs.hwnd:
            return PolicyResult(False, "TARGET_MISMATCH", "target is not the observed foreground window")
        if obs.pid == self.self_pid:
            return PolicyResult(False, "SELF", "refusing to act on PawPilot itself")
        if self.is_protected(obs.process, obs.exe):
            return PolicyResult(False, "PROTECTED", f"{obs.process or 'unknown'} is a protected process")
        if obs.cls in DIALOG_CLASSES or not obs.title.strip():
            return PolicyResult(False, "DIALOG", "dialogs/untitled windows are never touched")
        is_browser = obs.process.lower() in self.cfg["browser_apps"]
        if obs.process.lower() in self.cfg["allow_apps"] and not is_browser:
            return PolicyResult(False, "ALLOWLISTED", "app is on the allowlist")
        if spec.name in CLOSE_TOOLS:
            if looks_unsaved(obs.title):
                return PolicyResult(False, "UNSAVED", "window title suggests unsaved work")
            if state.in_cooldown(f"{obs.pid}:{obs.hwnd}"):
                return PolicyResult(False, "COOLDOWN", "recently asked this window to close")
        return PolicyResult(True, "OK", "all rules passed")
