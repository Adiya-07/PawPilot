import json, os, tempfile, unittest, urllib.error
from pawpilot.agent import classify
from pawpilot.config import Config
from pawpilot.personality import Personality, EVENT_LINES
from tests.fakes import make_world, win


class TestClassify(unittest.TestCase):
    def setUp(self): self.cfg = Config(os.path.join(tempfile.mkdtemp(), "c.json"))
    def test_allow_app(self): self.assertEqual(classify(win("code.exe", "x"), self.cfg).label, "focus")
    def test_block_app(self): self.assertEqual(classify(win("discord.exe", "x"), self.cfg).label, "distraction")
    def test_browser_block_keyword(self):
        v = classify(win("chrome.exe", "(1) Instagram - Google Chrome"), self.cfg)
        self.assertEqual((v.label, v.matched), ("distraction", "instagram"))
    def test_browser_allow_keyword_wins(self):
        self.assertEqual(classify(win("chrome.exe", "Python tutorial - YouTube"), self.cfg).label, "focus")
    def test_keywords_only_apply_to_browsers(self):
        self.assertEqual(classify(win("somegame.exe", "reddit simulator"), self.cfg).label, "neutral")
    def test_strict_mode(self):
        self.cfg["mode"] = "strict"
        self.assertEqual(classify(win("somegame.exe", "x"), self.cfg).label, "distraction")
        self.assertEqual(classify(win("code.exe", "x"), self.cfg).label, "focus")
    def test_unknown_process_ignored(self): self.assertEqual(classify(win("", "x"), self.cfg).label, "ignored")


class TestAgentFlow(unittest.TestCase):
    def setUp(self):
        self.w = make_world(); self.w.agent.start_session("thesis", 25)

    def step(self, obs, dt=21):
        self.w.backend.obs = obs; self.w.clock.advance(dt); return self.w.agent.tick()

    def test_focus_app_no_action(self):
        r = self.step(win("code.exe", "main.py"))
        self.assertFalse(r.new_distraction); self.assertEqual(self.w.state.distractions, 0)
        self.assertEqual(self.w.backend.calls, [])

    def test_escalation_ladder_and_counter(self):
        o = win("chrome.exe", "Instagram - Chrome", pid=7, hwnd=9)
        self.step(o); self.assertEqual(self.w.backend.calls, [])                 # warn
        self.step(o); self.assertEqual(self.w.backend.calls, [("minimize", 9)])  # minimize
        self.step(o); self.assertEqual(self.w.backend.calls[-1], ("close_tab", 9))  # browser: tab only
        self.assertEqual(self.w.state.distractions, 3)
        self.assertTrue(any("Instagram" in s for s in self.w.hooks.said) or self.w.hooks.said)

    def test_repeated_distractions_use_angry_mood_and_repeat_dialogue(self):
        obs = win("discord.exe", "Discord", hwnd=12)
        self.step(obs)
        self.assertEqual(self.w.hooks.states[-1], "sassy")
        self.step(obs)
        self.assertEqual(self.w.hooks.states[-1], "angry")
        self.assertTrue(any(line in self.w.hooks.said[-1] for line in EVENT_LINES["repeat_distraction"]))

    def test_non_browser_closes_window_gracefully(self):
        o = win("discord.exe", "Discord", hwnd=3, cls="Chrome_WidgetWin_1")
        for _ in range(3): self.step(o)
        self.assertEqual(self.w.backend.calls[-1], ("close", 3))

    def test_debounce(self):
        o = win("discord.exe", "Discord", hwnd=3)
        self.step(o, 21); self.step(o, 1); self.step(o, 1)
        self.assertEqual(self.w.state.distractions, 1)

    def test_unsaved_downgrades_to_minimize(self):
        o = win("discord.exe", "*draft", hwnd=3)
        for _ in range(3): self.step(o)
        self.assertNotIn(("close", 3), self.w.backend.calls)
        self.assertIn(("minimize", 3), self.w.backend.calls)

    def test_protected_never_touched_in_strict_mode(self):
        self.w.cfg["mode"] = "strict"
        for _ in range(4): self.step(win("explorer.exe", "Documents", hwnd=5, pid=50))
        self.assertEqual(self.w.backend.calls, [])

    def test_back_on_task_praise(self):
        self.step(win("discord.exe", "D")); n = len(self.w.hooks.said)
        self.step(win("code.exe", "x"))
        self.assertGreater(len(self.w.hooks.said), n); self.assertIsNone(self.w.state.last_key)

    def test_emergency_stop(self):
        self.w.agent.emergency_stop()
        self.assertFalse(self.w.state.active); self.assertTrue(self.w.state.emergency)
        self.step(win("discord.exe", "D")); self.assertEqual(self.w.backend.calls, [])

    def test_session_completes(self):
        self.w.clock.advance(25 * 60 + 1)
        self.assertTrue(self.w.agent.tick().completed)
        self.assertEqual(self.w.state.completed_sessions(), 1)

    def test_history_persists(self):
        from pawpilot.harness import AgentState
        self.w.state.end("stopped")
        self.assertEqual(len(AgentState(self.w.state.path).history), 1)

    def test_new_session_clears_emergency(self):
        self.w.agent.emergency_stop(); self.w.agent.start_session("again", 5)
        self.assertFalse(self.w.state.emergency); self.assertTrue(self.w.state.active)


