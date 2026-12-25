"""What differs between Windows, macOS and Linux.

The system is faked where needed, so all three are checked wherever this runs.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from sushi import osinfo, setup_agent          # noqa: E402


class _As:
    """Pretend to be another system, with the named programs installed."""

    def __init__(self, system: str, programs: tuple[str, ...] = ()) -> None:
        self.system, self.programs = system, programs

    def __enter__(self):
        self.was = sys.platform, osinfo.shutil.which
        sys.platform = self.system
        osinfo.shutil.which = lambda n: f"/usr/bin/{n}" if n in self.programs else None

    def __exit__(self, *exc):
        sys.platform, osinfo.shutil.which = self.was


def test_terminal_on_a_mac_keeps_quotes_intact():
    with _As("darwin"):
        argv = osinfo.terminal_command('claude auth login --note "a b"')
    assert argv[0] == "osascript"
    assert 'do script "claude auth login --note \\"a b\\""' in argv[2]


def test_terminal_on_linux_uses_each_programs_own_flag():
    for name, flag in (("gnome-terminal", "--"), ("konsole", "-e"),
                       ("xfce4-terminal", "-x")):
        with _As("linux", (name,)):
            argv = osinfo.terminal_command("codex login")
        assert argv[:3] == [name, flag, "bash"]
        assert argv[-1] == "sh -c 'codex login'; exec bash"


def test_no_terminal_is_said_rather_than_ignored():
    with _As("linux"):
        assert osinfo.terminal_command("codex login") is None
        try:
            osinfo.open_terminal("codex login")
        except RuntimeError:
            return
    raise AssertionError("opening a terminal failed silently")


def test_the_newest_node_is_searched_first():
    order = sorted([Path("/h/.nvm/versions/node/v9.0.0/bin"),
                    Path("/h/.nvm/versions/node/v22.1.0/bin")],
                   key=setup_agent._version, reverse=True)
    assert order[0].parent.name == "v22.1.0"


def test_the_window_frame_follows_the_system():
    home = tempfile.mkdtemp(prefix="sushi-platform-")
    keys = ("LOCALAPPDATA", "XDG_DATA_HOME", "HOME", "USERPROFILE")
    was = {k: os.environ.get(k) for k in keys}
    os.environ.update({k: home for k in keys})
    os.environ["SUSHI_NO_AUTOSCAN"] = "1"
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication

        from sushi import logos
        from sushi.ui.main_window import MainWindow

        logos.fetch = lambda *a, **k: None
        app = QApplication.instance() or QApplication([])
        for custom in (True, False):
            osinfo.CUSTOM_CHROME = custom
            window = MainWindow()
            frameless = bool(window.windowFlags() & Qt.WindowType.FramelessWindowHint)
            assert frameless is custom
            assert window.win_btns.isHidden() is not custom
            window.close()
        app.processEvents()
    finally:
        osinfo.CUSTOM_CHROME = sys.platform == "win32"
        for k, v in was.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


if __name__ == "__main__":
    for _name, _test in list(globals().items()):
        if _name.startswith("test_"):
            _test()
    print("ok: platform differences")
