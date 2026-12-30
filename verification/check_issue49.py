"""Read-only terminal capability checks; no terminal sequences are emitted."""
import curses
import platform

def main():
    windows = platform.system() == "Windows"
    assert curses.setupterm(term="xterm") is None
    string_caps = {name: curses.tigetstr(name) for name in ("sgr0", "bold", "smul")}
    numeric_caps = {name: curses.tigetnum(name) for name in ("cols", "lines", "colors")}
    flag_caps = {name: curses.tigetflag(name) for name in ("am",)}
    assert curses.tigetstr("not_a_real_capability") is None
    assert curses.tigetnum("not_a_real_capability") == -2
    assert curses.tigetflag("not_a_real_capability") == -1
    print("string_capability_available", {key: value is not None for key, value in string_caps.items()})
    print("numeric_capabilities", numeric_caps, "boolean_capabilities", flag_caps)
    if windows:
        assert all(value is None for value in string_caps.values())
        assert all(value == -2 for value in numeric_caps.values())
        assert flag_caps == {"am": -1}
        try:
            curses.tparm(b"plain")
        except curses.error as exc:
            assert str(exc) == "tparm() returned NULL", str(exc)
        else:
            raise AssertionError("Unexpected tparm success")
    else:
        assert all(isinstance(value, bytes) and value for value in string_caps.values())
        assert all(value > 0 for value in numeric_caps.values())
        assert flag_caps == {"am": 1}
        assert curses.tparm(b"plain") == b"plain"
    print("TERMINFO_CHECK_PASS", platform.system(), platform.python_version())

if __name__ == "__main__":
    main()
