"""Low-frequency autonomous pet behaviour, separated from focus enforcement."""
from __future__ import annotations

import random
import time
from dataclasses import dataclass


MOOD_DURATION = {
    "sad": 22.0,
    "angry": 14.0,
    "playful": 12.0,
    "sassy": 10.0,
    "happy": 16.0,
}


@dataclass(frozen=True)
class BehaviorCue:
    event: str | None = None
    mood: str | None = None
    play: bool = False


class BehaviorDirector:
    """Schedules gentle chatter, ignored-pet reactions and occasional play."""

    def __init__(self, config, rng: random.Random | None = None, clock=time.monotonic):
        self.cfg, self.rng, self.clock = config, rng or random.Random(), clock
        now = self.clock()
        self.last_interaction = now
        self.next_chat = now + self._chat_interval()
        self.next_play = now + self.rng.uniform(45.0, 85.0)
        self._ignored = False
        self._was_focused = False
        self._pet_window_start = now
        self._pet_count = 0

    def _chat_interval(self):
        return max(30.0, float(self.cfg.get("chat_interval_seconds", 120)))

    def note_interaction(self):
        now = self.clock()
        self.last_interaction = now
        self._ignored = False
        if now - self._pet_window_start > 15.0:
            self._pet_window_start, self._pet_count = now, 0
        self._pet_count += 1
        self.next_chat = now + self._chat_interval()
        return self._pet_count

    def set_focus_active(self, active: bool):
        now = self.clock()
        if active != self._was_focused:
            self._was_focused = active
            self.next_chat = now + self._chat_interval() * (3.0 if active else 0.75)
            if not active:
                self.last_interaction = now
                self._ignored = False

    def reschedule_chatter(self):
        self.next_chat = self.clock() + self._chat_interval()

    def tick(self, focus_active: bool, bubble_visible: bool = False) -> list[BehaviorCue]:
        now = self.clock()
        cues = []

        if not bubble_visible and not focus_active and not self._ignored:
            ignored_after = max(60.0, float(self.cfg.get("ignored_after_seconds", 180)))
            if now - self.last_interaction >= ignored_after:
                self._ignored = True
                self.next_chat = now + self._chat_interval()
                event = "ignored" if self.cfg.get("chatter_enabled", True) else None
                cues.append(BehaviorCue(event, "sad"))

        if not focus_active and now >= self.next_play:
            cues.append(BehaviorCue(mood="playful", play=True))
            self.next_play = now + self.rng.uniform(55.0, 110.0)

        if bubble_visible or not self.cfg.get("chatter_enabled", True):
            return cues

        if now >= self.next_chat:
            event = "focus_chatter" if focus_active else "random_chatter"
            mood = "sassy" if event == "random_chatter" else "happy"
            cues.append(BehaviorCue(event, mood))
            self.next_chat = now + self._chat_interval() * (3.0 if focus_active else 1.0)

        return cues