class TestPersonality(unittest.TestCase):
    def setUp(self): self.cfg = Config(os.path.join(tempfile.mkdtemp(), "c.json")); self.p = Personality(self.cfg)
    def test_every_event_has_lines(self):
        for ev in EVENT_LINES:
            self.assertTrue(self.p.offline(ev, {"task": "x", "app": "y", "count": 2}))
    def test_unknown_event_falls_back(self): self.assertTrue(self.p.offline("nope"))
    def test_formatting_safe_with_missing_fields(self):
        for _ in range(30): self.assertNotIn("{", self.p.offline("warn", {}))
    def test_app_specific_line_possible(self):
        seen = {self.p.offline("warn", {"site": "instagram", "task": "t"}) for _ in range(80)}
        self.assertTrue(any("Instagram" in s for s in seen))
    def test_llm_disabled_uses_offline(self): self.assertTrue(self.p.generate("warn", {"app": "x"}))
    def test_llm_failure_falls_back_offline(self):
        self.cfg["llm"].update(enabled=True, base_url="http://127.0.0.1:9/v1", timeout=1)
        self.assertTrue(self.p.generate("warn", {"app": "x", "task": "t"}))


class TestConfig(unittest.TestCase):
    def test_defaults_merge_and_normalize(self):
        d = tempfile.mkdtemp(); path = os.path.join(d, "c.json")
        json.dump({"block_apps": [" Foo.EXE ", "foo.exe"], "llm": {"enabled": True}, "escalation": ["bogus"]}, open(path, "w"))
        c = Config(path)
        self.assertEqual(c["block_apps"], ["foo.exe"]); self.assertTrue(c["llm"]["enabled"])
        self.assertEqual(c["llm"]["model"], "llama3.2"); self.assertEqual(c["escalation"], ["warn", "minimize", "close"])
    def test_save_roundtrip(self):
        path = os.path.join(tempfile.mkdtemp(), "c.json"); c = Config(path); c["default_minutes"] = 50; c.save()
        self.assertEqual(Config(path)["default_minutes"], 50)
    def test_chatter_settings_are_normalized_and_persisted(self):
        path = os.path.join(tempfile.mkdtemp(), "c.json")
        c = Config(path)
        c["chat_interval_seconds"] = 0
        c["ignored_after_seconds"] = "invalid"
        c["chatter_enabled"] = False
        c.save()
        loaded = Config(path)
        self.assertEqual(loaded["chat_interval_seconds"], 30)
        self.assertEqual(loaded["ignored_after_seconds"], 180)
        self.assertFalse(loaded["chatter_enabled"])
    def test_corrupt_file_recovers(self):
        path = os.path.join(tempfile.mkdtemp(), "c.json"); open(path, "w").write("{not json")
        self.assertEqual(Config(path)["default_minutes"], 25)


if __name__ == "__main__":
    unittest.main()
