"""Transparent, always-on-top, draggable animated dog + speech bubble."""
import random
import math
from time import monotonic
from PySide6.QtCore import Qt, QTimer, Signal, QPoint, QRect
from PySide6.QtGui import QPainter, QGuiApplication, QPainterPath, QColor, QPen, QCursor
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout

_NOFOCUS = Qt.WindowDoesNotAcceptFocus   # never steal the foreground from the user's app


class PetWindow(QWidget):
    moved = Signal()
    clicked = Signal()
    dropped = Signal()
    open_panel = Signal()
    context_menu = Signal(QPoint)

    def __init__(self, bank):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | _NOFOCUS)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.NoFocus)
        self.setWindowTitle("PawPilot")
        self.set_bank(bank)
        self.state = self.base = "sit"
        self.facing, self.frame = 1, 0
        self._last_frame_at = monotonic()
        self.override_until, self.focus_mode = 0.0, False
        self.mood, self._mood_from = None, None
        self.mood_started, self.mood_until = 0.0, 0.0
        self._mood_transition = 1.2
        self._chase_until = 0.0
        self.dragging, self._press, self._origin = False, None, QPoint()
        self._route_geo, self._route_index = None, 3
        self.next_think = monotonic() + 2
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(130)

    def set_bank(self, bank):
        self.bank = bank
        self.setFixedSize(bank.size)

    # ---- animation ---------------------------------------------------------
    def play(self, state, seconds=1.8):
        """Temporary animation (bark/happy) then return to the base behaviour."""
        state = self.bank.normalize_state(state)
        if state not in ("walk", "sit", "sleep", "bark", "happy"):
            raise ValueError(f"unknown pet animation state: {state}")
        self.state, self.frame, self.override_until = state, 0, monotonic() + seconds
        self._last_frame_at = monotonic()
        self.update()

    def set_base(self, state):
        state = self.bank.normalize_state(state)
        if state not in ("walk", "sit", "sleep", "bark", "happy"):
            raise ValueError(f"unknown pet animation state: {state}")
        self.base = state
        if monotonic() >= self.override_until:
            self.state, self.frame = state, 0
            self._last_frame_at = monotonic()
        self.update()

    def set_mood(self, mood, seconds=12.0):
        mood = self.bank.normalize_state(mood)
        allowed = {"sad", "angry", "playful", "sassy", "happy"}
        if mood not in allowed:
            raise ValueError(f"unknown pet mood: {mood}")
        if (mood, 1) not in self.bank.frames:
            raise ValueError(f"mood sprite sheet does not contain '{mood}' frames")
        now = monotonic()
        self._mood_from = self.mood if self.mood_until > now else None
        self.mood, self.mood_started = mood, now
        self.mood_until = now + max(self._mood_transition * 2, seconds)
        self.update()

    def playfully_chase_cursor(self, seconds=7.0):
        if not self.focus_mode:
            self.set_mood("playful", seconds)
            self.chase_cursor(seconds)

    def chase_cursor(self, seconds=7.0):
        if not self.focus_mode:
            self._chase_until = monotonic() + min(seconds, 7.0)

    def set_focus_mode(self, on: bool):
        self.focus_mode = on

    def _screen_geo(self):
        s = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        return s.availableGeometry()

    def _think(self):
        if self.focus_mode:
            choice = random.choices(["sit", "walk"], [6, 4])[0]
        else:
            choice = random.choices(["walk", "sit", "sleep"], [4, 3, 3])[0]
        self.set_base(choice)
        self.next_think = monotonic() + random.uniform(4, 9)

    def _walk_step(self, bounds: QRect, distance: int = 3):
        """Walk the available screen perimeter, which ends at the taskbar edge."""
        if self._route_geo != bounds:
            corners = self._route_points(bounds)
            self._route_index = min(
                range(len(corners)),
                key=lambda i: (corners[i] - self.pos()).manhattanLength(),
            )
            self._route_geo = QRect(bounds)

        corners = self._route_points(bounds)
        target = corners[(self._route_index + 1) % len(corners)]
        dx, dy = target.x() - self.x(), target.y() - self.y()
        if dx:
            self.facing = 1 if dx > 0 else -1
            step = min(abs(dx), distance) * self.facing
            self.move(self.x() + step, target.y())
        elif dy:
            self.facing = 2 if dy > 0 else -2
            step = min(abs(dy), distance) * (1 if dy > 0 else -1)
            self.move(target.x(), self.y() + step)
        if self.pos() == target:
            self._route_index = (self._route_index + 1) % len(corners)

    def _route_points(self, bounds):
        left, top = bounds.left(), bounds.top()
        right = max(left, bounds.right() - self.width() + 1)
        bottom = max(top, bounds.bottom() - self.height() + 1)
        return [QPoint(left, bottom), QPoint(left, top), QPoint(right, top), QPoint(right, bottom)]

    def _chase_step(self, bounds: QRect, cursor: QPoint):
        center = self.geometry().center()
        dx, dy = cursor.x() - center.x(), cursor.y() - center.y()
        distance = math.hypot(dx, dy)
        if distance <= 100:
            return
        step = min(2.0, distance - 100)
        x = round(self.x() + dx / distance * step)
        y = round(self.y() + dy / distance * step)
        x = max(bounds.left(), min(x, bounds.right() - self.width() + 1))
        y = max(bounds.top(), min(y, bounds.bottom() - self.height() + 1))
        self.move(x, y)
        self.moved.emit()

    def _tick(self):
        now = monotonic()
        if self.state in ("bark", "happy") and now >= self.override_until:
            self.state, self.frame = self.base, 0
            self._last_frame_at = now
        if self.mood and now >= self.mood_until:
            self.mood, self._mood_from = None, None
        if not self.dragging and self.state not in ("bark", "happy") and now >= self.next_think:
            self._think()
        frame_delay = {"walk": 0.16, "sit": 0.55, "sleep": 0.9, "bark": 0.17, "happy": 0.19}
        frame_delay.update({"sad": 0.42, "angry": 0.2, "playful": 0.16, "sassy": 0.32})
        if now - self._last_frame_at >= frame_delay[self.mood or self.state]:
            self.frame += 1
            self._last_frame_at = now
        if self.state == "walk" and not self.dragging:
            bounds = self._screen_geo()
            if now < self._chase_until and not self.focus_mode:
                self._chase_step(bounds, QCursor.pos())
            else:
                self._walk_step(bounds)
            self.moved.emit()
        elif now < self._chase_until and not self.focus_mode and not self.dragging:
            self._chase_step(self._screen_geo(), QCursor.pos())
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        base_frame = self.bank.get(self.state, self.facing, self.frame)
        hop = round(3 + 3 * math.sin(monotonic() * 12)) if self.mood == "playful" else 0
        if not self.mood:
            self._draw_frame(p, base_frame, 1.0, hop)
            return

        mood_frame = self.bank.get(self.mood, self.facing, self.frame)
        now = monotonic()
        transition_in = min(1.0, max(0.0, (now - self.mood_started) / self._mood_transition))
        transition_out = min(1.0, max(0.0, (self.mood_until - now) / self._mood_transition))
        if transition_in < 1.0:
            source = self.bank.get(self._mood_from, self.facing, self.frame) if self._mood_from else base_frame
            self._draw_frame(p, source, 1.0 - transition_in, hop)
        elif transition_out < 1.0:
            self._draw_frame(p, base_frame, 1.0 - transition_out, hop)
        self._draw_frame(p, mood_frame, min(transition_in, transition_out), hop)

    def _draw_frame(self, painter, frame, opacity, y_offset=0):
        painter.save()
        painter.setOpacity(max(0.0, min(1.0, opacity)))
        x = (self.width() - frame.width()) // 2
        y = (self.height() - frame.height()) // 2 - y_offset
        painter.drawPixmap(x, y, frame)
        painter.restore()

    # ---- interaction -------------------------------------------------------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._press, self._origin, self.dragging = e.globalPosition().toPoint(), self.pos(), False
        elif e.button() == Qt.RightButton:
            self.context_menu.emit(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self._press is not None and e.buttons() & Qt.LeftButton:
            d = e.globalPosition().toPoint() - self._press
            if not self.dragging and d.manhattanLength() > 5:
                self.dragging, self.state = True, "sit"
            if self.dragging:
                pos = self._origin + d
                bounds = self._screen_geo()
                x = max(bounds.left(), min(pos.x(), bounds.right() - self.width() + 1))
                y = max(bounds.top(), min(pos.y(), bounds.bottom() - self.height() + 1))
                self.move(x, y)
                self.moved.emit()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._press is not None:
            was_drag = self.dragging
            self._press, self.dragging = None, False
            self.state = self.base
            self._last_frame_at = monotonic()
            (self.dropped if was_drag else self.clicked).emit()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.open_panel.emit()


class Bubble(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | _NOFOCUS
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.anchor = None
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.label.setMaximumWidth(260)
        self.label.setStyleSheet("background:#fffdf5;border:2px solid #b07a1c;border-radius:12px;"
                                 "padding:7px 11px;color:#3a2a0a;font:600 10pt 'Segoe UI';")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 12)
        lay.addWidget(self.label)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def say(self, text, anchor, seconds=5):
        self.label.setText(text)
        self.label.adjustSize()
        self.adjustSize()
        self.anchor = anchor
        self.show()
        self.raise_()
        self.reposition()
        self.timer.start(int(seconds * 1000))

    def reposition(self):
        if self.anchor is None or not self.isVisible():
            return
        g = self.anchor.geometry()
        s = QGuiApplication.screenAt(g.center()) or QGuiApplication.primaryScreen()
        a = s.availableGeometry()
        x = g.center().x() - self.width() // 2 + 28
        above = g.top() - self.height() + 18
        below = g.bottom() + 1
        y = above if above >= a.top() else min(below, a.bottom() - self.height() + 1)
        self.move(max(a.left(), min(x, a.right() - self.width() + 1)),
                  max(a.top(), min(y, a.bottom() - self.height() + 1)))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, y = self.width() // 2, self.height() - 13
        path = QPainterPath()
        path.moveTo(cx - 8, y); path.lineTo(cx, y + 11); path.lineTo(cx + 8, y); path.closeSubpath()
        p.fillPath(path, QColor("#fffdf5"))
        p.setPen(QPen(QColor("#b07a1c"), 2))
        p.drawLine(cx - 8, y, cx, y + 11); p.drawLine(cx, y + 11, cx + 8, y)
