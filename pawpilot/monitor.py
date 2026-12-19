"""Windows foreground-window observation and graceful window actions (pywin32 + psutil)."""
from __future__ import annotations
import os, time
from .models import Observation

try:  # Windows-only; imports fail elsewhere so the rest of the project stays testable.
    import win32api, win32con, win32gui, win32process
    import psutil
    HAS_WIN32 = True
except ImportError:  # pragma: no cover
    HAS_WIN32 = False


class Win32Backend:
    """observe/minimize/close/close_tab. Every method returns (ok, message). Never terminates processes."""

    def __init__(self):
        self.self_pid = os.getpid()

    def observe(self) -> Observation | None:
        if not HAS_WIN32:
            return None
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd or not win32gui.IsWindowVisible(hwnd):
                return None
            title, cls = win32gui.GetWindowText(hwnd), win32gui.GetClassName(hwnd)
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            name = exe = ""
            try:
                proc = psutil.Process(pid)
                name = proc.name()
                exe = proc.exe()
            except (psutil.Error, OSError):
                pass
            return Observation(hwnd, pid, name, title, cls, exe, time.time())
        except Exception:
            return None

    def minimize(self, hwnd: int):
        if not HAS_WIN32 or not win32gui.IsWindow(hwnd):
            return False, "window gone"
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
        return True, "minimized"

    def close(self, hwnd: int):
        """WM_CLOSE == the user clicking the X: apps may show a save prompt and keep running."""
        if not HAS_WIN32 or not win32gui.IsWindow(hwnd):
            return False, "window gone"
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        return True, "close requested"

    def close_tab(self, hwnd: int):
        if not HAS_WIN32 or not win32gui.IsWindow(hwnd):
            return False, "window gone"
        if win32gui.GetForegroundWindow() != hwnd:      # never send keys to the wrong window
            return False, "target no longer foreground"
        for vk, up in ((win32con.VK_CONTROL, 0), (ord("W"), 0), (ord("W"), win32con.KEYEVENTF_KEYUP),
                       (win32con.VK_CONTROL, win32con.KEYEVENTF_KEYUP)):
            win32api.keybd_event(vk, 0, up, 0)
        return True, "tab close requested"
