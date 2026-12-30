"""Smoke test for the curses tab-size API, on a real terminal."""
import curses


def check(stdscr):
    original = curses.get_tabsize()
    try:
        for size in (1, 4, 8, 12):
            curses.set_tabsize(size)
            assert curses.get_tabsize() == size
        for invalid in (0, -1):
            try:
                curses.set_tabsize(invalid)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid tab size accepted")
            assert curses.get_tabsize() == 12
        curses.set_tabsize(4)
        stdscr.move(0, 0)
        stdscr.addstr("a\tb")
        assert stdscr.instr(0, 0, 5) == b"a   b"
    finally:
        curses.set_tabsize(original)


if __name__ == "__main__":
    curses.wrapper(check)
    print("TABSIZE_TEST_PASS")
