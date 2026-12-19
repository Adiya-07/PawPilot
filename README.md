# PawPilot - the sarcastic golden retriever focus agent

An animated golden retriever lives on your Windows desktop, watches the foreground app, and nags (then
politely closes) distractions during focus sessions. Python + PySide6 + pywin32 + psutil, JSON storage, no paid API.

## Install and run (Windows 10/11, Python 3.10+)
1. Double-click `setup.bat` (creates `.venv`, installs dependencies, runs the tests).
2. Double-click `run.bat`. The dog appears at the bottom-right; a tray icon is also added.
   If nothing happens, use `run_debug.bat` to see errors.

## Using it
* Double-click the dog (or tray icon) -> panel. Enter a task + minutes -> **Start focus**.
* Click the dog = pet it. Drag it anywhere. Right-click = menu.
* **Emergency stop**: red panel button, right-click/tray menu, or global hotkey **Ctrl+Alt+Shift+P**.
* *Lists* tab: allowed/blocked apps (process names like `discord.exe`) and site keywords (matched against browser window
  titles only), plus "never touch" apps. Mode `strict` treats everything not on the allowlist as a distraction.
* *Settings*: escalation style, dog size, optional LLM personality (any OpenAI-compatible endpoint, e.g. local Ollama).
  With the LLM off or unreachable the dog uses built-in offline sarcasm.

## How it decides (observe -> decide -> act)
Every second: observe foreground window -> classify (focus/neutral/distraction) -> escalate per offence
(`warn` -> `minimize` -> `close`) through the harness: registry -> validation -> **policy** -> execution -> JSONL audit log.

## Safety guarantees (enforced in `pawpilot/harness/policy.py`, covered by tests)
* No tool can kill/terminate a process; closing = `WM_CLOSE` (same as clicking X). Browsers: active tab only (Ctrl+W).
* Never touches: Windows system processes/paths, PawPilot itself, dialogs (incl. "Save changes?" prompts), allowlisted apps,
  user "never touch" apps, or any window that is not the one just observed in the foreground.
* Titles that look unsaved (`*`, `●`, "unsaved", "[Modified]") are only minimized, never closed.
* Emergency stop ends the session and blocks all window actions until a new session is started.

## Files
`main.py` entry | `pawpilot/agent.py` observe-decide-act | `pawpilot/harness/` tools, policy, state, executor, logger |
`pawpilot/personality.py` dialogue + LLM | `pawpilot/monitor.py` Win32 | `pawpilot/ui/` pet, bubble, panel |
`tests/` | `docs/` SDLC documents | `tools/make_assets.py` sprite generator.
User data: `%APPDATA%\PawPilot\` (config.json, state.json, logs\audit.jsonl).

## Testing status (be honest in your report)
62 automated tests pass on Linux (logic + PySide6 offscreen UI); see `docs/05-testing.md`.
**Windows-only behaviour (real foreground detection, WM_CLOSE, Ctrl+W, transparency, tray, hotkey) was NOT run by the
author's tooling** - use the manual checklist in `docs/05-testing.md` before submitting.
