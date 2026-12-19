import os
import random
import tempfile
import unittest

from pawpilot.behavior import BehaviorDirector
from pawpilot.config import Config
from pawpilot.personality import EVENT_LINES, Personality, mood_for_event


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class TestDialogue(unittest.TestCase):
    def setUp(self):
        cfg = Config(os.path.join(tempfile.mkdtemp(), "config.json"))
        self.personality = Personality(cfg, random.Random(3))

    def test_offline_library_has_at_least_one_hundred_lines(self):
        self.assertGreaterEqual(sum(len(lines) for lines in EVENT_LINES.values()), 100)

    def test_dialogue_avoids_repeats_until_recent_history_exhausts_pool(self):
        lines = [self.personality.offline("pet") for _ in range(len(EVENT_LINES["pet"]))]
        self.assertEqual(len(lines), len(set(lines)))

    def test_contextual_app_line_includes_the_detected_distraction(self):
        results = {
            self.personality.offline("warn", {"app": "chrome.exe", "site": "instagram"})
            for _ in range(40)
        }
        self.assertTrue(any("Instagram" in line for line in results))

    def test_event_moods_match_their_dialogue_intent(self):
        self.assertEqual(mood_for_event("pet"), "playful")
        self.assertEqual(mood_for_event("ignored"), "sad")
        self.assertEqual(mood_for_event("back_on_task"), "happy")
        self.assertEqual(mood_for_event("warn", {"offence": 1}), "sassy")
        self.assertEqual(mood_for_event("warn", {"offence": 2}), "angry")


class TestBehaviorDirector(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.cfg = Config(os.path.join(tempfile.mkdtemp(), "config.json"))
        self.behavior = BehaviorDirector(self.cfg, random.Random(5), self.clock)

    def test_ignored_pet_gets_one_sad_reaction_until_interaction(self):
        self.clock.advance(179)
        self.assertFalse(any(cue.event == "ignored" for cue in self.behavior.tick(False)))
        self.clock.advance(1)
        cues = self.behavior.tick(False)
        self.assertIn(("ignored", "sad"), [(cue.event, cue.mood) for cue in cues])
        self.assertFalse(any(cue.event == "ignored" for cue in self.behavior.tick(False)))
        self.behavior.note_interaction()
        self.clock.advance(180)
        self.assertTrue(any(cue.event == "ignored" for cue in self.behavior.tick(False)))

    def test_focus_chatter_is_less_frequent_than_idle_chatter(self):
        self.behavior.set_focus_active(True)
        self.clock.advance(359)
        self.assertFalse(self.behavior.tick(True))
        self.clock.advance(1)
        cues = self.behavior.tick(True)
        self.assertIn("focus_chatter", [cue.event for cue in cues])
        self.assertEqual(self.behavior.next_chat - self.clock(), 360)

    def test_spontaneous_play_emits_animation_without_speech(self):
        self.behavior.next_play = self.clock()
        cues = self.behavior.tick(False, bubble_visible=True)
        self.assertTrue(any(cue.play and cue.mood == "playful" for cue in cues))
        self.assertFalse(any(cue.event for cue in cues))

    def test_chatter_can_be_disabled(self):
        self.cfg["chatter_enabled"] = False
        self.behavior.next_chat = 0
        self.behavior.next_play = 10000
        self.assertFalse(self.behavior.tick(False))

    def test_chatter_off_keeps_sad_mood_but_suppresses_unsolicited_speech(self):
        self.cfg["chatter_enabled"] = False
        self.clock.advance(180)
        cues = self.behavior.tick(False)
        self.assertIn("sad", [cue.mood for cue in cues])
        self.assertFalse(any(cue.event for cue in cues))


if __name__ == "__main__":
    unittest.main()
