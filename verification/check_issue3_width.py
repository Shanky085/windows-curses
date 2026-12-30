"""Measure ordinary BMP text cursor widths, away from window boundaries."""
import asyncio
import curses
import json
from pathlib import Path
import platform
import sys
import tempfile

CASES = [
    ("ascii", "abc", 3), ("accented", "café", 4),
    ("korean", "가나다", 6), ("cjk", "漢字", 4),
    ("fullwidth_latin", "ＡＢＣ", 6),
]

def demo(screen, output, wait_for_key):
    widths = {}
    for row, (name, value, expected) in enumerate(CASES, 2):
        screen.addstr(row, 2, value)
        y, x = screen.getyx()
        assert y == row
        widths[name] = x - 2
    screen.addstr(0, 0, "WIDTH CHECK READY")
    screen.refresh()
    Path(output).write_text(json.dumps(widths), encoding="utf-8")
    if wait_for_key:
        screen.timeout(10000)
        assert screen.get_wch() == "q"

def verify_file(output):
    widths = json.loads(Path(output).read_text(encoding="utf-8"))
    windows = platform.system() == "Windows"
    for name, value, expected in CASES:
        observed = widths[name]
        assert observed == (len(value) if windows else expected), (name, observed)
        print("WIDTH_OBSERVATION", name, "columns", observed, "expected_display_columns", expected)
    print("WIDTH_CHECK_PASS", platform.system(), platform.python_version())

async def verify_windows():
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as d:
        result = Path(d) / "width.json"
        async with TuiTest.ephemeral("curses-width-check") as terminal:
            await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()),
                               "--demo-wait", str(result), cols=60, rows=15,
                               wait_ready=False)
            await terminal.get_by_text("WIDTH CHECK READY").expect(timeout=10000)
            await terminal.get_by_text("abc").expect(timeout=10000)
            await terminal.get_by_text("café").expect(timeout=10000)
            await terminal.keyboard.press("q")
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
        verify_file(result)

if __name__ == "__main__":
    if len(sys.argv) == 3:
        if sys.argv[1] in ("--demo", "--demo-wait"):
            curses.wrapper(demo, sys.argv[2], sys.argv[1] == "--demo-wait")
        elif sys.argv[1] == "--verify":
            verify_file(sys.argv[2])
        else:
            raise ValueError("unknown mode")
    else:
        asyncio.run(verify_windows())
