"""Exercise trace hooks only on a synthetic screen in a temporary directory."""
import asyncio
import curses
import os
from pathlib import Path
import sys
import tempfile

def demo(screen, build):
    log = Path("trace")
    assert not log.exists()
    screen.addstr(0, 0, "synthetic pre-trace")
    screen.refresh()
    assert not log.exists()
    if build == "release":
        try:
            curses.traceon()
        except RuntimeError as exc:
            assert "without debug tracing" in str(exc)
        else:
            raise AssertionError("Release build falsely claimed tracing")
        curses.traceoff()
        assert not log.exists()
        screen.addstr(1, 0, "release refuses debug trace")
    else:
        curses.traceon()
        assert log.exists()
        try:
            screen.erase()
            screen.addstr(1, 0, "synthetic trace")
            screen.refresh()
        finally:
            curses.traceoff()
        logged = log.read_bytes()
        assert b"traceon() - called" in logged, logged[:200]
        assert b"traceoff() - called" in logged, logged[-200:]
        assert b"werase()" in logged, logged[:500]
        screen.addstr(2, 0, "debug enabled then disabled")
        screen.refresh()
        curses.traceoff()
        assert log.read_bytes() == logged
    screen.addstr(3, 0, "TRACE_CHECK_COMPLETE")
    screen.refresh()
    screen.timeout(10000)
    assert screen.get_wch() == "q"
    if build == "debug":
        assert log.read_bytes() == logged

def child(build):
    # Check initialization guard before any screen or trace file is created.
    try:
        curses.traceon()
    except curses.error:
        pass
    else:
        raise AssertionError("Expected initialization guard")
    assert not Path("trace").exists()
    curses.wrapper(demo, build)

async def verify(build):
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as d:
        env = os.environ.copy()
        env["PDC_TRACE_FLUSH"] = "1"
        async with TuiTest.ephemeral("pdc-trace-test") as terminal:
            await terminal.run(sys.executable, "-I", str(Path(__file__).resolve()),
                               "--demo", build, cwd=d, env=env, cols=60, rows=15,
                               wait_ready=False)
            await terminal.get_by_text("TRACE_CHECK_COMPLETE").expect(timeout=15000)
            await terminal.keyboard.press("q")
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
        if build == "debug":
            assert Path(d, "trace").stat().st_size > 0
        else:
            assert not Path(d, "trace").exists()
    print("PYTHON_TRACE_PROTOTYPE_PASS", build)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        child(sys.argv[2])
    else:
        asyncio.run(verify(sys.argv[1]))
