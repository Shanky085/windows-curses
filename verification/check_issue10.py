"""Probe the standard color-pair API in real Windows console sessions."""
import asyncio
import curses
import sys
from pathlib import Path

def check(stdscr):
    observations = []
    assert curses.has_colors()
    curses.start_color()
    original = curses.pair_content(0)
    try:
        curses.init_pair(0, curses.COLOR_RED, curses.COLOR_BLACK)
    except curses.error:
        pass
    else:
        raise AssertionError("init_pair(0) should be rejected")
    assert curses.pair_content(0) == original
    curses.init_pair(1, curses.COLOR_RED, curses.COLOR_BLACK)
    assert curses.pair_content(1) == (curses.COLOR_RED, curses.COLOR_BLACK)
    observations.append("PAIR_ZERO_RESERVED")
    if sys.version_info >= (3, 14):
        assert hasattr(curses, "assume_default_colors")
        curses.assume_default_colors(curses.COLOR_GREEN, curses.COLOR_BLUE)
        assert curses.pair_content(0) == (curses.COLOR_GREEN, curses.COLOR_BLUE)
        observations.append("ASSUME_DEFAULT_COLORS_PAIR_ZERO_PASS")
        try:
            curses.init_pair(2, curses.COLOR_RED, -1)
        except curses.error:
            observations.append("ASSUME_DEFAULT_COLORS_MINUS_ONE_REJECTED")
        else:
            observations.append("ASSUME_DEFAULT_COLORS_MINUS_ONE_ACCEPTED")
        try:
            curses.assume_default_colors(-2, 0)
        except curses.error:
            pass
        else:
            raise AssertionError("invalid default color accepted")
        assert curses.pair_content(0) == (curses.COLOR_GREEN, curses.COLOR_BLUE)
    else:
        assert not hasattr(curses, "assume_default_colors")
    curses.use_default_colors()
    curses.init_pair(2, curses.COLOR_RED, -1)
    assert curses.pair_content(2)[0] == curses.COLOR_RED
    observations.append("USE_DEFAULT_COLORS_MINUS_ONE_PASS")
    stdscr.addstr(0, 0, "Color pair test", curses.color_pair(1))
    stdscr.refresh()
    return observations

async def run_terminal():
    from tui_test import TuiTest
    async with TuiTest.ephemeral("issue10-colors") as t:
        await t.run(sys.executable, "-I", str(Path(__file__).resolve()), "--probe", cols=80, rows=24, wait_ready=False)
        await t.wait_exit(timeout=20000)
        print(await t.text(full=True))
        state = await t.state()
        assert state.exited == 0 and state.exit_signal is None, state
    print("WINDOWS_PAIR_ZERO_PROBE_PASS")

if __name__ == "__main__":
    if "--probe" in sys.argv:
        print('\n'.join(curses.wrapper(check)), flush=True)
    else:
        asyncio.run(run_terminal())
