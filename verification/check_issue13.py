"""Documented single-panel refresh check in an isolated Windows terminal."""
import asyncio
import curses
import curses.panel
from pathlib import Path
import sys
import tempfile
import time

EXPECTED = ("BACKGROUND", "BACKGROUND", "PANEL_FIRST", "PANEL_FIRST", "PANEL_LAST")

def checkpoint(directory, step):
    (directory / f"ready-{step}").touch()
    end = time.monotonic() + 20
    while not (directory / f"continue-{step}").exists():
        if time.monotonic() > end:
            raise TimeoutError(f"checkpoint {step}")
        time.sleep(0.02)

def demo(screen, directory):
    directory = Path(directory)
    screen.addstr(0, 0, "panel rendering test")
    screen.addstr(3, 4, "BACKGROUND")
    screen.refresh()
    checkpoint(directory, 0)
    window = curses.newwin(3, 24, 2, 3)
    window.addstr(1, 1, "PANEL_FIRST")
    panel = curses.panel.new_panel(window)
    assert panel.window() is window
    assert not panel.hidden()
    curses.panel.update_panels()
    checkpoint(directory, 1)
    curses.doupdate()
    checkpoint(directory, 2)
    window.addstr(1, 1, "PANEL_LAST ")
    curses.panel.update_panels()
    checkpoint(directory, 3)
    curses.doupdate()
    checkpoint(directory, 4)
    assert panel.window() is window

async def verify():
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as d:
        directory = Path(d)
        async with TuiTest.ephemeral("panel-render-test") as terminal:
            await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()),
                               "--demo", d, cols=60, rows=15, wait_ready=False)
            for i, expected in enumerate(EXPECTED):
                deadline = time.monotonic() + 12
                while not (directory / f"ready-{i}").exists():
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"child readiness {i}")
                    await asyncio.sleep(0.02)
                await terminal.get_by_text(expected).expect(timeout=6000)
                for alternate in set(EXPECTED) - {expected}:
                    await terminal.get_by_text(alternate).expect(not_=True, timeout=2000)
                print("PANEL_STAGE_PASS", i, expected, flush=True)
                (directory / f"continue-{i}").touch()
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
    print("DOCUMENTED_PANEL_RENDERING_PASS", sys.version.split()[0])

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        curses.wrapper(demo, sys.argv[2])
    else:
        asyncio.run(verify())
