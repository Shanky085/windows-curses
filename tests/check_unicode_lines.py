"""Regression check for windows-curses issue #22 (BMP Unicode lines).

Run in a Windows console with windows-curses installed:
    python tests/check_unicode_lines.py

Add --hold to display the glyphs until q is pressed. No third-party
test framework is required. The exit status is 1 if a comparison fails.
"""

import argparse
import curses
import sys


GLYPHS = (0x2593, 0x03A9, 0x00E9)


def read_line(screen, direction, value, explicit):
    """Draw three cells and read their character and attribute bits."""
    screen.erase()
    y, x = 2, 3
    line = getattr(screen, direction)
    if explicit:
        line(y, x, value, 3, curses.A_REVERSE)
    else:
        screen.move(y, x)
        line(value, 3, curses.A_REVERSE)
    cells = []
    for offset in range(3):
        row = y + (offset if direction == "vline" else 0)
        col = x + (offset if direction == "hline" else 0)
        cell = screen.inch(row, col)
        cells.append((cell & curses.A_CHARTEXT,
                      bool(cell & curses.A_REVERSE)))
    return cells


def check(screen, hold):
    if screen.getmaxyx()[0] < 24 or screen.getmaxyx()[1] < 40:
        raise RuntimeError("Use a terminal at least 40 columns by 24 rows")

    original = screen.encoding
    encodings = (original, "utf-8", "ascii")
    failures = []
    control_failures = []
    unicode_checks = 0
    control_checks = 0

    try:
        for encoding in encodings:
            screen.encoding = encoding
            for direction in ("hline", "vline"):
                for explicit in (False, True):
                    for codepoint in GLYPHS:
                        unicode_checks += 1
                        key = f"{encoding}/{direction}/{explicit}/U+{codepoint:04X}"
                        try:
                            expected = read_line(screen, direction, codepoint, explicit)
                            actual = read_line(screen, direction, chr(codepoint), explicit)
                            if actual != expected or not all(attr for _, attr in expected):
                                failures.append((key, expected, actual))
                        except Exception as exc:
                            failures.append((key, type(exc).__name__, str(exc)))
                    expected = read_line(screen, direction, ord("x"), explicit)
                    for value in ("x", b"x"):
                        control_checks += 1
                        actual = read_line(screen, direction, value, explicit)
                        if actual != expected or not all(attr for _, attr in expected):
                            control_failures.append((encoding, direction, explicit, repr(value)))
        if hold:
            # The integer-oracle readback can be locale-dependent. Keep a
            # separate visible sample for independent terminal inspection.
            screen.erase()
            for index, encoding in enumerate(encodings):
                screen.encoding = encoding
                base = 1 + index * 7
                screen.addstr(base, 1, f"H{index}:")
                screen.addstr(base + 2, 1, f"V{index}:")
                for col, codepoint in enumerate(GLYPHS):
                    x = 8 + col * 10
                    for direction, y in (("hline", base), ("vline", base + 2)):
                        try:
                            getattr(screen, direction)(y, x, chr(codepoint), 3,
                                                       curses.A_REVERSE)
                        except (OverflowError, ValueError, UnicodeError, curses.error):
                            # A failed draw is already counted by the readback
                            # comparison; leave its sample blank.
                            pass
            screen.encoding = original
            screen.addstr(22, 1, f"READY_CAPTURE {len(failures)} {len(control_failures)}")
            screen.refresh()
            screen.timeout(15000)
            for _ in range(8):
                if screen.get_wch() == "q":
                    break
            else:
                raise RuntimeError("Quit key not received")
    finally:
        screen.encoding = original

    return unicode_checks, failures, control_checks, control_failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hold", action="store_true", help="show sample lines; press q to quit")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.exit(2, "This regression check is for windows-curses on Windows.\n")
    unicode_checks, failures, control_checks, control_failures = curses.wrapper(check, args.hold)
    print(f"Unicode cases: {unicode_checks}; mismatches: {len(failures)}")
    print(f"ASCII controls: {control_checks}; mismatches: {len(control_failures)}")
    for failure in failures + control_failures:
        print(failure)
    return int(bool(failures or control_failures))


if __name__ == "__main__":
    raise SystemExit(main())
