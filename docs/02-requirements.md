# 2. Requirements
| ID | Requirement | Verified by |
|----|-------------|-------------|
| FR1 | Transparent always-on-top animated golden retriever (walk, sit, sleep, bark, happy) | test_sprites_*, test_pet_transparent_* (offscreen); visual check on Windows (manual M1) |
| FR2 | Draggable and clickable pet | test_drag_moves_pet_and_click_emits; M2 |
| FR3 | Sarcastic speech bubbles | TestPersonality, test_session_flow_through_ui |
| FR4 | Task input + countdown timer | test_session_completes, panel screenshot; M3 |
| FR5 | Configurable allowlist/blocklist | TestClassify, test_panel_lists_and_refresh, TestConfig |
| FR6 | Foreground app monitoring | `monitor.py` (Windows only - manual M4); logic via FakeBackend |
| FR7 | Gracefully close restricted apps | test_escalation_ladder..., TestPolicy; real WM_CLOSE: manual M5 |
| FR8 | Distraction counter | test_escalation_ladder_and_counter, test_debounce |
| FR9 | Emergency stop | test_emergency_*; hotkey: manual M7 |
| FR10 | Protect system processes and unsaved work | TestPolicy, TestNoForceKill; real apps: manual M6 |
| FR11 | Contextual personality, optional LLM, offline fallback | TestPersonality (incl. unreachable LLM) |
| FR12 | Compact settings UI | test_settings_save_rescales_pet, screenshot |
| NFR1 | Minimal dependencies (PySide6, pywin32, psutil) | requirements.txt |
| NFR2 | No paid API; works offline | personality.py |
| NFR3 | Never force-kill | no kill tool; static source scan test |
| NFR4 | Observable: every decision/tool call logged | test_audit_written; Log tab |
| NFR5 | Low overhead: 1 Hz poll, single-process | design (not benchmarked) |
| NFR6 | Pet must not steal focus | WindowDoesNotAcceptFocus flag (manual M1) |

**Use cases.** UC1 start session; UC2 distraction detected -> escalate; UC3 return to task -> praise; UC4 emergency stop;
UC5 edit lists; UC6 enable LLM.
**Assumptions.** Windows 10/11, Python 3.10+, user-level privileges (cannot/should not touch elevated apps).
