"""Real-terminal regression check for Python 3.14 assume_default_colors."""
import curses

def rejects(fn, *args):
    try:
        fn(*args)
    except curses.error:
        return True
    return False

def check(stdscr):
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
    assert not bg_rejected and not fg_rejected
    assert curses.pair_content(2)[0] == curses.COLOR_RED
    assert curses.pair_content(3)[1] == curses.COLOR_BLUE
    assert rejects(curses.assume_default_colors, 0, -2)
    assert curses.pair_content(0) == (curses.COLOR_GREEN, curses.COLOR_BLUE)
    assert rejects(curses.init_pair, 0, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.assume_default_colors(-1, -1)
    curses.init_pair(2, -1, -1)
    curses.use_default_colors()
    curses.init_pair(2, -1, -1)
    stdscr.addstr(0, 0, "Default color test", curses.color_pair(1))
    stdscr.refresh()
    return "PATCHED_DEFAULT_COLOR_API_PASS"

if __name__ == "__main__":
    print(curses.wrapper(check), flush=True)
