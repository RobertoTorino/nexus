# SPDX-License-Identifier: GPL-3.0-or-later
"""An error no code caught: PyQt6 would end the tool on SIGABRT, the tool shows it and goes on."""

from __future__ import annotations

from pathlib import Path

from bc250_core import applog
from bc250_core.platform import private
from nexus_release_tool import APP_ID, __main__ as entry
from PyQt6.QtWidgets import QMessageBox


def test_an_uncaught_error_is_shown_without_the_user_name(monkeypatch, capsys):
    shown = []
    monkeypatch.setattr(QMessageBox, "critical", lambda parent, title, text: shown.append((title, text)))
    error = RuntimeError(f"no {Path.home()}/Projects/x")
    entry.show_error(RuntimeError, error, None)
    assert shown == [("Nexus Release Tool", "Something went wrong in Nexus Release Tool:\n\n"
                                            "RuntimeError: no ~/Projects/x\n\n"
                                            f"The log has the details:\n{private(applog.log_file(APP_ID))}")]
    assert str(Path.home()) not in shown[0][1]
    assert "RuntimeError" in capsys.readouterr().err                # the terminal that started it has it too


def test_an_error_while_the_box_shows_opens_no_second_box(monkeypatch):
    shown = []

    def box(parent, title, text):
        shown.append(text)
        if len(shown) == 1:
            entry.show_error(ValueError, ValueError("second"), None)       # as a timer's slot would, under the box

    monkeypatch.setattr(QMessageBox, "critical", box)
    entry.show_error(ValueError, ValueError("first"), None)
    assert len(shown) == 1 and "first" in shown[0]
    entry.show_error(ValueError, ValueError("third"), None)                # the box is closed: the next one shows
    assert len(shown) == 2 and "third" in shown[1]
