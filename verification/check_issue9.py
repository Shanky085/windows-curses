"""Observe ordinary Backspace and Ctrl+H through Windows pseudoconsole."""
import asyncio
import curses
import json
from pathlib import Path
import sys
import tempfile

KEYS = ("Backspace", "Ctrl+H", "a", "Left")
MODES = (("getch", False), ("getch", True),
         ("get_wch", False), ("get_wch", True))

def demo(screen, output):
    data = []
    screen.timeout(10000)
    for method, keypad in MODES:
        screen.keypad(keypad)
        for key in KEYS:
            # Left is tested only in keypad mode, because non-keypad
            # terminal behavior is intentionally backend-specific.
            if key == "Left" and not keypad:
                continue
            index = len(data)
            screen.move(0, 0)
            screen.clrtoeol()
            screen.addstr(0, 0, f"ready {index}")
            screen.refresh()
            got = getattr(screen, method)()
            assert got != -1, (method, keypad, key)
            number = ord(got) if isinstance(got, str) else got
            data.append(dict(method=method, keypad=keypad, key=key,
                             value=number, kind=type(got).__name__))
            screen.move(1, 0)
            screen.clrtoeol()
            screen.addstr(1, 0, f"received {index}")
            screen.refresh()
    Path(output).write_text(json.dumps(data), encoding="utf-8")
    screen.addstr(2, 0, "finished press q")
    screen.refresh()
    assert screen.get_wch() == "q"

async def verify():
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as d:
        result = Path(d) / "result.json"
        async with TuiTest.ephemeral("curses-key-test") as terminal:
            await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()),
                               "--demo", str(result), cols=60, rows=15,
                               wait_ready=False)
            index = 0
            for method, keypad in MODES:
                for key in KEYS:
                    if key == "Left" and not keypad:
                        continue
                    await terminal.get_by_text(f"ready {index}").expect(timeout=10000)
                    await terminal.keyboard.press(key)
                    await terminal.get_by_text(f"received {index}").expect(timeout=10000)
                    index += 1
            await terminal.get_by_text("finished press q").expect(timeout=10000)
            await terminal.keyboard.press("q")
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
        records = json.loads(result.read_text(encoding="utf-8"))
        assert len(records) == 14
        for entry in records:
            if entry["key"] == "a":
                assert entry["value"] == ord("a"), entry
            if entry["key"] == "Left":
                assert entry["value"] == curses.KEY_LEFT, entry
            print("KEY_RESULT", json.dumps(entry), flush=True)
        print("BACKSPACE_OBSERVATION_PASS", "KEY_BACKSPACE", curses.KEY_BACKSPACE)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        curses.wrapper(demo, sys.argv[2])
    else:
        asyncio.run(verify())
