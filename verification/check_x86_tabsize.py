"""Check reviewed tab-size APIs with native x86 Python and normal terminal output."""
import asyncio
from pathlib import Path
import runpy
import struct
import sys

def render(screen):
    import curses
    original = curses.get_tabsize()
    try:
        curses.set_tabsize(4)
        screen.addstr(0, 0, "a\tb")
        assert screen.instr(0, 0, 5) == b"a   b"
        curses.set_tabsize(8)
        screen.addstr(1, 0, "c\td")
        assert screen.instr(1, 0, 9) == b"c       d"
        screen.addstr(3, 0, "TABSIZE_RENDER_READY")
        screen.refresh()
        assert screen.getch() == ord("q")
    finally:
        curses.set_tabsize(original)

def target(phase):
    import curses
    assert struct.calcsize("P") == 4
    if phase == "baseline":
        assert not hasattr(curses, "get_tabsize")
        assert not hasattr(curses, "set_tabsize")
        print("TABSIZE_BASELINE_ABSENT", flush=True)
        input()
    else:
        assert callable(curses.get_tabsize) and callable(curses.set_tabsize)
        runpy.run_path(str(Path(__file__).resolve().parents[1] / "tests/check_tabsize.py"),
                       run_name="__main__")
        curses.wrapper(render)

async def verify(executable, phase):
    from tui_test import TuiTest
    async with TuiTest.ephemeral("tabsize-x86-" + phase) as terminal:
        await terminal.run(executable, "-I", str(Path(__file__).resolve()),
                           "--target", phase, cols=60, rows=15, wait_ready=False)
        if phase == "baseline":
            await terminal.get_by_text("TABSIZE_BASELINE_ABSENT").expect(timeout=15000)
            await terminal.keyboard.press("Enter")
        else:
            await terminal.get_by_text("TABSIZE_RENDER_READY").expect(timeout=20000)
            await terminal.get_by_text("a   b").expect(timeout=6000)
            await terminal.get_by_text("c       d").expect(timeout=6000)
            await terminal.keyboard.press("q")
        await terminal.wait_exit(timeout=15000)
        state = await terminal.state()
        assert state.exited == 0 and state.exit_signal is None, state
    print("X86_TABSIZE_" + phase.upper() + "_PASS", flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "--target":
        target(sys.argv[2])
    else:
        asyncio.run(verify(*sys.argv[1:]))
