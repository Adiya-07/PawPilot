"""Context-aware, affectionate sass with a complete offline dialogue library."""
from __future__ import annotations

import json
import random
import urllib.request
from collections import defaultdict, deque

APP_LINES = {
    "instagram": [
        "Instagram again? Your research must be groundbreaking.",
        "Ah yes, scrolling reels. Very peer-reviewed.",
        "Another reel? Your thesis is practically writing itself.",
    ],
    "youtube": [
        "YouTube? Is that a lecture or a 40-minute cat compilation?",
        "One video turns into twelve. I've seen the data.",
        "That autoplay button is not your project supervisor.",
    ],
    "reddit": [
        "Reddit won't write your report. I checked.",
        "Ah, the sacred scroll of 'just five more minutes.'",
        "Crowdsourced procrastination. Bold research method.",
    ],
    "facebook": ["Facebook. How retro. Back to {task}.", "Your assignment did not post a status update."],
    "twitter": ["Tweeting about {task} is not doing {task}.", "The deadline cannot hear your hot takes."],
    "netflix": ["Netflix? Your task is {task}, not another season.", "The next episode is not a study break plan."],
    "tiktok": ["TikTok. Bold choice for someone with a deadline.", "Your thumb is doing more work than you are."],
    "discord": [
        "Discord? Those memes can wait. Treats can't. Neither can {task}.",
        "The group chat will survive your absence. Probably.",
    ],
    "steam": ["Steam. Sure. The game will still be there after {task}.", "That quest can wait; your deadline can't."],
    "whatsapp": ["WhatsApp can wait. Your group chat is not on fire.", "Tell them the dog confiscated your phone."],
    "spotify": ["Playlist curation is not {task}, human.", "Track number 37 and still no progress. Impressive."],
}

