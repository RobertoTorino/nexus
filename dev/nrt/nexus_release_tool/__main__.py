# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_release_tool (run.sh starts it with the checkout's dev venv)."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from bc250_core import __version__ as CORE_VERSION, applog, instance
from bc250_core.app import create_app, exec_app
from bc250_core.platform import data_home, private
from bc250_core.settings import open_settings
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QMessageBox

from . import APP_ID, APP_NAME, INFO, ROOT, __version__
from .style import NEXUS

# Windows names a notification's source after the process's app ID: without one it is Python's (owner, 28-10-2026).
# The ID is registered for the current user with the name and icon notifications show (HKCU, no administrator);
# install.ps1 --uninstall removes it.
WINDOWS_APP_ID = "Nexus.NexusReleaseTool"
WINDOWS_APP_KEY = rf"Software\Classes\AppUserModelId\{WINDOWS_APP_ID}"
# The app's id as Nexus Releases (dev/releases, until 30-10-2026): its settings are taken over once.
EARLIER_ID = "nexus-releases"


def windows_app_id() -> None:
    """On Windows: this process is Nexus Release Tool, for its notifications and its taskbar button. A failure only
    leaves Python's name, so it is ignored."""
    if sys.platform != "win32":
        return
    import ctypes
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, WINDOWS_APP_KEY) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
            winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, str(ROOT / "images" / f"{APP_ID}-128.png"))
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WINDOWS_APP_ID)
    except (OSError, AttributeError):
        pass


def settings_file() -> Path:
    """Where open_settings(INFO) keeps the settings: <id>/<id>.ini in ~/.config, on Windows in %APPDATA%."""
    return Path(QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, INFO.org,
                          INFO.settings_name).fileName())


def take_earlier_settings(new: Path) -> bool:
    """The settings of Nexus Releases, the app's earlier name, become this app's when it has none yet: the file
    moves to *new* and the earlier folder goes. True when they were taken over."""
    old = new.parent.parent / EARLIER_ID / f"{EARLIER_ID}.ini"
    if new.exists() or not old.is_file():
        return False
    new.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(old, new)
    shutil.rmtree(old.parent, ignore_errors=True)
    return True


_showing = False        # one box at a time: a timer that keeps failing would stack them


def show_error(kind, value, tb) -> None:
    """An error no code caught: on stderr and in a box, and the tool goes on. The box names the error only; the log
    has where it happened."""
    global _showing
    sys.__excepthook__(kind, value, tb)
    if _showing:
        return
    _showing = True
    try:
        QMessageBox.critical(None, APP_NAME, f"Something went wrong in {APP_NAME}:\n\n"
                                             f"{kind.__name__}: {private(str(value))}\n\n"
                                             f"The log has the details:\n{private(applog.log_file(APP_ID))}")
    finally:
        _showing = False


def main() -> int:
    parser = argparse.ArgumentParser(prog="nexus_release_tool", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    windows_app_id()                                # before the first window: Windows reads it then
    take_earlier_settings(settings_file())          # before open_settings() reads them
    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    # PyQt6 ends the whole app on SIGABRT when a slot raises and Python's own hook is in place. The tool may be
    # mid-release: the log takes the error, the box shows it, and the window stays.
    sys.excepthook = show_error
    applog.setup(APP_ID, private=True)                     # the user's folders as ~: no user name in the log
    if instance.already_running(INFO.app_id):       # a double-click on the Desktop icon starts it twice
        return 0
    # With the menu entry of install.sh, the desktop file name gives the window its icon in the task bar. Without
    # it, no name: Qt would try to register it with the desktop portal, which only logs "App info not found".
    if not (data_home() / "applications" / f"{APP_ID}.desktop").is_file():
        app.setDesktopFileName("")
    from .main_window import ReleaseWindow
    window = ReleaseWindow(settings=open_settings(INFO))
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
