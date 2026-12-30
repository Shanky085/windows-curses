"""Interactive smoke test of a native Windows ARM64 curses wheel."""
import asyncio
import curses
from pathlib import Path
import sys
import sysconfig

def demo(stdscr):
    assert sysconfig.get_platform() == "win-arm64"
    stdscr.keypad(True)
    rows, cols = stdscr.getmaxyx()
    assert rows >= 10 and cols >= 40, (rows, cols)
    assert curses.has_colors()
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    stdscr.addstr(0, 0, "ARM64 ready", curses.color_pair(1))
    stdscr.addstr(1, 0, "Unicode: caf\u00e9 \u03a9")
    stdscr.addstr(2, 0, "Press a, Left, Right, q")
    stdscr.refresh()

    for index, (expected, label) in enumerate(
        [("a", "ASCII ok"), (curses.KEY_LEFT, "Left ok"), (curses.KEY_RIGHT, "Right ok")]
    ):
        got = stdscr.get_wch()
        assert got == expected, (got, expected)
        stdscr.addstr(4 + index, 0, label)
        stdscr.refresh()
    assert stdscr.get_wch() == "q"

async def verify():
    from tui_test import TuiTest
    async with TuiTest.ephemeral("arm64-curses") as terminal:
        await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()), "--demo",
                           cols=60, rows=15, wait_ready=False)
        await terminal.get_by_text("ARM64 ready").expect(timeout=10000)
        await terminal.get_by_text("Unicode: caf\u00e9 \u03a9").expect(timeout=10000)
        for key, label in [("a", "ASCII ok"), ("Left", "Left ok"), ("Right", "Right ok")]:
            await terminal.keyboard.press(key)
            await terminal.get_by_text(label).expect(timeout=10000)
        await terminal.keyboard.press("q")
        await terminal.wait_exit(timeout=15000)
        state = await terminal.state()
        assert state.exited == 0 and state.exit_signal is None, state
        print("NATIVE_ARM64_INTERACTIVE_TERMINAL_PASS")

if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        curses.wrapper(demo)
    else:
        asyncio.run(verify())