EVENT_LINES = {
    "warn": [
        "Absolutely not. Back to work, human.",
        "{app}? Really? I'm watching you.",
        "I saw that. Wag-wag of disappointment.",
        "Distraction #{count}. I'm keeping score.",
        "Instagram again? Your research must be groundbreaking.",
        "I have four legs and somehow I'm carrying this entire project.",
        "Oh, don't mind me. Just watching your future evaporate.",
        "Close it yourself, or I will. Politely. Probably.",
    ],
    "minimize": [
        "I asked nicely. The distraction is taking a little nap.",
        "Second warning. I am developing a very specific side-eye.",
        "There goes {app}. Look at us, making progress by force of paws.",
        "I minimized it. You are welcome, and mildly embarrassing.",
        "That app needed a timeout. So did you, apparently.",
        "The screen is clearer. Your conscience is next.",
    ],
    "close": [
        "Politely closing {app}. Ask nicely next time.",
        "Door's closing on {app}. Back to {task}.",
        "I gave it every chance. Unlike your attention span.",
        "That's enough scrolling. Your future called; it wants a draft.",
        "Closed, not conquered. Finish {task} before the next rematch.",
        "I did the clicking. You do the assignment. Fair trade.",
    ],
    "repeat_distraction": [
        "We literally discussed this ten seconds ago.",
        "How are you losing an argument with a dog?",
        "I'm not angry. I'm disappointed. Actually, I'm both.",
        "You came back to it? That's commitment pointed in the wrong direction.",
        "I recognize this app. We have already had this conversation.",
        "Again? My eyebrows would be higher if I had eyebrows.",
        "The distraction returned. So did my judgment.",
        "This is becoming a routine, and I did not approve the choreography.",
    ],
    "pet": [
        "Bribery? Continue.",
        "Fine. I like you again.",
        "Behind the ears, peasant.",
        "Petting me is not a career path.",
        "I accept payment in scratches and completed assignments.",
        "There. You may remain in my good graces for a moment.",
        "Excellent service. Now apply that focus to {task}.",
        "I was busy judging you. This is an acceptable interruption.",
    ],
    "annoyed": [
        "All right, that is enough. I have a dignity to maintain.",
        "I enjoy attention. I did not authorize a full-time poking schedule.",
        "Four pats in fifteen seconds? I am a dog, not a doorbell.",
        "Personal space, human. We will resume affection after a short cooldown.",
        "You have summoned the annoyed face. Use this power responsibly.",
        "I am still fond of you. I am also going to sit over here.",
    ],
    "ignored": [
        "Hello? Your emotionally neglected dog is still here.",
        "I'm beginning to think this is a one-sided relationship.",
        "I have been sitting here, being adorable, for an unreasonable time.",
        "You forgot your dog. I will remember this during treat negotiations.",
        "A little attention? No? Fine. I will sigh dramatically.",
        "My emotional support human appears to need support.",
        "I did not adopt myself, you know.",
        "Even a head pat would improve this management situation.",
    ],
    "back_on_task": [
        "Good human. Treat-worthy.",
        "Look at you, focusing! I'm almost proud.",
        "Wait. You're actually working?",
        "Look at my little human being competent.",
        "Good human. Who's a productive little human?",
        "There it is. That magnificent, rare thing called progress.",
        "You returned to the task. I knew you had it in you. Barely.",
        "Excellent work. I shall try not to look surprised.",
    ],
    "session_start": [
        "Focus time: {task}. I'm on guard duty.",
        "{task}? Let's go. I'll bark if you wander.",
        "A focus session! I have prepared my sternest supervisory face.",
        "Starting the clock. Impress me, human.",
        "You work; I supervise. Finally, a sensible arrangement.",
        "All right, {task}. Let's make your future self less annoyed.",
    ],
    "session_complete": [
        "Session done! You survived without me biting anything. Mostly.",
        "Time! Great work on {task}. Walk?",
        "You finished a focus session. I am choosing to be delighted.",
        "Look at that: effort, progress, and no open social feed.",
        "You did the thing! I never doubted you for more than several minutes.",
        "Session complete. Please accept this extremely dignified celebration.",
        "Proud of you. Do not make me say it twice.",
        "That was excellent work. I shall try not to brag about you.",
    ],
    "stopped": [
        "Session stopped. Quitters get no treats. Kidding. Mostly.",
        "Ended early. I'm not mad. I'm just filing this under 'interesting.'",
        "Clock stopped. Your task is still there, inconveniently.",
        "A strategic retreat? I will allow you to call it that.",
        "We can restart when you are ready. I will be over here, judging gently.",
    ],
    "emergency": [
        "Emergency stop. Standing down. All paws off.",
        "Okay, okay. Leash is off. Everything is yours.",
        "Understood. I am pausing the barking, not the affection.",
        "Emergency stop received. Your desktop, your rules.",
    ],
    "click": [
        "Boop. Yes, I'm adorable. Now work.",
        "Pets cost focus minutes.",
        "Woof. That's all you get.",
        "Hey! Focus on {task}, not me.",
    ],
    "drag": [
        "Put me down gently, human.",
        "Whee. Okay, that was fun. Don't tell anyone.",
        "Relocation approved. Barely.",
        "I will remember this during your next belly-rub request.",
    ],
    "idle": [
        "Psst. Start a focus session. I'm bored.",
        "I could be sleeping, but I'd rather judge you.",
        "Zero distractions today? Suspicious.",
        "I have paws, opinions, and absolutely no supervision.",
        "This silence is lovely. A little progress would be lovelier.",
    ],
    "nudge": [
        "Still on {task}? Good. Keep going.",
        "Hydrate. Then back to {task}. I am an excellent life coach.",
        "I'm watching. Lovingly. Mostly.",
        "A tiny stretch, a sip of water, then back to being impressive.",
        "You have got this. I have got the judgment covered.",
    ],
    "focus_chatter": [
        "I would have finished your assignment by now, but unfortunately, paws.",
        "Don't worry. I believe in you. Against my better judgment.",
        "Status report: you are working, and I am trying not to look shocked.",
        "I am being quiet so you can focus. This is a personal sacrifice.",
        "Your progress is looking suspiciously real. Keep it up.",
        "A little more {task}, then you can admire my excellent supervision.",
        "I am proud of you. Please pretend I said something sarcastic instead.",
        "Focus maintained. Treat budget under review.",
    ],
    "random_chatter": [
        "My biggest mistake was adopting you. My best one, too. Don't get smug.",
        "I would have finished your assignment by now, but unfortunately, paws.",
        "Don't worry. I believe in you. Against my better judgment.",
        "I have been practicing my patient face. This is the patient face.",
        "Do you think dogs get paid for project management? I should.",
        "I was promised adventure. This appears to be mostly tabs.",
        "You are lucky you are cute. We are both lucky, actually.",
        "I have a joke about procrastination, but I will tell it later.",
        "The human is thinking. I can hear the loading music.",
        "Just checking in. No pressure. A little pressure. Affectionate pressure.",
    ],
    "procrastination": [
        "That is an impressively elaborate way to avoid {task}.",
        "You opened another tab. The task remains undefeated.",
        "The deadline is not a decorative suggestion, you know.",
        "Ah, productive procrastination. My favourite fictional productivity.",
        "I see the plan: avoid the task until it becomes an emergency.",
        "Your future self has asked me to intervene.",
        "That was not a break; that was a side quest with no rewards.",
        "Eye roll initiated. Please return to {task}.",
    ],
    "protected": [
        "I can't touch {app}. I will stare at you disapprovingly instead.",
        "That window is protected. My judgment remains fully operational.",
        "I have paws off the system apps. You, however, still have a task.",
        "Safety says no. The side-eye says absolutely.",
    ],
    "unsaved": [
        "Looks like unsaved work in {app}. I will only minimize it.",
        "I'd close that, but your unsaved work has legal protection.",
        "Your draft is safe. My patience is resting comfortably.",
        "I spotted unsaved work. Minimized, not mangled. Good dog.",
    ],
}

