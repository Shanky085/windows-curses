"""Verify the released windows-curses mouse API; no physical mouse input."""
import asyncio
import curses
import sys
from pathlib import Path

def constants():
    actions = ("RELEASED", "PRESSED", "CLICKED", "DOUBLE_CLICKED", "TRIPLE_CLICKED")
    for button in range(1, 6):
        for bit, action in enumerate(actions):
            name = "BUTTON{}_{}".format(button, action)
            if button == 5 and sys.version_info < (3, 10):
                assert not hasattr(curses, name), name
            else:
                assert getattr(curses, name) == 1 << ((button - 1) * 5 + bit), name
    assert not any(hasattr(curses, "BUTTON{}_RESERVED_EVENT".format(i)) for i in range(1, 6))
    print("CONSTANTS_PASS", sys.version, "button5 exported:", hasattr(curses, "BUTTON5_PRESSED"))

def wheel(stdscr):
    # PDCurses 3.0+ encodes wheel up/down as button 4/5 pressed.
    # Before Python 3.10 the second public name is absent, but underlying
    # event bit is still defined by the pinned PDCurses header.
    expected = (curses.BUTTON4_PRESSED, getattr(curses, "BUTTON5_PRESSED", 0x00200000))
    available, old = curses.mousemask(curses.ALL_MOUSE_EVENTS)
    try:
        stdscr.keypad(True)
        stdscr.timeout(1000)
        for flag in expected:
            assert available & flag, (available, flag)
            curses.ungetmouse(0, 7, 3, 0, flag)
            assert stdscr.getch() == curses.KEY_MOUSE, flag
            event = curses.getmouse()
            assert event == (0, 7, 3, 0, flag), event
    finally:
        curses.mousemask(old)
    print("SYNTHETIC_WHEEL_ROUNDTRIP_PASS", flush=True)

async def terminal():
    from tui_test import TuiTest
    async with TuiTest.ephemeral("mouse-issue-18") as t:
        await t.run(sys.executable, "-I", str(Path(__file__).resolve()), "--probe", cols=80, rows=24, wait_ready=False)
        await t.wait_exit(timeout=20000)
        state = await t.state()
        print("TERMINAL_TEXT", await t.text(full=True))
        assert state.exited == 0 and state.exit_signal is None, state
    print("WINDOWS_MOUSE_WHEEL_ROUNDTRIP_PASS")

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "--constants":
        constants()
    elif mode == "--terminal":
        asyncio.run(terminal())
    elif mode == "--probe":
        curses.wrapper(wheel)
