"""The Anodised look: the shop's own typeface, one instrument panel, figures on one sheet."""

from __future__ import annotations


def test_the_interface_typeface_ships_with_the_program():
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from profileos.ui.theme import UI_FONTS, load_fonts

    QApplication.instance() or QApplication([])
    load_fonts()
    assert UI_FONTS[0] == "IBM Plex Sans Hebrew"
    assert "IBM Plex Sans Hebrew" in QFontDatabase.families()


def test_both_themes_build_and_name_the_new_parts():
    from profileos.ui.theme import DARK, LIGHT, stylesheet

    for palette in (LIGHT, DARK):
        sheet = stylesheet(palette)
        for part in ("QFrame#Instrument", "QWidget#StatStrip", "QPushButton#Danger"):
            assert part in sheet
    assert LIGHT.accent == "#17786C"          # the glass edge, not a stock blue


def test_figures_are_one_strip_and_the_home_opens_on_the_instrument():
    from PySide6.QtWidgets import QApplication, QFrame

    from profileos.ui.main_window import MainWindow
    from profileos.ui.theme import LIGHT
    from profileos.ui.widgets import StatRow

    QApplication.instance() or QApplication([])
    row = StatRow([("a", "א"), ("b", "ב")])
    assert row.objectName() == "StatStrip"
    assert row.tiles["b"].property("last") is True and row.tiles["a"].property("last") is False
    window = MainWindow(LIGHT)
    home = window.pages[0]
    panels = [frame for frame in home.findChildren(QFrame) if frame.objectName() == "Instrument"]
    assert len(panels) == 1
    home.refresh()
    assert home.hello.text() and home.business.tiles["backlog"].property("lead") is True
    window.close()
