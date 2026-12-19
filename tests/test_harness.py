import unittest
from pawpilot.harness import ToolRegistry, ToolSpec, validate_args, looks_unsaved
from pawpilot.models import Context, ToolCall
from tests.fakes import make_world, win


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.w = make_world()
        self.speak = self.w.ex.registry.get("speak")
        self.state_tool = self.w.ex.registry.get("set_pet_state")
        self.min = self.w.ex.registry.get("minimize_window")

    def test_valid(self): self.assertTrue(validate_args(self.speak, {"text": "hi"})[0])
    def test_missing(self): self.assertFalse(validate_args(self.speak, {})[0])
    def test_unknown_arg(self): self.assertFalse(validate_args(self.speak, {"text": "x", "evil": 1})[0])
    def test_wrong_type(self): self.assertFalse(validate_args(self.speak, {"text": 5})[0])
    def test_too_long(self): self.assertFalse(validate_args(self.speak, {"text": "x" * 999})[0])
    def test_enum(self): self.assertFalse(validate_args(self.state_tool, {"state": "explode"})[0])
    def test_animation_state_aliases(self):
        for state in ("idle", "walking", "sitting", "sleeping", "barking", "happy",
                      "sad", "angry", "annoyed", "playful", "sassy"):
            self.assertTrue(validate_args(self.state_tool, {"state": state})[0], state)
    def test_bool_is_not_int(self): self.assertFalse(validate_args(self.min, {"hwnd": True})[0])
    def test_min(self): self.assertFalse(validate_args(self.min, {"hwnd": 0})[0])
    def test_not_dict(self): self.assertFalse(validate_args(self.speak, "text")[0])


class TestRegistry(unittest.TestCase):
    def test_duplicate_rejected(self):
        r = ToolRegistry(); s = ToolSpec("a", "d", {}, lambda: (True, ""))
        r.register(s)
        with self.assertRaises(ValueError): r.register(s)

    def test_no_kill_tool(self):
        names = make_world().ex.registry.names()
        self.assertFalse([n for n in names if "kill" in n or "terminate" in n])
        self.assertIn("close_window_gracefully", names)


class TestPolicy(unittest.TestCase):
    def check(self, w, obs, tool="close_window_gracefully", active=True):
        if active: w.state.start("t", 10)
        res = w.ex.run(ToolCall(tool, {"hwnd": obs.hwnd}), Context(obs, w.clock()))
        return res

    def test_allowed_normal_app(self):
        w = make_world(); r = self.check(w, win("game.exe", "Cool Game"))
        self.assertTrue(r.ok); self.assertEqual(w.backend.calls, [("close", 1)])

    def test_protected_process(self):
        w = make_world(); r = self.check(w, win("explorer.exe", "File Explorer"))
        self.assertEqual(r.code, "PROTECTED"); self.assertEqual(w.backend.calls, [])

    def test_system_path_protected_but_notepad_exempt(self):
        w = make_world()
        self.assertTrue(w.policy.is_protected("foo.exe", r"C:\Windows\System32\foo.exe"))
        self.assertFalse(w.policy.is_protected("notepad.exe", r"C:\Windows\System32\notepad.exe"))

    def test_unknown_process_protected(self):
        w = make_world(); self.assertEqual(self.check(w, win("", "X")).code, "PROTECTED")

    def test_user_never_touch(self):
        w = make_world(never_touch_apps=["game.exe"])
        self.assertEqual(self.check(w, win("game.exe", "G")).code, "PROTECTED")

    def test_dialog_class(self):
        w = make_world(); self.assertEqual(self.check(w, win("game.exe", "Save?", cls="#32770")).code, "DIALOG")

    def test_unsaved_blocks_close_not_minimize(self):
        w = make_world(); o = win("game.exe", "*notes.txt")
        self.assertEqual(self.check(w, o).code, "UNSAVED")
        self.assertTrue(self.check(w, o, "minimize_window", active=False).ok)

    def test_hwnd_mismatch(self):
        w = make_world(); w.state.start("t", 5)
        r = w.ex.run(ToolCall("minimize_window", {"hwnd": 999}), Context(win("game.exe"), 0))
        self.assertEqual(r.code, "TARGET_MISMATCH")

    def test_no_session(self):
        w = make_world(); self.assertEqual(self.check(w, win("game.exe"), active=False).code, "NO_SESSION")

    def test_self_protected(self):
        w = make_world(); self.assertEqual(self.check(w, win("python.exe", pid=4242)).code, "SELF")

    def test_allowlisted_not_touched(self):
        w = make_world(); self.assertEqual(self.check(w, win("code.exe", "main.py")).code, "ALLOWLISTED")

    def test_emergency_blocks_actions_but_not_speech(self):
        w = make_world(); w.state.start("t", 5); w.state.emergency_stop()
        o = win("game.exe")
        self.assertEqual(w.ex.run(ToolCall("minimize_window", {"hwnd": 1}), Context(o, 0)).code, "EMERGENCY")
        self.assertTrue(w.ex.run(ToolCall("speak", {"text": "bye"}), Context(None, 0)).ok)

    def test_close_cooldown(self):
        w = make_world(); o = win("game.exe", "G")
        self.assertTrue(self.check(w, o).ok)
        self.assertEqual(self.check(w, o, active=False).code, "COOLDOWN")
        w.clock.advance(25)
        self.assertTrue(self.check(w, o, active=False).ok)

    def test_unknown_tool_and_bad_args(self):
        w = make_world()
        self.assertEqual(w.ex.run(ToolCall("kill_process", {"pid": 1}), Context(None, 0)).code, "UNKNOWN_TOOL")
        self.assertEqual(w.ex.run(ToolCall("speak", {}), Context(None, 0)).code, "INVALID_ARGS")

    def test_audit_written(self):
        w = make_world(); self.check(w, win("explorer.exe", "x"))
        self.assertTrue(any("PROTECTED" in l for l in w.audit.tail()))

    def test_looks_unsaved(self):
        for t in ("*Untitled - Notepad", "doc.txt*", "● main.py - VS Code", "Report [Modified]"):
            self.assertTrue(looks_unsaved(t), t)
        self.assertFalse(looks_unsaved("main.py - VS Code"))


class TestNoForceKill(unittest.TestCase):
    def test_source_never_terminates_processes(self):
        import pathlib, re
        root = pathlib.Path(__file__).resolve().parent.parent / "pawpilot"
        bad = re.compile(r"\.kill\(|\.terminate\(|TerminateProcess|taskkill|os\.kill\(")
        for f in root.rglob("*.py"):
            self.assertIsNone(bad.search(f.read_text("utf-8")), f"force-kill API found in {f}")


if __name__ == "__main__":
    unittest.main()
