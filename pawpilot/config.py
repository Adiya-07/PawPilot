"""JSON-backed configuration and storage locations."""
from __future__ import annotations
import copy, json, os
from pathlib import Path

ESCALATION_STEPS = ("warn", "minimize", "close")
BROWSERS = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe",
            "vivaldi.exe", "applicationframehost.exe"]

DEFAULT_CONFIG = {
    "mode": "blocklist",            # "blocklist" (block listed only) | "strict" (allowlist only)
    "allow_apps": ["code.exe", "pycharm64.exe", "idea64.exe", "winword.exe", "excel.exe",
                   "powerpnt.exe", "onenote.exe", "notepad.exe", "windowsterminal.exe",
                   "cmd.exe", "powershell.exe", "acrord32.exe", "obsidian.exe"],
    "block_apps": ["discord.exe", "steam.exe", "epicgameslauncher.exe", "whatsapp.exe",
                   "telegram.exe", "netflix.exe", "spotify.exe"],
    "allow_keywords": ["lecture", "tutorial", "nptel", "stack overflow", "github", "documentation",
                       "docs", "arxiv", "ieee", "scholar", "coursera"],
    "block_keywords": ["instagram", "facebook", "reddit", "youtube", "netflix", "twitter",
                       "tiktok", "twitch", "9gag", "snapchat", "prime video", "hotstar"],
    "browser_apps": BROWSERS,       # keyword rules apply only to these apps
    "never_touch_apps": [],         # extra user-protected apps (system list is hard-coded)
    "escalation": ["warn", "minimize", "close"],
    "repeat_seconds": 20,
    "action_cooldown_seconds": 20,
    "default_minutes": 25,
    "pet_scale": 1.0,
    "bubble_seconds": 5,
    "chatter_enabled": True,
    "chat_interval_seconds": 120,
    "ignored_after_seconds": 180,
    "llm": {"enabled": False, "base_url": "http://localhost:11434/v1",
            "model": "llama3.2", "api_key": "", "timeout": 5},
}
LIST_KEYS = ("allow_apps", "block_apps", "allow_keywords", "block_keywords",
             "browser_apps", "never_touch_apps")


def data_dir() -> Path:
    base = os.environ.get("PAWPILOT_HOME")
    if base:
        p = Path(base)
    else:
        appdata = os.environ.get("APPDATA")
        p = Path(appdata) / "PawPilot" if appdata else Path.home() / ".pawpilot"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Config:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "config.json"
        self.data = copy.deepcopy(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if self.path.exists():
            try:
                self.data = _merge(DEFAULT_CONFIG, json.loads(self.path.read_text("utf-8")))
            except (OSError, ValueError):
                try:
                    self.path.replace(self.path.with_suffix(".bak"))
                except OSError:
                    pass
                self.data = copy.deepcopy(DEFAULT_CONFIG)
        self._normalize()

    def _normalize(self):
        for k in LIST_KEYS:
            seen, out = set(), []
            for item in self.data.get(k, []):
                s = str(item).strip().lower()
                if s and s not in seen:
                    seen.add(s)
                    out.append(s)
            self.data[k] = out
        esc = [s for s in self.data.get("escalation", []) if s in ESCALATION_STEPS]
        self.data["escalation"] = esc or list(DEFAULT_CONFIG["escalation"])
        if self.data.get("mode") not in ("blocklist", "strict"):
            self.data["mode"] = "blocklist"
        for key, default, low, high in (
            ("chat_interval_seconds", 120, 30, 900),
            ("ignored_after_seconds", 180, 60, 1800),
        ):
            try:
                self.data[key] = max(low, min(high, int(self.data.get(key, default))))
            except (TypeError, ValueError):
                self.data[key] = default
        self.data["chatter_enabled"] = bool(self.data.get("chatter_enabled", True))

    def save(self):
        self._normalize()
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), "utf-8")
        tmp.replace(self.path)

    def __getitem__(self, k):
        return self.data[k]

    def __setitem__(self, k, v):
        self.data[k] = v

    def get(self, k, default=None):
        return self.data.get(k, default)
