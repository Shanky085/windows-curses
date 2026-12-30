"""Real-terminal regression check for assume_default_colors compatibility."""
import asyncio
import curses
import sys
from pathlib import Path

def rejects(fn, *args):
    try:
        fn(*args)
    except curses.error:
        return True
    return False

def check(stdscr):
    expected = "--expect-supported" in sys.argv
    curses.start_color()
    initial = curses.pair_content(0)
    assert rejects(curses.init_pair, 0, curses.COLOR_RED, curses.COLOR_BLACK)
    assert rejects(curses.assume_default_colors, -2, 0)
    assert rejects(curses.assume_default_colors, 0, curses.COLORS)
    assert curses.pair_content(0) == initial
    assert rejects(curses.init_pair, 2, curses.COLOR_RED, -1)
    curses.init_pair(1, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.assume_default_colors(curses.COLOR_GREEN, curses.COLOR_BLUE)
    assert curses.pair_content(0) == (curses.COLOR_GREEN, curses.COLOR_BLUE)
    assert curses.pair_content(1) == (curses.COLOR_RED, curses.COLOR_BLACK)
    bg_rejected = rejects(curses.init_pair, 2, curses.COLOR_RED, -1)
    fg_rejected = rejects(curses.init_pair, 3, -1, curses.COLOR_BLUE)
    assert bg_rejected == fg_rejected
    assert bg_rejected != expected, (bg_rejected, expected)
    if expected:
        assert curses.pair_content(2)[0] == curses.COLOR_RED
        assert curses.pair_content(3)[1] == curses.COLOR_BLUE
    assert rejects(curses.assume_default_colors, 0, -2)
    assert curses.pair_content(0) == (curses.COLOR_GREEN, curses.COLOR_BLUE)
    assert rejects(curses.init_pair, 0, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.assume_default_colors(-1, -1)
    if expected:
        curses.init_pair(2, -1, -1)
    curses.use_default_colors()
    curses.init_pair(2, -1, -1)
    stdscr.addstr(0, 0, "Default color test", curses.color_pair(1))
    stdscr.refresh()
    return "PATCHED_DEFAULT_COLOR_API_PASS" if expected else "BASELINE_MISSING_MINUS_ONE_SUPPORT"

async def main():
    from tui_test import TuiTest
    async with TuiTest.ephemeral("issue10-compat") as t:
        await t.run(sys.executable, "-I", str(Path(__file__).resolve()), "--probe", sys.argv[1], cols=80, rows=24, wait_ready=False)
        await t.wait_exit(timeout=20000)
        display = await t.text(full=True)
        print(display)
        state = await t.state()
        assert state.exited == 0 and state.exit_signal is None, state
        marker = "PATCHED_DEFAULT_COLOR_API_PASS" if "--expect-supported" in sys.argv else "BASELINE_MISSING_MINUS_ONE_SUPPORT"
        assert marker in display
    print("WINDOWS_PROBE_PASS")

if __name__ == "__main__":
    if "--probe" in sys.argv:
        print(curses.wrapper(check), flush=True)
    else:
        asyncio.run(main())
