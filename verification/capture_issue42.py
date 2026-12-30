"""Capture actual output from a released Windows wheel in a pseudoconsole."""
import asyncio
import base64
import hashlib
from pathlib import Path
import sys
from tui_test import TuiTest, RenderStyle, WindowStyle

async def main():
    async with TuiTest.ephemeral("issue42-demo", style=RenderStyle(window=WindowStyle(title_bar=False))) as terminal:
        demo = Path(__file__).resolve().with_name("demo_issue42.py")
        await terminal.run(sys.executable, "-I", str(demo), cols=60, rows=15, wait_ready=False)
        await terminal.get_by_text("Selected: Files").expect(timeout=10000)
        await terminal.keyboard.press("Down")
        await terminal.get_by_text("Selected: Settings").expect(timeout=10000)
        await terminal.screenshot("windows-curses-example.png")
        result = Path("windows-curses-example.png").read_bytes()
        assert result[:8] == b"\x89PNG\r\n\x1a\n"
        assert len(result) < 300000
        print("CAPTURE_SHA256", hashlib.sha256(result).hexdigest())
        encoded = base64.b64encode(result).decode("ascii")
        for i in range(0, len(encoded), 2048):
            print("CAPTURE_CHUNK", i // 2048, encoded[i:i+2048])
        print("CAPTURE_END", len(encoded))
        await terminal.keyboard.press("q")
        await terminal.wait_exit(timeout=15000)
        state = await terminal.state()
        assert state.exited == 0 and state.exit_signal is None, state
        print("WINDOWS_SCREENSHOT_INTERACTION_PASS")

asyncio.run(main())
