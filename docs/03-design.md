# 3. Design
## Architecture
```mermaid
flowchart LR
  FG[Windows foreground window] -->|observe| AG[PawAgent: classify + escalate]
  AG -->|ToolCall| EX[Executor]
  EX --> REG[Tool Registry] --> VAL[Argument validation] --> POL[Policy engine] --> TOOL[Tool handler]
  TOOL --> WIN[Win32 backend: minimize / WM_CLOSE / Ctrl+W]
  TOOL --> UI[Pet + speech bubble]
  EX --> LOG[(audit.jsonl)]
  AG --> ST[(AgentState / state.json)]
  PERS[Personality: offline lines or LLM] --> AG
  CFG[(config.json)] --> AG & POL
```
## Agent loop
1. **Observe** `backend.observe()` -> `Observation(hwnd, pid, process, title, class, exe)` once per second during a session.
2. **Decide** `classify()` (allow app > browser keyword rules > block app > strict-mode default), debounce, count offence,
   pick step from escalation ladder (`warn`, `minimize`, `close`).
3. **Act** only via `Executor.run(ToolCall)`; speech/animation also go through tools so they are logged.

## Harness (`pawpilot/harness`)
| Module | Responsibility |
|---|---|
| tools.py | `ToolSpec`, `ToolRegistry` (duplicate protection), `validate_args` (types, enum, length, min, unknown keys) |
| builtin_tools.py | The whole action space: speak, set_pet_state, minimize_window, close_window_gracefully, close_browser_tab. No kill tool exists. |
| policy.py | Rules for window actions: emergency, active session, target==observed foreground, not self, not protected (hard-coded list + System32 path + user list), not dialog, not allowlisted, not unsaved (close only), per-window cooldown |
| state.py | Session state, offences, cooldowns, history persistence |
| executor.py | lookup -> validate -> policy -> execute -> log; handler exceptions contained |
| logger.py | JSONL audit with size rotation |

## Key decisions
* **Escalation ladder** keeps the dog playful: bark first, force nothing.
* **WM_CLOSE not terminate**: apps decide whether to prompt for saving; PawPilot never overrides that. Dialog windows
  (`#32770`) are never touched, so "Save changes?" prompts are safe; 20 s cooldown avoids repeated close requests.
* **Keyword rules only for browsers** so a file named `reddit_scraper.py` in VS Code is not a "distraction".
* **Backend abstraction** (`observe/minimize/close/close_tab`) makes logic testable without Windows.
* **LLM optional**: OpenAI-compatible HTTP via `urllib`, 5 s timeout, runs in a worker thread, falls back to offline lines.
* **UI**: frameless translucent always-on-top `Tool` windows with `WindowDoesNotAcceptFocus`; bubble is click-through.
  `SpriteBank` preserves the original 4x5 walk/sit/sleep/bark/happy sheet and separately loads the 4x4 sad/angry/
  playful/sassy mood sheet. Mood frames are scaled into the original animation canvas and cross-faded over the
  independent base animation. `BehaviorDirector` handles low-frequency chatter, ignored-pet moods, focus-aware
  scheduling and occasional cursor play; it cannot execute window actions.
* **Personality**: 100+ offline contextual lines, no-repeat recent history, mood-matched animations, configurable
  chatter interval, and optional OpenAI-compatible generation with offline fallback.
## Data
`%APPDATA%\PawPilot\config.json`, `state.json`, `logs\audit.jsonl` (JSON, human-readable, user-deletable).
