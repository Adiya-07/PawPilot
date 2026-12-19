"""The agent's complete action space. NOTE: there is deliberately no kill/terminate tool."""
from __future__ import annotations
from .tools import ToolRegistry, ToolSpec

PET_STATES = ["idle", "walk", "walking", "sit", "sitting", "sleep", "sleeping",
              "bark", "barking", "happy", "sad", "angry", "annoyed", "playful", "sassy"]
_HWND = {"hwnd": {"type": "int", "required": True, "min": 1}}


def build_registry(backend, hooks) -> ToolRegistry:
    """backend: observe/minimize/close/close_tab; hooks: speak(text), set_state(state)."""
    reg = ToolRegistry()

    def speak(text):
        hooks.speak(text)
        return True, "shown"

    def set_pet_state(state):
        hooks.set_state(state)
        return True, state

    reg.register(ToolSpec("speak", "Show a speech bubble above the dog.",
                          {"text": {"type": "str", "required": True, "max_len": 240}}, speak))
    reg.register(ToolSpec("set_pet_state", "Change the dog animation.",
                          {"state": {"type": "str", "required": True, "enum": PET_STATES}}, set_pet_state))
    reg.register(ToolSpec("minimize_window", "Minimize the foreground distraction window.",
                          dict(_HWND), lambda hwnd: backend.minimize(hwnd), risk="window_action"))
    reg.register(ToolSpec("close_window_gracefully",
                          "Politely ask a window to close (WM_CLOSE). App may prompt to save.",
                          dict(_HWND), lambda hwnd: backend.close(hwnd), risk="window_action"))
    reg.register(ToolSpec("close_browser_tab", "Close only the active browser tab (Ctrl+W).",
                          dict(_HWND), lambda hwnd: backend.close_tab(hwnd), risk="window_action"))
    return reg
