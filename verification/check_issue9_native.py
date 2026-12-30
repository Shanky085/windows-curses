"""Distinguish terminal transport from native console key records.

Only writes synthetic Backspace/Ctrl+H/a records to this isolated test
process's own console input buffer. It does not send desktop keystrokes.
"""
import asyncio
import ctypes as C
from ctypes import wintypes as W
import curses
import json
from pathlib import Path
import sys
import tempfile

class KeyEvent(C.Structure):
    _fields_ = [("down", W.BOOL), ("repeat", W.WORD),
                ("vk", W.WORD), ("scan", W.WORD),
                ("character", W.WCHAR), ("modifiers", W.DWORD)]

class InputRecord(C.Structure):
    _fields_ = [("event_type", W.WORD), ("key", KeyEvent)]

def enqueue(vk, scan, char, modifiers):
    # This process runs in the test harness's freshly created pseudoconsole.
    assert C.sizeof(KeyEvent) == 16 and C.sizeof(InputRecord) == 20
    kernel = C.WinDLL("kernel32", use_last_error=True)
    kernel.GetStdHandle.argtypes = [W.DWORD]
    kernel.GetStdHandle.restype = W.HANDLE
    kernel.GetConsoleMode.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
    kernel.GetConsoleMode.restype = W.BOOL
    kernel.WriteConsoleInputW.argtypes = [
        W.HANDLE, C.POINTER(InputRecord), W.DWORD, C.POINTER(W.DWORD)]
    kernel.WriteConsoleInputW.restype = W.BOOL
    handle = kernel.GetStdHandle(W.DWORD(-10).value)
    mode = W.DWORD()
    if not kernel.GetConsoleMode(handle, C.byref(mode)):
        raise C.WinError(C.get_last_error())
    records = (InputRecord * 2)(
        InputRecord(1, KeyEvent(True, 1, vk, scan, char, modifiers)),
        InputRecord(1, KeyEvent(False, 1, vk, scan, char, modifiers)),
    )
    count = W.DWORD()
    if not kernel.WriteConsoleInputW(handle, records, 2, C.byref(count)):
        raise C.WinError(C.get_last_error())
    assert count.value == 2

def demo(screen, output):
    results = []
    screen.timeout(3000)
    screen.keypad(True)
    for method in ["getch", "get_wch"]:
        for label, vk, scan, char, modifiers in [
            ("Backspace", 0x08, 0x0E, "\b", 0),
            ("Ctrl+H", 0x48, 0x23, "\b", 0x0008),
            ("a", 0x41, 0x1E, "a", 0),
        ]:
            curses.flushinp()
            enqueue(vk, scan, char, modifiers)
            value = getattr(screen, method)()
            assert value != -1, (method, label)
            code = ord(value) if isinstance(value, str) else value
            results.append(dict(method=method, key=label, code=code,
                                kind=type(value).__name__, vk=vk,
                                modifiers=modifiers))
            if label == "a":
                assert code == 97
    Path(output).write_text(json.dumps(results), encoding="utf-8")
    screen.addstr(0, 0, "native observations complete")
    screen.refresh()
    screen.timeout(10000)
    assert screen.get_wch() == "q"

async def verify():
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as d:
        output = Path(d) / "native.json"
        async with TuiTest.ephemeral("curses-native-console-records") as terminal:
            await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()),
                               "--demo", str(output), cols=60, rows=15,
                               wait_ready=False)
            await terminal.get_by_text("native observations complete").expect(timeout=20000)
            await terminal.keyboard.press("q")
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
        records = json.loads(output.read_text(encoding="utf-8"))
        assert len(records) == 6
        for entry in records:
            print("NATIVE_KEY_RECORD", json.dumps(entry))
        print("NATIVE_CONSOLE_OBSERVATION_PASS")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        curses.wrapper(demo, sys.argv[2])
    else:
        asyncio.run(verify())
