# PawPilot progress

## Completed
- Added a sprite animation bank that supports combined sprite sheets, per-state strips, and the existing frame PNGs.
- Added mirrored and vertical orientations plus idle, walk, sit, sleep, bark, and happy states.
- Preserved the original 4x5 sheet and integrated the supplied 4x4 mood sheet as `assets/dog/moods_spritesheet.png`.
- Added sad, angry, playful and sassy mood overlays, aligned to the original frame canvas and smoothly cross-faded.
- Added a behavior director for ignored-pet sadness, focus-aware spontaneous chatter, and occasional cursor-chasing play.
- Expanded offline dialogue beyond 100 contextual lines, reduced recent repetition, mapped moods to dialogue, and added a configurable chatter interval/toggle.
- Implemented perimeter walking constrained to the active screen's taskbar-aware available area.
- Improved drag constraints and happy reactions, and fixed speech bubble positioning before display.
- Added tests for mood-sheet loading, emotional reactions, dialogue library, mood scheduling, and focus-aware behavior.
- Preserved focus classification, allow/block lists, harness policy, graceful close, and emergency-stop behavior.

## Verification
- `python -m unittest discover -s tests -v`: 81 tests pass, including the new behavior, dialogue, mood-sheet and emotional synchronization cases.
- Full desktop launch/visual verification still pending.
- Windows-only behavior still requires the manual checklist in `docs/05-testing.md`.

## Sprite sheet format
- Optional combined file: `assets/dog/spritesheet.png`, 4 columns x 5 rows in the order walk, sit, sleep, bark, happy.
- Mood file: `assets/dog/moods_spritesheet.png`, 4 columns x 4 rows in the order sad, angry, playful, sassy.
- Optional per-state strip: for example `assets/dog/walk_sheet.png`, with the state's configured frame count.
- Existing `{state}_{frame}.png` files remain supported as a fallback.
