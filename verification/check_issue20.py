"""Exercise ordinary color APIs in a disposable Windows terminal."""
import asyncio
import curses
import json
import pathlib
import sys
import tempfile

def exercise(screen):
    assert curses.has_colors()
    curses.start_color()
    colors, pairs = curses.COLORS, curses.COLOR_PAIRS
    assert colors >= 16 and pairs >= 16, (colors, pairs)
    attrs = (0, curses.A_BOLD, curses.A_REVERSE, curses.A_UNDERLINE,
             curses.A_BOLD | curses.A_REVERSE)
    checks = 0
    for number in range(min(pairs, 256)):
        if number:
            fg, bg = number % 16, (number // 16) % 16
            curses.init_pair(number, fg, bg)
        for style in attrs:
            decoded = curses.pair_number(curses.color_pair(number) | style)
            # Never use an unexpected decoded value as a pair index.
            assert decoded == number, (number, decoded)
            if number:
                assert curses.pair_content(decoded) == (fg, bg), (number, decoded)
            checks += 1
    palette = []
    for color in range(16):
        try:
            rgb = curses.color_content(color)
        except curses.error:
            palette.append(None)
        else:
            assert len(rgb) == 3 and all(0 <= v <= 1000 for v in rgb), rgb
            palette.append(rgb)
    extended = []
    if curses.can_change_color():
        for color in (16, 42, 255):
            if color >= colors:
                continue
            try:
                before = curses.color_content(color)
            except curses.error:
                before = None
            expected = (150, 450, 750)
            curses.init_color(color, *expected)
            after = curses.color_content(color)
            assert after == expected, (color, after)
            extended.append({"color": color, "before": before, "after": after})
    assert extended, "runner did not expose extended palette"
    screen.addstr(0, 0, "COLOR CHECKS PASS")
    screen.refresh()
    assert screen.getch() == ord("q")
    return {"colors": colors, "pairs": pairs, "pair_checks": checks,
            "base_palette": palette, "extended": extended}

async def verify():
    from tui_test import TuiTest
    with tempfile.TemporaryDirectory() as tmp:
        result_path = pathlib.Path(tmp) / "result.json"
        async with TuiTest.ephemeral("curses-color") as terminal:
            await terminal.run(sys.executable, "-I", str(pathlib.Path(__file__).resolve()),
                               "--demo", str(result_path), cols=60, rows=15,
                               wait_ready=False)
            await terminal.get_by_text("COLOR CHECKS PASS").expect(timeout=10000)
            await terminal.keyboard.press("q")
            await terminal.wait_exit(timeout=15000)
            state = await terminal.state()
            assert state.exited == 0 and state.exit_signal is None, state
        result = json.loads(result_path.read_text(encoding="utf-8"))
        print("WINDOWS_COLOR_API_RESULT", json.dumps(result, sort_keys=True))
        print("ISSUE_20_NORMAL_COLOR_API_PASS")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        result = curses.wrapper(exercise)
        pathlib.Path(sys.argv[2]).write_text(json.dumps(result), encoding="utf-8")
    else:
        asyncio.run(verify())
