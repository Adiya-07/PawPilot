# 4. Implementation
Order of work (functional core first): config/models -> harness -> agent + personality -> tests -> sprites -> UI/controller -> scripts/docs.
| Area | File(s) |
|---|---|
| Entry / controller / tray / hotkey | main.py, pawpilot/app.py |
| Agent loop & classification | pawpilot/agent.py |
| Harness | pawpilot/harness/*.py |
| Windows integration | pawpilot/monitor.py (pywin32 + psutil; guarded import) |
| Personality | pawpilot/personality.py |
| Pet, bubble, panel | pawpilot/ui/pet.py, panel.py, sprites.py |
| Behaviour and personality | pawpilot/behavior.py (autonomous cues), pawpilot/personality.py (offline/LLM dialogue and mood mapping) |
| Assets | `assets/dog/spritesheet.png` (original 4x5) and `assets/dog/moods_spritesheet.png` (4x4 moods) |

Coding notes: type hints, small modules, config merged over defaults and normalised on load, atomic JSON writes,
logging that cannot raise, tool handlers return `(ok, message)`. The original sheet remains the source for walk, sit,
sleep, bark and happy; the separate mood sheet provides four frames each for sad, angry, playful and sassy. Mood
frames are fit to the original 224x224 animation canvas and use alpha cross-fades. Per-state strips and legacy frames
remain supported. Autonomous cues never call window-action tools.
Known limitations: UWP apps are seen as `ApplicationFrameHost.exe` (title rules apply); multi-monitor walking uses the
screen under the dog; elevated (admin) apps cannot be observed/closed by a non-elevated process; unsaved-work detection is a
title heuristic, not a guarantee (the real protection is that closing is only a polite request).
