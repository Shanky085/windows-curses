"""Drive the existing Unicode line test using a separate x86 Python."""
import asyncio
from pathlib import Path
import sys

from tui_test import TuiTest


async def main():
    target, phase = sys.argv[1:]
    test = Path(__file__).resolve().parents[1] / "tests/check_unicode_lines.py"
    async with TuiTest.ephemeral("unicode-x86-" + phase) as term:
        await term.run(target, "-I", str(test), "--hold", cols=60, rows=26,
                       wait_ready=False)
        marker = "READY_CAPTURE 36 0" if phase == "baseline" else "READY_CAPTURE 0 0"
        await term.get_by_text(marker).expect(timeout=20000)
        if phase == "patched":
            await term.get_by_text("▓▓▓").expect(timeout=10000)
        await term.keyboard.press("q")
        await term.wait_exit(timeout=15000)
        state = await term.state()
        assert state.exited == (1 if phase == "baseline" else 0), state
        assert state.exit_signal is None, state
    print("X86_UNICODE_LINE_" + phase.upper() + "_PASS")


if __name__ == "__main__":
    asyncio.run(main())
