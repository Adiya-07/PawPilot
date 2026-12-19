"""Compact control panel: Focus | Lists | Settings | Log."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QTabWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QSpinBox,
                               QPushButton, QProgressBar, QListWidget, QComboBox, QCheckBox, QFormLayout,
                               QPlainTextEdit, QGroupBox)

QSS = """
QWidget{background:#fff8e8;color:#3a2a0a;font:10pt 'Segoe UI';}
QTabWidget::pane{border:1px solid #e3c98a;border-radius:8px;background:#fffdf5;}
QTabBar::tab{padding:6px 14px;background:#f6e3b4;border-top-left-radius:8px;border-top-right-radius:8px;margin-right:2px;}
QTabBar::tab:selected{background:#e2a83e;color:white;font-weight:600;}
QLineEdit,QSpinBox,QComboBox,QListWidget,QPlainTextEdit{background:white;border:1px solid #e3c98a;border-radius:6px;padding:4px;}
QPushButton{background:#e2a83e;color:white;border:none;border-radius:8px;padding:7px 14px;font-weight:600;}
QPushButton:hover{background:#cf9528;} QPushButton:disabled{background:#d8c9a6;}
QPushButton#danger{background:#d64545;} QPushButton#danger:hover{background:#b83232;}
QPushButton#ghost{background:#f6e3b4;color:#3a2a0a;}
QProgressBar{border:1px solid #e3c98a;border-radius:6px;text-align:center;background:white;height:14px;}
QProgressBar::chunk{background:#e2a83e;border-radius:5px;}
QGroupBox{border:1px solid #e3c98a;border-radius:8px;margin-top:10px;padding-top:8px;font-weight:600;}
QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 4px;}
"""
LIST_CHOICES = [("Allowed apps (.exe)", "allow_apps"), ("Blocked apps (.exe)", "block_apps"),
                ("Allowed site keywords", "allow_keywords"), ("Blocked site keywords", "block_keywords"),
                ("Never touch (extra protection)", "never_touch_apps")]
ESCALATIONS = {"Gentle: warn, warn, minimize, close": ["warn", "warn", "minimize", "close"],
               "Normal: warn, minimize, close": ["warn", "minimize", "close"],
               "Strict: minimize, close": ["minimize", "close"]}


def fmt(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"


class Panel(QWidget):
    start_requested = Signal(str, int)
    stop_requested = Signal()
    emergency_requested = Signal()
    settings_saved = Signal()
    llm_test_requested = Signal()

    def __init__(self, cfg, state, audit):
        super().__init__()
        self.cfg, self.state, self.audit = cfg, state, audit
        self.setWindowTitle("PawPilot")
        self.resize(430, 500)
        self.setStyleSheet(QSS)
        root = QVBoxLayout(self)
        head = QLabel("PawPilot  -  your focus dog")
        head.setStyleSheet("font:700 14pt 'Segoe UI';color:#9a6a10;")
        root.addWidget(head)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self.tabs.addTab(self._focus_tab(), "Focus")
        self.tabs.addTab(self._lists_tab(), "Lists")
        self.tabs.addTab(self._settings_tab(), "Settings")
        self.tabs.addTab(self._log_tab(), "Log")
        self.tabs.currentChanged.connect(lambda i: self._load_log() if i == 3 else None)

    # ---- tabs --------------------------------------------------------------
    def _focus_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.task = QLineEdit(); self.task.setPlaceholderText("What are you focusing on?")
        self.minutes = QSpinBox(); self.minutes.setRange(1, 240); self.minutes.setSuffix(" min")
        self.minutes.setValue(int(self.cfg["default_minutes"]))
        row = QHBoxLayout(); row.addWidget(self.task, 1); row.addWidget(self.minutes)
        v.addLayout(row)
        self.clock = QLabel("--:--"); self.clock.setAlignment(Qt.AlignCenter)
        self.clock.setStyleSheet("font:700 40pt 'Segoe UI';color:#9a6a10;")
        self.bar = QProgressBar(); self.bar.setRange(0, 1000); self.bar.setTextVisible(False)
        self.count = QLabel("Distractions: 0"); self.count.setAlignment(Qt.AlignCenter)
        self.count.setStyleSheet("font:600 12pt 'Segoe UI';")
        self.now = QLabel("Idle. Pick a task and press Start."); self.now.setWordWrap(True)
        self.now.setAlignment(Qt.AlignCenter)
        self.stats = QLabel(); self.stats.setAlignment(Qt.AlignCenter); self.stats.setStyleSheet("color:#8a7a50;")
        for x in (self.clock, self.bar, self.count, self.now): v.addWidget(x)
        v.addStretch(1)
        v.addWidget(self.stats)
        btns = QHBoxLayout()
        self.start_btn = QPushButton("Start focus"); self.stop_btn = QPushButton("End session")
        self.stop_btn.setObjectName("ghost")
        btns.addWidget(self.start_btn); btns.addWidget(self.stop_btn)
        v.addLayout(btns)
        self.panic = QPushButton("EMERGENCY STOP  (Ctrl+Alt+Shift+P)"); self.panic.setObjectName("danger")
        v.addWidget(self.panic)
        self.start_btn.clicked.connect(lambda: self.start_requested.emit(self.task.text(), self.minutes.value()))
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        self.panic.clicked.connect(self.emergency_requested.emit)
        self.task.returnPressed.connect(self.start_btn.click)
        return w

    def _lists_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem("Mode: block listed distractions only", "blocklist")
        self.mode.addItem("Mode: strict (only allowlist is OK)", "strict")
        self.mode.setCurrentIndex(0 if self.cfg["mode"] == "blocklist" else 1)
        self.mode.currentIndexChanged.connect(lambda: self._set("mode", self.mode.currentData()))
        v.addWidget(self.mode)
        self.which = QComboBox()
        for label, key in LIST_CHOICES: self.which.addItem(label, key)
        v.addWidget(self.which)
        self.listw = QListWidget(); v.addWidget(self.listw, 1)
        self.entry = QLineEdit(); self.entry.setPlaceholderText("e.g. discord.exe  or  instagram")
        add = QPushButton("Add"); rem = QPushButton("Remove"); rem.setObjectName("ghost")
        row.addWidget(self.entry, 1); row.addWidget(add); row.addWidget(rem)
        v.addLayout(row)
        hint = QLabel("Apps use the process name. Site keywords match browser window titles only. "
                      "System processes are always protected.")
        hint.setWordWrap(True); hint.setStyleSheet("color:#8a7a50;font-size:9pt;")
        v.addWidget(hint)
        self.which.currentIndexChanged.connect(self._reload_list)
        add.clicked.connect(self._add_item); self.entry.returnPressed.connect(self._add_item)
        rem.clicked.connect(self._remove_item)
        self._reload_list()
        return w

    def _settings_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        f = QFormLayout()
        self.esc = QComboBox()
        for k in ESCALATIONS: self.esc.addItem(k)
        cur = next((k for k, val in ESCALATIONS.items() if val == self.cfg["escalation"]), None)
        if cur: self.esc.setCurrentText(cur)
        self.scale = QComboBox()
        for s in ("0.75", "1.0", "1.25"): self.scale.addItem(s)
        self.scale.setCurrentText(str(float(self.cfg["pet_scale"])))
        self.chatter_on = QCheckBox("Allow occasional autonomous dialogue")
        self.chatter_on.setChecked(bool(self.cfg["chatter_enabled"]))
        self.chat_interval = QSpinBox()
        self.chat_interval.setRange(1, 15)
        self.chat_interval.setSuffix(" min")
        self.chat_interval.setValue(max(1, round(int(self.cfg["chat_interval_seconds"]) / 60)))
        f.addRow("Escalation", self.esc); f.addRow("Dog size", self.scale)
        f.addRow("Autonomous chatter", self.chatter_on); f.addRow("Idle interval", self.chat_interval)
        v.addLayout(f)
        g = QGroupBox("Optional LLM personality (offline lines used if unreachable)")
        gl = QFormLayout(g)
        llm = self.cfg["llm"]
        self.llm_on = QCheckBox("Enable"); self.llm_on.setChecked(bool(llm["enabled"]))
        self.llm_url = QLineEdit(llm["base_url"]); self.llm_model = QLineEdit(llm["model"])
        self.llm_key = QLineEdit(llm["api_key"]); self.llm_key.setEchoMode(QLineEdit.Password)
        self.llm_key.setPlaceholderText("optional")
        test = QPushButton("Test"); test.setObjectName("ghost")
        for lbl, wd in (("", self.llm_on), ("Base URL", self.llm_url), ("Model", self.llm_model), ("API key", self.llm_key)):
            gl.addRow(lbl, wd)
        gl.addRow("", test)
        v.addWidget(g)
        note = QLabel("LLM mode sends the app name and your task text to the URL above. "
                      "Use a local server (e.g. Ollama) to keep it on your PC.")
        note.setWordWrap(True); note.setStyleSheet("color:#8a7a50;font-size:9pt;")
        v.addWidget(note); v.addStretch(1)
        save = QPushButton("Save settings"); v.addWidget(save)
        save.clicked.connect(self._save_settings)
        test.clicked.connect(lambda: (self._apply_llm(), self.llm_test_requested.emit()))
        return w

    def _log_tab(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log.setStyleSheet("font:9pt Consolas;")
        r = QPushButton("Refresh"); r.setObjectName("ghost"); r.clicked.connect(self._load_log)
        v.addWidget(self.log, 1); v.addWidget(r)
        return w

    # ---- helpers -----------------------------------------------------------
    def _set(self, k, val):
        self.cfg[k] = val; self.cfg.save()

    def _reload_list(self):
        self.listw.clear(); self.listw.addItems(self.cfg[self.which.currentData()])

    def _add_item(self):
        t = self.entry.text().strip().lower()
        key = self.which.currentData()
        if t and t not in self.cfg[key]:
            if key.endswith("_apps") and "." not in t: t += ".exe"
            self.cfg[key] = self.cfg[key] + [t]; self.cfg.save()
        self.entry.clear(); self._reload_list()

    def _remove_item(self):
        it = self.listw.currentItem()
        if it:
            key = self.which.currentData()
            self.cfg[key] = [x for x in self.cfg[key] if x != it.text()]; self.cfg.save(); self._reload_list()

    def _apply_llm(self):
        self.cfg["llm"].update(enabled=self.llm_on.isChecked(), base_url=self.llm_url.text().strip(),
                               model=self.llm_model.text().strip(), api_key=self.llm_key.text().strip())

    def _save_settings(self):
        self.cfg["escalation"] = ESCALATIONS[self.esc.currentText()]
        self.cfg["pet_scale"] = float(self.scale.currentText())
        self.cfg["chatter_enabled"] = self.chatter_on.isChecked()
        self.cfg["chat_interval_seconds"] = self.chat_interval.value() * 60
        self._apply_llm(); self.cfg.save(); self.settings_saved.emit()

    def _load_log(self):
        self.log.setPlainText("\n".join(self.audit.tail(300)))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def show_message(self, text):
        self.now.setText(text)

    def refresh(self, res=None):
        st = self.state
        self.start_btn.setEnabled(not st.active); self.stop_btn.setEnabled(st.active)
        self.task.setEnabled(not st.active); self.minutes.setEnabled(not st.active)
        self.clock.setText(fmt(st.remaining()) if st.active else "--:--")
        self.bar.setValue(int(1000 * (1 - st.remaining() / st.planned_s)) if st.active and st.planned_s else 0)
        self.count.setText(f"Distractions: {st.distractions}" if st.active else
                           f"Lifetime distractions: {st.lifetime_distractions}")
        self.stats.setText(f"Completed sessions: {st.completed_sessions()}")
        if st.active and res is not None and res.obs is not None and res.verdict is not None:
            self.now.setText(f"Watching: {res.obs.process or '?'} - {res.verdict.label}")
        elif not st.active:
            self.now.setText("Emergency stop engaged. Start a new session to re-arm." if st.emergency
                             else "Idle. Pick a task and press Start.")
