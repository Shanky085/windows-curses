"""Test runtime imports and static types independently on Windows."""
import curses
import curses.panel
import json
import pathlib
import subprocess
import sys
import tempfile

assert sys.platform == "win32"
for name in ("initscr", "wrapper", "newwin", "KEY_UP", "A_BOLD",
             "start_color", "init_pair", "color_pair", "has_colors"):
    assert hasattr(curses, name), name
assert hasattr(curses.panel, "new_panel")
print("WINDOWS_RUNTIME_COMMON_API_PASS", sys.version.split()[0], flush=True)

samples = {
    "valid": """import curses
import curses.panel

def demo(screen: curses.window) -> None:
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    key: int = curses.KEY_UP
    style: int = curses.color_pair(1) | curses.A_BOLD
    screen.addstr(0, 0, str(key), style)
    height, width = screen.getmaxyx()
    window = curses.newwin(height, width)
    panel = curses.panel.new_panel(window)
    panel.hide()

def main() -> None:
    curses.wrapper(demo)
""",
    "invalid": """import curses

curses.not_a_real_member()
curses.newwin("bad", 20)
""",
    "optional": """import curses

tabs: int = curses.get_tabsize()
delay: int = curses.get_escdelay()
""",
}

with tempfile.TemporaryDirectory() as temporary:
    root = pathlib.Path(temporary)
    for kind, sample in samples.items():
        path = root / (kind + ".py")
        path.write_text(sample, encoding="utf-8")
        result = subprocess.run(
            ["node", sys.argv[1], "--outputjson", "--pythonplatform", "Windows",
             "--pythonversion", "%s.%s" % sys.version_info[:2],
             "--pythonpath", sys.executable, str(path)],
            cwd=str(root), capture_output=True, text=True, timeout=120,
        )
        print(kind, result.stdout, result.stderr, flush=True)
        data = json.loads(result.stdout)
        errors = [d for d in data["generalDiagnostics"] if d["severity"] == "error"]
        if kind == "valid":
            assert result.returncode == 0 and not errors, errors
        elif kind == "invalid":
            assert result.returncode == 1 and len(errors) == 2, errors
            assert any("not_a_real_member" in d["message"] for d in errors), errors
            assert any("newwin" in d["message"] or "str" in d["message"] for d in errors), errors
        else:
            print("OPTIONAL_STUB_DIAGNOSTICS", len(errors),
                  "get_tabsize_available", hasattr(curses, "get_tabsize"),
                  "get_escdelay_available", hasattr(curses, "get_escdelay"),
                  flush=True)
print("ISSUE_12_TYPE_CHECKING_PASS")