APP_KEYS = list(APP_LINES)
SYSTEM_PROMPT = (
    "You are PawPilot, a stubborn, sarcastic, playful golden retriever who keeps a human focused. "
    "Sound witty, sassy, and affectionately teasing, never cruel. Reply with ONE short sentence, max 18 words. "
    "No profanity, threats, or emojis."
)


def app_key(ctx: dict) -> str:
    hay = f"{ctx.get('site', '')} {ctx.get('app', '')} {ctx.get('title', '')}".lower()
    return next((key for key in APP_KEYS if key in hay), "")


def mood_for_event(event: str, ctx: dict | None = None) -> str | None:
    ctx = ctx or {}
    if event in ("warn", "minimize", "close", "repeat_distraction", "procrastination"):
        try:
            offence = int(ctx.get("offence", ctx.get("count", 1)))
        except (TypeError, ValueError):
            offence = 1
        return "angry" if offence >= 2 or event == "repeat_distraction" else "sassy"
    if event in ("pet", "click", "drag", "play"):
        return "playful"
    if event == "annoyed":
        return "angry"
    if event in ("ignored",):
        return "sad"
    if event in ("back_on_task", "session_start", "session_complete", "focus_chatter"):
        return "happy"
    if event in ("idle", "nudge", "random_chatter", "protected", "unsaved", "stopped"):
        return "sassy"
    if event == "emergency":
        return "sad"
    return None


class _Fmt(defaultdict):
    def __missing__(self, key):
        return ""


class Personality:
    def __init__(self, config, rng: random.Random | None = None):
        self.cfg, self.rng = config, rng or random.Random()
        self._recent: deque[str] = deque(maxlen=32)

    def offline(self, event: str, ctx: dict | None = None) -> str:
        ctx = dict(ctx or {})
        event = event if event in EVENT_LINES else "random_chatter"
        pool = list(EVENT_LINES[event])
        if event in ("warn", "minimize", "close"):
            pool.extend(APP_LINES.get(app_key(ctx), []))
        pool = list(dict.fromkeys(pool))
        choices = [line for line in pool if line not in self._recent]
        if not choices:
            choices = pool
        line = self.rng.choice(choices)
        self._recent.append(line)
        ctx.setdefault("app", "that")
        ctx.setdefault("task", "your task")
        ctx.setdefault("count", 1)
        ctx.setdefault("offence", ctx["count"])
        return line.format_map(_Fmt(str, ctx))[:240]

    def generate(self, event: str, ctx: dict | None = None) -> str:
        """Use the configured OpenAI-compatible endpoint, with offline dialogue as fallback."""
        ctx = dict(ctx or {})
        llm = self.cfg["llm"]
        if not llm.get("enabled"):
            return self.offline(event, ctx)
        try:
            prompt = (f"Event: {event}. Mood: {mood_for_event(event, ctx) or 'neutral'}. "
                      f"Task: {ctx.get('task', '')}. App/site: {ctx.get('site') or ctx.get('app', '')}. "
                      f"Distractions: {ctx.get('count', 0)}; offence number: {ctx.get('offence', 0)}.")
            body = json.dumps({
                "model": llm["model"],
                "max_tokens": 60,
                "temperature": 0.95,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            }).encode()
            headers = {"Content-Type": "application/json"}
            if llm.get("api_key"):
                headers["Authorization"] = "Bearer " + llm["api_key"]
            req = urllib.request.Request(llm["base_url"].rstrip("/") + "/chat/completions", body, headers)
            with urllib.request.urlopen(req, timeout=float(llm.get("timeout", 5))) as response:
                text = json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"].strip()
            text = " ".join(text.split()).strip('"')
            if text:
                return text[:160]
        except Exception:
            pass
        return self.offline(event, ctx)
