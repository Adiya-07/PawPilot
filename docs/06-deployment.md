# 6. Deployment
Target: Windows 10/11, Python 3.10-3.12 (64-bit), no admin rights needed.
1. Unzip `PawPilot.zip` anywhere (avoid OneDrive-synced folders for `.venv` speed).
2. `setup.bat` -> creates `.venv`, `pip install -r requirements.txt`, runs the test suite.
3. `run.bat` -> launches with `pythonw` (no console). `run_debug.bat` shows errors.
Autostart (optional): put a shortcut to `run.bat` in `shell:startup`.
Uninstall: delete the folder and `%APPDATA%\PawPilot`.
Optional LLM: install Ollama, `ollama pull llama3.2`, enable in Settings (default URL `http://localhost:11434/v1`).
Troubleshooting: if pywin32 import fails run `.venv\Scripts\python -m pywin32_postinstall -install`.
The original `assets\dog\spritesheet.png` remains the 4x5 walk, sit, sleep, bark and happy sheet.
`assets\dog\moods_spritesheet.png` is a separate 4x4 sheet (sad, angry, playful, sassy; four frames per row), fitted
to the original sheet's 224x224 frame canvas. The matching Gemini source is preserved as an RGBA PNG. Original
per-state strips and `{state}_{frame}.png` fallbacks remain available for the base animations.
Autonomous chatter is enabled by default, every two minutes while idle and less often during focus. Disable it or
adjust its interval in Settings; the ignored-pet mood and rare nonverbal playful behavior are separate.
