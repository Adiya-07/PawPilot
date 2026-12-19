# 5. Testing
## Automated suite
Run `python -m unittest discover -s tests -v`. UI tests require PySide6; install the declared dependencies with
`setup.bat` on Windows before running them.
| Suite | What it proves |
|---|---|
| tests/test_harness.py | argument validation for base and mood states, registry, every policy rule, executor error paths, audit log, cooldown, emergency, no force-kill API |
| tests/test_agent.py | classification rules, escalation ladder, debounce, unsaved downgrade, protected processes in strict mode, praise, emergency, completion, persistence, personality and LLM fallback, config merge/corruption recovery |
| tests/test_behavior.py | 100+ offline dialogue lines, recent-repeat avoidance, mood mapping, ignored-pet reaction, focus-aware chatter cadence, optional chatter, spontaneous play |
| tests/test_ui_smoke.py | original and mood sheet loading/normalization, mood/dialogue synchronization, animation orientations, screen-perimeter movement, transparency, interactions, bubble positioning and panel flow |

Focus classification (allowlists, blocklists and strict mode), session completion, emergency stop, policy enforcement,
graceful close, unsaved-work protection and the no-force-kill invariant remain covered by `test_agent.py` and
`test_harness.py`.

## Not verified by the offscreen automated suite (requires manual Windows run)
`monitor.py` (GetForegroundWindow, psutil on real processes, PostMessage WM_CLOSE, Ctrl+W via keybd_event), true window
transparency/click-through and always-on-top behaviour, focus-stealing behaviour, system tray, RegisterHotKey emergency hotkey,
`setup.bat`/`run.bat`. The offscreen UI tests do not prove these.

## Manual Windows checklist (record results before submission)
| # | Steps | Expected | Result |
|---|---|---|---|
| M1 | `run.bat`; look at dog; click another window | Dog transparent, on top; clicking another app is not blocked, dog does not take focus | |
| M2 | Drag dog; click; double-click; right-click | Moves; happy+bubble; panel opens; menu shows | |
| M2a | Let the dog walk for one minute | Patrols all available screen edges, turns at corners, stays above the taskbar | |
| M3 | Start 1-min session | Countdown runs, session-complete line + happy animation | |
| M4 | Session, open Notepad then Discord (or a game) | Panel "Watching:" shows app + verdict | |
| M5 | Open Instagram in Chrome with offence ladder default | 1st warn, 2nd minimize, 3rd closes only the tab | |
| M6 | Notepad with typed unsaved text (title `*Untitled`) in strict mode / blocklist notepad.exe | Only minimized, never closed; Explorer/Task Manager never touched | |
| M7 | Press Ctrl+Alt+Shift+P / red button during session | Session ends, no further actions | |
| M8 | Enable LLM with Ollama running, then stop Ollama | LLM lines, then fallback to offline lines without errors | |
| M9 | Close and reopen | Lists/settings persisted; second launch shows "already running" | |
