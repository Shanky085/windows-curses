"""Smoke-test an installed windows-curses wheel on a native ARM64 interpreter."""
import importlib.metadata
import pathlib
import struct
import sysconfig
import curses
import curses.panel
import _curses
import _curses_panel

assert sysconfig.get_platform() == "win-arm64"
assert importlib.metadata.version("windows-curses") == "2.4.2"
for module in (_curses, _curses_panel):
    data = pathlib.Path(module.__file__).read_bytes()
    assert data[:2] == b"MZ"
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[pe_offset:pe_offset+4] == b"PE\0\0"
    assert struct.unpack_from("<H", data, pe_offset+4)[0] == 0xAA64
    print(f"ARM64 PE loaded: {module.__name__} ({module.__file__})")
assert callable(curses.initscr)
assert callable(curses.panel.new_panel)
assert callable(curses.window.get_wch)
assert isinstance(curses.KEY_RESIZE, int)
print("NATIVE_ARM64_WHEEL_IMPORT_PASS")
