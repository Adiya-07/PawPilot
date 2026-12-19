# 7. Maintenance
* **Corrective:** read `%APPDATA%\PawPilot\logs\audit.jsonl` (or Log tab) - every observation-driven decision, policy denial and tool result is recorded.
* **Adaptive:** Windows/PySide6 updates - pin ranges in requirements.txt; re-run tests; re-check manual checklist.
* **Perfective:** ideas - per-session reports, more breeds/animations, schedule-based sessions, browser-URL awareness via extension, installer (PyInstaller).
* **Extending the agent:** add a `ToolSpec` in `builtin_tools.py`, give it a `risk` level; window-affecting tools are automatically
  subject to the policy engine; add tests in `tests/test_harness.py`.
* **Adding dialogue:** edit `EVENT_LINES` / `APP_LINES` in `personality.py` (placeholders `{task} {app} {count}`).
* **Adding autonomous behavior:** update `BehaviorDirector` in `pawpilot/behavior.py`; keep behavior cues visual/dialogue-only and add deterministic clock-driven tests.
* **Updating art:** preserve the base sheet and replace/add the mood sheet as documented in `docs/06-deployment.md`; no drawing or asset-generation step is needed.
* **Config reference:** see `pawpilot/config.py` `DEFAULT_CONFIG`.
