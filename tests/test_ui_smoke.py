import os, tempfile, unittest
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["PAWPILOT_HOME"] = tempfile.mkdtemp()
try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt, QPoint, QRect
    from PySide6.QtGui import QImage, QColor
    from PySide6.QtTest import QTest
    HAVE_QT = True
except ImportError:
    HAVE_QT = False


@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class TestUiSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from pawpilot.app import Controller
        from tests.fakes import FakeBackend, win
        cls.backend = FakeBackend()
        cls.ctl = Controller(backend=cls.backend)
        cls.ctl.start()
        cls.win = staticmethod(win)

    def test_sprites_all_states_all_orientations(self):
        from pawpilot.ui.sprites import STATES
        for st, n in STATES.items():
            for f in (1, -1, 2, -2):
                self.assertEqual(len(self.ctl.bank.frames[(st, f)]), n)
        self.assertEqual(self.ctl.bank.get("walk", 2, 0).size().height(),
                         self.ctl.bank.get("walk", 1, 0).size().width())

    def test_mood_sheet_is_loaded_and_fitted_to_original_animation_canvas(self):
        from pawpilot.ui.sprites import MOOD_STATES
        for state, count in MOOD_STATES.items():
            self.assertEqual(len(self.ctl.bank.frames[(state, 1)]), count)
            for frame in self.ctl.bank.frames[(state, 1)]:
                self.assertEqual(frame.size(), self.ctl.bank.size)

    def test_emotion_event_sets_matching_visual_mood_and_dialogue(self):
        c = self.ctl
        with patch.object(c.personality, "generate", return_value="Bribery? Continue."):
            c._show_event("pet", {"task": "testing"})
        self.assertEqual(c.pet.mood, "playful")
        self.assertEqual(c.bubble.label.text(), "Bribery? Continue.")
        with patch.object(c.personality, "generate", return_value="Good human."):
            c._show_event("back_on_task", {"task": "testing"})
        self.assertEqual(c.pet.mood, "happy")

    def test_combined_sprite_sheet_frames_and_state_aliases(self):
        import tempfile
        from pathlib import Path
        from pawpilot.ui.sprites import SpriteBank

        folder = Path(tempfile.mkdtemp())
        sheet = QImage(40, 50, QImage.Format.Format_RGBA8888)
        for y in range(sheet.height()):
            for x in range(sheet.width()):
                sheet.setPixelColor(x, y, QColor(x // 10 * 40, y // 10 * 40, 10, 255))
        self.assertTrue(sheet.save(str(folder / "spritesheet.png")))
        bank = SpriteBank(folder)
        self.assertEqual(bank.get("walking", 1, 0).size().width(), 10)
        self.assertEqual(bank.get("barking", 1, 1).toImage().pixelColor(0, 0), QColor(40, 120, 10, 255))
        self.assertEqual(bank.get("idle", 1, 0).size().width(), 10)

    def test_per_state_sprite_strips(self):
        import tempfile
        from pathlib import Path
        from pawpilot.ui.sprites import STATES, SpriteBank

        folder = Path(tempfile.mkdtemp())
        for state, count in STATES.items():
            strip = QImage(count * 8, 8, QImage.Format.Format_RGBA8888)
            for x in range(strip.width()):
                for y in range(strip.height()):
                    strip.setPixelColor(x, y, QColor(x // 8 * 30, 80, 10, 255))
            self.assertTrue(strip.save(str(folder / f"{state}_sheet.png")))
        bank = SpriteBank(folder)
        for state, count in STATES.items():
            self.assertEqual(len(bank.frames[(state, 1)]), count)

    def test_left_facing_sprite_is_mirrored_not_inverted(self):
        import tempfile
        from pathlib import Path
        from pawpilot.ui.sprites import SpriteBank

        folder = Path(tempfile.mkdtemp())
        sheet = QImage(40, 50, QImage.Format.Format_RGBA8888)
        sheet.fill(QColor(0, 0, 0, 0))
        sheet.setPixelColor(0, 0, QColor(255, 0, 0, 255))
        sheet.setPixelColor(9, 0, QColor(0, 255, 0, 255))
        self.assertTrue(sheet.save(str(folder / "spritesheet.png")))
        bank = SpriteBank(folder)
        right = bank.get("walk", 1, 0).toImage()
        left = bank.get("walk", -1, 0).toImage()
        self.assertEqual(left.pixelColor(0, 0), right.pixelColor(right.width() - 1, 0))

    def test_pet_transparent_topmost_and_animates(self):
        p = self.ctl.pet
        self.assertTrue(p.testAttribute(Qt.WA_TranslucentBackground))
        self.assertTrue(p.windowFlags() & Qt.WindowStaysOnTopHint)
        from time import monotonic
        p.override_until = 0; p.move(100, 100); p.facing = 1; p.next_think = monotonic() + 999
        p.set_base("walk"); x0 = p.x()
        for _ in range(10): p._tick()
        self.assertNotEqual(p.x(), x0)

    def test_pet_walks_screen_perimeter_and_turns_vertically(self):
        p = self.ctl.pet
        bounds = QRect(0, 0, p.width() + 120, p.height() + 100)
        p._route_geo = None
        p._route_index = 3
        p.move(bounds.right() - p.width() + 1, bounds.bottom() - p.height() + 1)
        p._walk_step(bounds, distance=1000)
        self.assertEqual(p.x(), bounds.left())
        self.assertEqual(p.facing, -1)
        p._walk_step(bounds, distance=1000)
        self.assertEqual(p.y(), bounds.top())
        self.assertEqual(p.facing, -2)

    def test_drag_moves_pet_and_click_emits(self):
        p, got = self.ctl.pet, []
        p.clicked.connect(lambda: got.append("click"))
        QTest.mouseClick(p, Qt.LeftButton, pos=QPoint(50, 50))
        self.assertEqual(got, ["click"])
        x0, y0 = p.x(), p.y()
        QTest.mousePress(p, Qt.LeftButton, pos=QPoint(50, 50))
        QTest.mouseMove(p, QPoint(90, 20)); QTest.mouseRelease(p, Qt.LeftButton, pos=QPoint(90, 20))
        self.assertTrue(p.x() != x0 or p.y() != y0)

    def test_session_flow_through_ui_and_emergency(self):
        c = self.ctl
        c.start_session("unit test", 5)
        self.assertTrue(c.state.active)
        self.backend.obs = self.win("discord.exe", "Discord", hwnd=3)
        c.tick()
        self.assertEqual(c.state.distractions, 1)
        self.assertTrue(c.bubble.isVisible() or c.bubble.label.text())
        c.emergency()
        self.assertFalse(c.state.active); self.assertTrue(c.state.emergency)

    def test_panel_lists_and_refresh(self):
        pn = self.ctl.panel
        pn.which.setCurrentIndex(1); pn.entry.setText("mygame"); pn._add_item()
        self.assertIn("mygame.exe", self.ctl.cfg["block_apps"])
        pn.listw.setCurrentRow(pn.listw.count() - 1); pn._remove_item()
        self.assertNotIn("mygame.exe", self.ctl.cfg["block_apps"])
        pn.refresh()

    def test_speech_bubble_positions_after_becoming_visible(self):
        bubble = self.ctl.bubble
        bubble.say("A freshly positioned bubble.", self.ctl.pet, 1)
        self.assertTrue(bubble.isVisible())
        self.assertEqual(bubble.anchor, self.ctl.pet)
        self.assertNotEqual(bubble.pos(), QPoint())
        bubble.hide()

    def test_settings_save_rescales_pet(self):
        pn = self.ctl.panel
        w0 = self.ctl.pet.width(); pn.scale.setCurrentText("1.25"); pn._save_settings()
        self.assertGreater(self.ctl.pet.width(), w0)
        pn.scale.setCurrentText("1.0"); pn._save_settings()

    def test_screenshots(self):
        out = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
        self.ctl.show_panel(); self.ctl.panel.grab().save(os.path.join(out, "screenshot_panel.png"))
        self.ctl.pet.grab().save(os.path.join(out, "screenshot_pet.png"))


if __name__ == "__main__":
    unittest.main()
