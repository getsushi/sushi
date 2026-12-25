"""The few places where Windows, macOS and Linux need different behaviour."""
from __future__ import annotations

import shlex
import shutil
import subprocess
import sys

#: Whether Sushi draws its own window frame. Only Windows: it is the one place
#: the resize edges and rounded corners are put back (see MainWindow). Elsewhere
#: a frameless window cannot be resized, loses the Mac's traffic lights and
#: full screen, and fights Linux window managers, so the system frame stays.
CUSTOM_CHROME = sys.platform == "win32"

#: Linux terminals, and how each is told what to run.
_LINUX_TERMINALS = (
    ("x-terminal-emulator", ["-e"]),
    ("gnome-terminal", ["--"]),
    ("kgx", ["--"]),                  # GNOME Console
    ("ptyxis", ["--"]),
    ("konsole", ["-e"]),
    ("xfce4-terminal", ["-x"]),
    ("mate-terminal", ["-x"]),
    ("kitty", []),
    ("alacritty", ["-e"]),
    ("xterm", ["-e"]),
)


def terminal_command(cmd: str) -> list[str] | None:
    """The argv that opens a visible terminal running ``cmd`` and leaves it
    open, or None where no terminal program can be found."""
    if sys.platform == "win32":
        return ["cmd", "/c", "start", "Sushi sign-in", "cmd", "/k", cmd]
    if sys.platform == "darwin":
        quoted = cmd.replace("\\", "\\\\").replace('"', '\\"')
        return ["osascript",
                "-e", f'tell application "Terminal" to do script "{quoted}"',
                "-e", 'tell application "Terminal" to activate']
    for name, flag in _LINUX_TERMINALS:
        if shutil.which(name):
            keep_open = f"sh -c {shlex.quote(cmd)}; exec bash"
            return [name, *flag, "bash", "-c", keep_open]
    return None


def open_terminal(cmd: str) -> None:
    argv = terminal_command(cmd)
    if argv is None:
        raise RuntimeError("no terminal program was found")
    subprocess.Popen(argv)


def shortcut_text(keys: str) -> str:
    """"Ctrl+B" as this system writes it: ⌘B on a Mac, where Qt maps it."""
    from PyQt6.QtGui import QKeySequence

    return QKeySequence(keys).toString(QKeySequence.SequenceFormat.NativeText)
