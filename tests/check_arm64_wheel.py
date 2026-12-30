"""Verify the installed Windows ARM64 wheel uses genuine native extensions."""
import importlib.metadata
import pathlib
import struct
import sysconfig
import curses
import curses.panel
import _curses
import _curses_panel

assert sysconfig.get_platform() == "win-arm64"
print("Installed windows-curses", importlib.metadata.version("windows-curses"))
for module in (_curses, _curses_panel):
    data = pathlib.Path(module.__file__).read_bytes()
    assert data[:2] == b"MZ"
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[pe_offset:pe_offset + 4] == b"PE\0\0"
    assert struct.unpack_from("<H", data, pe_offset + 4)[0] == 0xAA64
    print(f"ARM64 PE loaded: {module.__name__}")
assert callable(curses.initscr)
assert callable(curses.panel.new_panel)
assert callable(curses.window.get_wch)
print("NATIVE_ARM64_WHEEL_IMPORT_PASS")
