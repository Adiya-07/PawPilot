"""Controller: wires agent harness, UI, tray, global emergency hotkey."""
import ctypes, os, sys, threading, time
from pathlib import Path
from PySide6.QtCore import QObject, QTimer, Signal, QAbstractNativeEventFilter, QLockFile
from PySide6.QtGui import QAction, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from .agent import PawAgent
from .behavior import BehaviorDirector, MOOD_DURATION
from .config import Config, data_dir
from .harness import AgentState, AuditLog, Executor, Policy
from .harness.builtin_tools import build_registry
from .monitor import Win32Backend
from .models import Context, ToolCall
from .personality import Personality, mood_for_event
from .ui.panel import Panel
from .ui.pet import PetWindow, Bubble
from .ui.sprites import SpriteBank

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "dog"
HOTKEY_ID = 0x5041  # Ctrl+Alt+Shift+P


class UiBridge(QObject):
    """Thread-safe hooks used by harness tools (LLM replies arrive from a worker thread)."""
    say = Signal(str)
    pet = Signal(str)

    def speak(self, text): self.say.emit(text)
    def set_state(self, state): self.pet.emit(state)


class HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, cb):
        super().__init__(); self.cb = cb

    def nativeEventFilter(self, event_type, message):
        try:
            if str(event_type).endswith("windows_generic_MSG"):
                import ctypes.wintypes as wt
                msg = wt.MSG.from_address(int(message))
                if msg.message == 0x0312 and msg.wParam == HOTKEY_ID:
                    self.cb()
        except Exception:
            pass
        return False, 0


