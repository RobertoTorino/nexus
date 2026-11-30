# SPDX-License-Identifier: GPL-3.0-or-later
"""bc250_core from the checkout, as run.sh puts it on the path, and the app's package."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The catalogs the tests read: the BC250 Bazzite Suite's as they were when the suite left Nexus for a repository of
# its own (14-11-2026), with its catalog and its apps' upstreams; Nexus Deps here has no suite catalog of its own.
CATALOG = Path(__file__).resolve().parent / "fixtures" / "catalog.toml"
UPSTREAMS = Path(__file__).resolve().parent / "fixtures" / "upstreams.json"
APP = Path(__file__).resolve().parents[1]
CORE = APP.parents[1] / "core"
for path in (CORE, APP):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """The application with Nexus's theme, as create_app() sets it for this app."""
    from bc250_core import widgets
    from bc250_core.nexus import NEXUS
    from PyQt6.QtWidgets import QApplication
    widgets.set_theme(NEXUS)
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def settings_in_a_temp_folder(tmp_path):
    """The .ini settings in a temp folder: no test reads the user's own."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "config"))


@pytest.fixture(autouse=True)
def home_in_a_temp_folder(tmp_path, monkeypatch):
    """No test looks in the user's own home folder: an XDM unpacked there would add a card and a request."""
    monkeypatch.setenv("HOME", str(tmp_path / "home-of-the-test"))


@pytest.fixture(autouse=True)
def no_github_sign_in(monkeypatch):
    """No test asks gh for the machine's token: a request is unsigned unless the test gives one."""
    from nexus_deps import upstreams
    monkeypatch.setattr(upstreams, "_token", "")


@pytest.fixture(autouse=True)
def no_tooltip_left():
    """The rounded tooltip lets go of the app after each test (create_app() is not called here)."""
    yield
    from bc250_core.widgets import RoundedToolTip
    RoundedToolTip.uninstall()