class Controller(QObject):
    def __init__(self, backend=None):
        super().__init__()
        self.cfg, self.state = Config(), AgentState()
        self.audit = AuditLog(data_dir() / "logs" / "audit.jsonl")
        self.backend = backend or Win32Backend()
        self.bridge = UiBridge()
        self.policy = Policy(self.cfg, self_pid=os.getpid())
        self.executor = Executor(build_registry(self.backend, self.bridge), self.policy, self.state, self.audit)
        self.personality = Personality(self.cfg)
        self.behavior = BehaviorDirector(self.cfg)
        self.agent = PawAgent(self.cfg, self.state, self.executor, self.backend, self.personality, self.audit)
        self.bank = SpriteBank(ASSETS, float(self.cfg["pet_scale"]))
        self.pet, self.bubble = PetWindow(self.bank), Bubble()
        self.panel = Panel(self.cfg, self.state, self.audit)
        self._wire()
        self._build_menu()

    def _wire(self):
        b, p, pn = self.bridge, self.pet, self.panel
        b.say.connect(self.show_line)
        b.pet.connect(self.set_pet_state)
        p.moved.connect(self.bubble.reposition)
        p.clicked.connect(lambda: self._on_pet_interaction("pet"))
        p.dropped.connect(lambda: self._on_pet_interaction("drag"))
        p.open_panel.connect(self.show_panel)
        p.context_menu.connect(lambda pos: self.menu.exec(pos))
        pn.start_requested.connect(self.start_session)
        pn.stop_requested.connect(lambda: self.agent.stop_session("stopped"))
        pn.emergency_requested.connect(self.emergency)
        pn.settings_saved.connect(self.apply_settings)
        pn.llm_test_requested.connect(self.test_llm)
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1000)

    def _build_menu(self):
        self.menu = QMenu()
        for text, fn in (("Open PawPilot", self.show_panel),
                         ("Start focus session", lambda: self.start_session("", int(self.cfg["default_minutes"]))),
                         ("End session", lambda: self.agent.stop_session("stopped")),
                         ("EMERGENCY STOP", self.emergency), ("Quit PawPilot", QApplication.quit)):
            act = QAction(text, self.menu); act.triggered.connect(fn); self.menu.addAction(act)
        self.tray = QSystemTrayIcon(QIcon(self.bank.get("sit", 1, 0)), self)
        self.tray.setToolTip("PawPilot"); self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda r: self.show_panel() if r == QSystemTrayIcon.Trigger else None)
        self.tray.show()

    # ---- actions -----------------------------------------------------------
    def _ctx(self):
        return {"task": self.state.task or "your task", "count": self.state.distractions}

    def show_line(self, text):
        self.bubble.say(text, self.pet, float(self.cfg["bubble_seconds"]))

    def set_pet_state(self, state):
        state = self.bank.normalize_state(state)
        if state in ("sad", "angry", "playful", "sassy", "happy"):
            self.pet.set_mood(state, MOOD_DURATION[state])
        elif state in ("bark",):
            self.pet.play(state, 1.8)
        else:
            self.pet.set_base(state)

    def _show_event(self, event, ctx=None, mood=None):
        ctx = dict(ctx or self._ctx())
        mood = mood or mood_for_event(event, ctx)
        if mood:
            self.executor.run(ToolCall("set_pet_state", {"state": mood}),
                              Context(None, time.time()))

        def speak():
            text = self.personality.generate(event, ctx)
            self.executor.run(ToolCall("speak", {"text": text}), Context(None, time.time()))

        if self.cfg["llm"].get("enabled"):
            threading.Thread(target=speak, daemon=True).start()
        else:
            speak()

    def _on_pet_interaction(self, event):
        count = self.behavior.note_interaction()
        if event == "pet" and count >= 4:
            self._show_event("annoyed", {"task": self.state.task or "your task"})
        else:
            self._show_event(event, {"task": self.state.task or "your task"})

    def show_panel(self):
        self.panel.refresh(); self.panel.show(); self.panel.raise_(); self.panel.activateWindow()

    def start_session(self, task, minutes):
        self.behavior.note_interaction()
        self.agent.start_session(task, minutes)
        self.panel.refresh()

    def emergency(self):
        self.agent.emergency_stop(); self.panel.refresh()

    def apply_settings(self):
        self.bank = SpriteBank(ASSETS, float(self.cfg["pet_scale"]))
        self.pet.set_bank(self.bank)
        self.behavior.reschedule_chatter()
        self.show_line("Settings saved. I look fabulous.")

    def test_llm(self):
        def work():
            self.bridge.say.emit(self.personality.generate("warn", {"app": "instagram.exe", "site": "instagram",
                                                                    "task": "homework", "count": 1}))
        threading.Thread(target=work, daemon=True).start()

    def tick(self):
        try:
            res = self.agent.tick()
            self.pet.set_focus_mode(self.state.active)
            self.behavior.set_focus_active(self.state.active)
            if res.completed:
                self.pet.set_mood("happy", MOOD_DURATION["happy"])
            self.panel.refresh(res)
            for cue in self.behavior.tick(self.state.active, self.bubble.isVisible()):
                if cue.mood:
                    if cue.event:
                        self._show_event(cue.event, self._ctx(), cue.mood)
                    else:
                        self.executor.run(ToolCall("set_pet_state", {"state": cue.mood}),
                                          Context(None, time.time()))
                if cue.play:
                    self.pet.chase_cursor()
                if cue.event and not cue.mood:
                    self._show_event(cue.event, self._ctx(), cue.mood)
        except Exception as exc:   # the guard loop must never die
            self.audit.log("error", where="tick", error=repr(exc))

    def start(self):
        g = QGuiApplication.primaryScreen().availableGeometry()
        self.pet.move(g.right() - self.pet.width() - 60, g.bottom() - self.pet.height() + 4)
        self.pet.show()
        self.show_line("Woof. PawPilot online. Double-click me to start focusing.")


def run() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("PawPilot")
    lock = QLockFile(str(data_dir() / "pawpilot.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, "PawPilot", "PawPilot is already running (check the tray / bottom of the screen).")
        return 1
    ctl = Controller()
    ctl.start()
    if sys.platform == "win32":      # global emergency hotkey: Ctrl+Alt+Shift+P
        try:
            ok = ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, 0x0001 | 0x0002 | 0x0004, ord("P"))
            if ok:
                ctl._hk = HotkeyFilter(ctl.emergency)
                app.installNativeEventFilter(ctl._hk)
            else:
                ctl.audit.log("warn", msg="hotkey registration failed")
        except Exception as exc:
            ctl.audit.log("warn", msg=f"hotkey unavailable: {exc!r}")
    return app.exec()
