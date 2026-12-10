"""Desktop UI tests.

The UI is driven headlessly (``QT_QPA_PLATFORM=offscreen``) so the whole
workflow is exercised in CI: a real window is built, each page is operated
through its own controls, and the resulting session state is asserted. This
catches the failures unit tests cannot — a page that raises on load, a signal
wired to nothing, a view that crashes when handed real engine output.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from profileos.mes import Stage  # noqa: E402
from profileos.ui.main_window import MainWindow  # noqa: E402
from profileos.ui.theme import DARK, LIGHT, stylesheet  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[1] / "profileos" / "data" / "samples"


@pytest.fixture(scope="module")
def qt_app():
    application = QApplication.instance() or QApplication([])
    yield application


@pytest.fixture
def window(qt_app):
    win = MainWindow(DARK)
    win.resize(1400, 900)
    yield win
    # close() only hides it. A window left alive is still restyled every time
    # any other window applies a palette, so leaking one per test makes each
    # test slower than the last.
    win.close()
    win.deleteLater()
    QCoreApplication.processEvents()


def pump(times: int = 4) -> None:
    for _ in range(times):
        QCoreApplication.processEvents()


class TestTheme:
    @pytest.mark.parametrize("palette", [DARK, LIGHT])
    def test_stylesheet_builds(self, palette):
        sheet = stylesheet(palette)
        assert "QWidget" in sheet and palette.accent in sheet

    def test_labels_are_transparent(self):
        """Labels must not paint the canvas colour over their card."""
        assert "QLabel, QCheckBox, QRadioButton { background: transparent; }" in stylesheet(DARK)

    def test_palettes_define_every_colour(self):
        for palette in (DARK, LIGHT):
            for name, value in vars(palette).items():
                if name == "mode":
                    continue
                assert isinstance(value, str) and value.startswith("#"), name


class TestWindow:
    def test_all_pages_are_present(self, window):
        assert [p.title for p in window.pages] == [
            "Home", "Reports", "Projects", "Profile", "Survey", "Element",
            "3D view", "Drawings",
            "Nesting", "Glass", "Machining", "Quotation", "Accounts",
            "Collection", "Shop floor", "Delivery", "Service", "Plumbing",
            "Catalogue", "System",
        ]

    def test_every_page_is_reachable_from_the_sidebar(self, window):
        """A page nothing navigates to may as well not exist."""
        from profileos.ui.main_window import NAV_SECTIONS

        reachable = sorted(index for _, indices in NAV_SECTIONS for index in indices)
        assert reachable == list(range(len(window.pages)))

    def test_navigation_switches_pages(self, window):
        for index in range(len(window.pages)):
            window.go_to(index)
            assert window.stack.currentIndex() == index

    def test_theme_toggle(self, window):
        assert window.colours.mode.value == "dark"
        window.toggle_theme()
        assert window.colours.mode.value == "light"
        window.toggle_theme()
        assert window.colours.mode.value == "dark"

    def test_every_page_renders(self, window):
        """Grabbing each page catches paint-time crashes in the custom views."""
        for index in range(len(window.pages)):
            window.go_to(index)
            pump()
            assert not window.grab().isNull()


class TestWorkflow:
    """Drive the full workflow through the interface, as a user would."""

    def test_profile_page_analyses_the_sample(self, window):
        window.go_to_page("Profile")
        window.page("Profile").load_sample()
        pump()
        assert window.session.section_properties is not None
        assert window.session.section_properties.area == pytest.approx(1719.2, abs=1.0)
        assert window.page("Profile").properties.rowCount() > 10

    def test_wind_check_populates(self, window):
        window.page("Profile").load_sample()
        window.page("Profile").span.setValue(2000.0)
        window.page("Profile").run_check()
        pump()
        assert window.page("Profile").checks.rowCount() >= 3
        assert "המפתח המרבי" in window.page("Profile").max_span.text()

    def test_element_page_builds(self, window):
        window.go_to_page("Element")
        page = window.page("Element")
        page.width.setValue(2400.0)
        page.height.setValue(1800.0)
        page.columns.setValue(3)
        page.build_element()
        pump()
        assert len(window.session.builds) == 1
        assert page.cuts.rowCount() > 0
        assert page.panes.rowCount() == 3

    def test_nesting_page_optimises(self, window):
        window.page("Element").build_element()
        window.go_to_page("Nesting")
        window.page("Nesting").run()
        pump()
        report = window.session.nesting_report
        assert report is not None and report.total_bars > 0
        assert window.page("Nesting").summary.rowCount() > 0

    def test_nesting_without_elements_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Nesting")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        window.session.clear_builds()
        window.go_to_page("Nesting")
        window.page("Nesting").run()
        assert recorded and "לא תוכננו פתחים" in recorded[0]

    def test_machining_page_posts(self, window):
        window.go_to_page("Machining")
        page = window.page("Machining")
        page.post()
        pump()
        assert window.session.post_results
        assert page.code.toPlainText().strip()
        assert "הפרעות" in page.clamp_status.text()

    def test_machining_defaults_to_a_machining_centre(self, window):
        assert window.page("Machining").driver.currentData() == "elumatec.ncx"

    @pytest.mark.parametrize("driver_key", ["elumatec.ncx", "kaban.kbn", "iso.gcode", "fom.cam"])
    def test_every_driver_posts_from_the_ui(self, window, driver_key):
        page = window.page("Machining")
        index = page.driver.findData(driver_key)
        assert index >= 0
        page.driver.setCurrentIndex(index)
        page.post()
        pump()
        assert page.code.toPlainText().strip()

    def test_quote_page_prices(self, window):
        window.page("Element").build_element()
        window.go_to_page("Quotation")
        page = window.page("Quotation")
        page.start_draft()
        pump()
        quote = window.session.quote
        assert quote is not None and quote.net_price > quote.total_cost
        assert page.waterfall.rowCount() > 5
        assert page.lines.rowCount() >= 1

    def test_quote_page_edits_survive_a_reprice(self, window):
        """The point of the editor: a pinned line outlives a what-if swap."""
        window.page("Element").build_element()
        window.go_to_page("Quotation")
        page = window.page("Quotation")
        page.start_draft()
        pump()
        code = page.lines.item(0, 0).text()
        page.draft.set_line_price(code, 9999.0, by="test")
        page.refresh_draft()
        page.margin.setValue(30.0)  # triggers apply_spec -> recompute
        pump()
        prices = [page.lines.item(0, 3).text()]
        assert "9,999.00" in prices[0]
        assert page.draft.totals()["net"] >= 9999.0

    def test_shop_floor_releases_and_scans(self, window):
        window.page("Element").build_element()
        window.go_to_page("Shop floor")
        page = window.page("Shop floor")
        page.release()
        pump()

        order = window.session.work_order
        assert order is not None and len(order) > 0

        page.item.setCurrentIndex(0)
        page.stage.setCurrentIndex(page.stage.findData("cut"))
        page.scan()
        pump()
        assert order.items[0].stage is Stage.CUT
        assert page.scan_result.text()

    def test_invalid_scan_shows_the_reason(self, window):
        window.page("Element").build_element()
        window.go_to_page("Shop floor")
        page = window.page("Shop floor")
        page.release()
        page.item.setCurrentIndex(0)
        page.stage.setCurrentIndex(page.stage.findData("shipped"))
        page.scan()
        pump()
        assert "אי אפשר לעבור" in page.scan_result.text()

    def test_status_bar_summarises_the_session(self, window):
        window.page("Profile").load_sample()
        window.page("Element").build_element()
        pump()
        assert "פתחים" in window.session.describe()


class TestSessionInvalidation:
    def test_adding_an_element_invalidates_the_nesting(self, window):
        window.go_to_page("Element")
        window.page("Element").build_element()
        window.go_to_page("Nesting")
        window.page("Nesting").run()
        assert window.session.nesting_report is not None

        # A new element changes the cut list, so the old plan must not linger.
        window.go_to_page("Element")
        window.page("Element").name.setCurrentText("W-99")
        window.page("Element").build_element()
        assert window.session.nesting_report is None

    def test_rebuilding_the_same_element_replaces_it(self, window):
        page = window.page("Element")
        page.name.setCurrentText("W-01")
        page.build_element()
        first = window.session.builds[0].opening.element_id
        count = len(window.session.builds)

        # The same name is the same opening: rebuilt with another glass, it
        # replaces the first rather than doubling the price.
        page.glass.setCurrentIndex(0)
        page.build_element()
        assert len(window.session.builds) == count
        assert window.session.builds[-1].opening.element_id == first
        assert window.session.builds[-1].opening.glass_spec_id == page.glass.itemData(0)

        # Another name is another opening.
        page.name.setCurrentText("W-02")
        page.build_element()
        assert len(window.session.builds) == count + 1


class TestGlassPage:
    """The 2D nester, driven through its own controls."""

    def _page(self, window):
        return {p.title: p for p in window.pages}["Glass"]

    def test_nests_the_projects_glass(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        window.go_to_page(page.title)
        page.run()
        pump()

        report = window.session.glass_report
        assert report is not None
        assert report.sheet_count > 0
        assert report.yield_pct > 0
        assert page.summary.rowCount() == len(report.results)
        # Nothing unverifiable may reach the operator.
        assert report.warnings == []

    def test_every_shipped_layout_is_cuttable(self, window):
        from profileos.nesting import verify_guillotine

        window.page("Element").build_element()
        page = self._page(window)
        page.run()
        pump()
        for result in window.session.glass_report.results.values():
            for layout in result.layouts:
                assert verify_guillotine(layout, result.spec) == []

    def test_the_stage_limit_is_honoured(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        page.stages.setCurrentText("2")
        page.run()
        pump()
        for result in window.session.glass_report.results.values():
            assert all(layout.stages_used <= 2 for layout in result.layouts)

    def test_bad_stock_input_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        window.page("Element").build_element()
        page.stock.setCurrentText("not-a-size")
        page.run()
        assert recorded and "רוחב×גובה" in recorded[0]

    def test_nesting_without_elements_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        window.session.clear_builds()
        page.run()
        assert recorded and "לא תוכננו פתחים" in recorded[0]

    def test_adding_an_element_invalidates_the_glass_plan(self, window):
        window.page("Element").build_element()
        self._page(window).run()
        pump()
        assert window.session.glass_report is not None
        window.page("Element").width.setValue(3000.0)
        window.page("Element").build_element()
        assert window.session.glass_report is None

    def test_the_view_survives_being_painted(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        window.go_to_page(page.title)
        page.run()
        pump()
        assert not page.view.grab().isNull()

    def test_maps_are_exported_for_every_sheet(self, window, tmp_path, monkeypatch):
        from PySide6.QtWidgets import QFileDialog

        window.page("Element").build_element()
        page = self._page(window)
        page.run()
        pump()
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(tmp_path)),
        )
        page.export_maps()
        written = sorted(tmp_path.glob("*.svg"))
        assert len(written) == window.session.glass_report.sheet_count
        assert written[0].read_text(encoding="utf-8").startswith("<svg")


class TestCataloguePage:
    def _page(self, window):
        return {p.title: p for p in window.pages}["Catalogue"]

    @pytest.fixture
    def sources(self, tmp_path):
        table = tmp_path / "supplier.csv"
        table.write_text(
            "code;description;kg/m;A;Ix;Iy;b;h\n"
            "mullion_mb70;Mullion 70/100;4,642;17,192;122,518;95,975;70,0;100,0\n"
            "glazing_bead;Glazing bead;0,412;1,525;0,735;0,255;18,0;22,0\n",
            encoding="utf-8",
        )
        return SAMPLES, table

    def test_ingests_and_separates_verified_from_conflicting(self, window, sources):
        drawings, table = sources
        page = self._page(window)
        window.go_to_page(page.title)
        page._drawings = drawings
        page._table = table
        page.series.setCurrentText("MB-70")
        page.run()
        pump()

        report = window.session.catalogue_report
        assert report is not None
        statuses = {entry.profile_id: entry.status for entry in report.entries}
        assert statuses["mullion_mb70"] == "verified"
        # The table's Ix for the bead is wrong on purpose.
        assert statuses["glazing_bead"] == "conflict"
        assert page.entries.rowCount() == len(report.entries)

    def test_selecting_a_row_explains_the_conflict(self, window, sources):
        drawings, table = sources
        page = self._page(window)
        page._drawings, page._table = drawings, table
        page.run()
        pump()
        index = [e.profile_id for e in window.session.catalogue_report.entries].index(
            "glazing_bead"
        )
        page.entries.selectRow(index)
        pump()
        detail = page.detail.toPlainText()
        assert "סתירה" in detail
        assert "ixx" in detail

    def test_ingesting_nothing_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page._drawings = None
        page._table = None
        page.run()
        assert recorded

    def test_conflicting_profiles_are_withheld_from_the_saved_library(
        self, window, sources, tmp_path, monkeypatch
    ):
        from PySide6.QtWidgets import QFileDialog

        drawings, table = sources
        page = self._page(window)
        page._drawings, page._table = drawings, table
        page.run()
        pump()

        target = tmp_path / "library.json"
        monkeypatch.setattr(
            QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(target), "")),
        )
        page.export_plugin()
        payload = json.loads(target.read_text(encoding="utf-8"))
        assert "glazing_bead" in payload["excluded_for_conflict"]
        assert "mullion_mb70" in {p["profile_id"] for p in payload["profiles"]}


class TestSystemPage:
    def _page(self, window):
        return {p.title: p for p in window.pages}["System"]

    def test_the_comparison_claims_only_what_exists(self, window):
        from profileos import compare

        # The page renders the matrix, so a stale claim would be shown to a
        # customer. Catching it here keeps that from being the first sign.
        assert compare.verify_claims() == {}
        page = self._page(window)
        window.go_to_page(page.title)
        # The tab is filled the first time it is opened, so opening it is what
        # exercises the rendering path a customer would see.
        page.tabs.setCurrentIndex(page._compare_index)
        pump()
        assert page._compare_built
        assert not window.grab().isNull()

    def test_the_comparison_is_not_built_until_it_is_opened(self, window):
        """Verifying the claims imports every engine; the window must not wait."""
        assert self._page(window)._compare_built is False

    def test_checking_without_a_key_is_refused_with_a_reason(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page._update_key = None
        page.check_updates()
        assert recorded and "המפתח הציבורי" in recorded[0]

    def test_applying_without_checking_is_refused(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page._update_plan = None
        page.apply_updates()
        assert recorded and "בדוק עדכונים" in recorded[0]

    def test_a_signed_update_is_installed_and_goes_live(self, window, tmp_path):
        """The whole point of the mechanism, end to end and in one process.

        Publish a price list, install it through the page, and ask the pricing
        engine for a price it could not have answered a moment earlier — with
        no restart in between.
        """
        from profileos.core.config import get_settings
        from profileos.core.hotreload import register_builtin_schemas
        from profileos.quoting.suppliers import find_price
        from profileos.security.keys import SigningKey
        from profileos.updates import PackageKind, build_manifest, build_package
        from profileos.updates import publish_directory

        register_builtin_schemas()
        settings = get_settings()
        settings.data_dir = tmp_path / "data"
        settings.config_dir = tmp_path / "config"
        settings.ensure_directories()

        document = json.dumps({
            "kind": "price_list",
            "id": "ui-test-supplier",
            "name": "UI test supplier",
            "currency": "ILS",
            "entries": [{"code": "UI-TEST-4301", "unit": "m", "price": 41.5}],
        }).encode("utf-8")

        key = SigningKey.generate()
        package = build_package(
            "ui.test.prices", PackageKind.PRICE_LIST, document,
            "ui_test_prices.json", key, version="1.2.0",
        )
        feed = publish_directory(
            {"ui_test_prices.json": document}, build_manifest([package], key),
            tmp_path / "feed",
        )
        public = tmp_path / "issuer.pub"
        public.write_bytes(key.public_key().to_pem())

        assert find_price("UI-TEST-4301", 1.0) is None

        page = self._page(window)
        page.update_source.setText(str(feed))
        page._update_key = public
        page.check_updates()
        pump()
        assert page.update_table.rowCount() == 1
        assert page.apply_button.isEnabled()

        page.apply_updates()
        pump()
        assert page.installed_table.rowCount() == 1

        priced = find_price("UI-TEST-4301", 1.0)
        assert priced is not None, "the update did not go live without a restart"
        supplier, total = priced
        assert supplier.name == "UI test supplier"
        assert total == pytest.approx(41.5)

    def test_changing_the_operator_reaches_the_sidebar(self, window):
        from profileos.branding import set_active_brand

        page = self._page(window)
        try:
            index = page.brand_picker.findData("dadi")
            assert index >= 0, "the Dadi operator should be selectable"
            page.brand_picker.setCurrentIndex(index)
            pump()
            assert "דאדי" in window.sidebar.logo.text()
            assert "בית אל" in page._brand_values["עיר"].text()
        finally:
            set_active_brand("profileos")

    def test_the_operator_tab_never_stacks_stale_labels(self, window):
        """Rebuilding the tab used to leave the old text painted over the new."""
        from profileos.branding import set_active_brand

        page = self._page(window)
        try:
            page.brand_picker.setCurrentIndex(page.brand_picker.findData("dadi"))
            pump()
            page.brand_picker.setCurrentIndex(page.brand_picker.findData("profileos"))
            pump()
            assert page._brand_values["עיר"].text() == "לא הוגדר"
            assert "דאדי" not in window.sidebar.logo.text()
        finally:
            set_active_brand("profileos")


class TestViewPage:
    def _page(self, window):
        return window.page("3D view")

    def test_it_models_the_designed_element(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        window.go_to_page(page.title)
        page.render_scene()
        pump()
        assert page._scene is not None
        assert page._scene.triangle_count > 0
        # Every solid must be closed and outward, or the render lights wrongly.
        for mesh in page._scene.meshes:
            assert mesh.is_closed(), mesh.name
            assert mesh.volume() > 0, mesh.name

    def test_switching_the_view_redraws_without_remodelling(self, window):
        window.page("Element").build_element()
        page = window.go_to_page("3D view")
        page.render_scene()
        pump()
        before = page._scene
        page.view.setCurrentText("elevation")
        pump()
        assert page._scene is before

    def test_rendering_without_elements_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        window.session.clear_builds()
        page.refresh()
        page.render_scene()
        assert recorded

    def test_export_writes_every_format(self, window, tmp_path, monkeypatch):
        from PySide6.QtWidgets import QFileDialog

        window.page("Element").build_element()
        page = window.go_to_page("3D view")
        page.render_scene()
        pump()
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(tmp_path)),
        )
        page.export_scene()
        suffixes = {path.suffix for path in tmp_path.iterdir()}
        assert suffixes == {".svg", ".html", ".gltf", ".glb"}


class TestAccountsPage:
    def _page(self, window):
        return window.page("Accounts")

    def test_planning_purchases_from_the_designed_elements(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        window.go_to_page(page.title)
        page.plan_purchases()
        pump()
        assert page.requirements_table.rowCount() > 0
        assert page.orders_table.rowCount() > 0

    def test_scheduling_reports_a_completion_date(self, window):
        window.page("Element").build_element()
        page = self._page(window)
        page.run_schedule()
        pump()
        assert page.schedule_table.rowCount() > 0
        assert page.load_table.rowCount() > 0

    def test_the_audit_passes_on_a_consistent_company(self, window):
        page = self._page(window)
        page.run_audit()
        pump()
        # An audit that raised would have gone through report(); the stat row
        # is only filled when it did not.
        assert page.stats is not None

    def test_the_audit_surfaces_a_disagreement(self, window, monkeypatch):
        from profileos.erp import money

        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        company = page._company()
        from datetime import date

        company.ledger.post_simple(
            "ODD", date(2026, 1, 1), "unexplained", "1300", "2100", money(500)
        )
        page.run_audit()
        assert recorded and "out by" in recorded[0]

    def test_planning_without_elements_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        page = self._page(window)
        monkeypatch.setattr(
            type(page), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        window.session.clear_builds()
        page.plan_purchases()
        assert recorded


class TestHomePage:
    def test_pipeline_marks_done_steps_and_names_the_next(self, window):
        window.page("Profile").load_sample()
        window.page("Element").build_element()
        home = window.go_to_page("Home")
        pump()
        states = [b.property("state") for b in home._step_buttons]
        assert states[0] == "done" and states[1] == "done"
        assert "active" in states
        # The first not-done step is the one the label points at.
        active = states.index("active")
        assert home.STEPS[active][1] in home.next_label.text()

    def test_empty_session_starts_at_the_first_step(self, window):
        """The first step a job needs is its openings: a profile drawing (and a
        CNC programme) are shown but never pointed at."""
        home = window.go_to_page("Home")
        pump()
        states = {title: button.property("state")
                  for button, (title, _he, _attr) in zip(home._step_buttons, home.STEPS)}
        assert states["Element"] == "active"
        assert all(state == "pending" for title, state in states.items() if title != "Element")

    def test_pipeline_step_navigates(self, window):
        home = window.go_to_page("Home")
        home._step_buttons[0].click()
        pump()
        assert window.stack.currentWidget().title == "Profile"


class TestCommandPalette:
    def test_typing_filters_to_the_matching_page(self, window):
        window.open_palette()
        palette = window._palette_dialog
        palette.search.setText("הצעת")
        labels = [
            palette.results.item(i).text()
            for i in range(palette.results.count())
        ]
        assert labels == ["הצעת מחיר"]
        palette.reject()

    def test_enter_runs_the_selected_command(self, window):
        window.open_palette()
        palette = window._palette_dialog
        palette.search.setText("תלת")
        palette._run_item(palette.results.item(0))
        pump()
        assert window.stack.currentWidget().title == "3D view"


class TestToasts:
    def test_status_raises_a_toast(self, window):
        window.page("Profile").status("נשמר")
        pump()
        toasts = getattr(window, "_toasts", [])
        assert toasts and toasts[-1].text() == "נשמר"

    def test_toasts_never_stack_beyond_two(self, window):
        for index in range(5):
            window.toast(f"הודעה {index}")
        pump()
        assert len(window._toasts) == 2
        # Above the status bar, never over it.
        lowest = max(toast.geometry().bottom() for toast in window._toasts)
        assert lowest < window.height() - window.statusBar().height()


@pytest.fixture
def job_dir(tmp_path, monkeypatch):
    """Point the job store at a temporary folder for the duration of a test."""
    from profileos.core.config import reload_settings

    monkeypatch.setenv("PROFILEOS_DATA_DIR", str(tmp_path / "data"))
    reload_settings()
    yield tmp_path / "data"
    monkeypatch.delenv("PROFILEOS_DATA_DIR", raising=False)
    reload_settings()


class TestProjectsPage:
    def test_a_new_job_becomes_the_open_one(self, window, job_dir):
        from profileos.projects import default_store

        page = window.go_to_page("Projects")
        store = default_store()
        job = store.create("וילה בבית אל")
        window.session.set_job(job)
        page.refresh()
        pump()
        assert page.jobs_table.rowCount() == 1
        assert job.job_id in page.header.subtitle.text()

    def test_saving_writes_the_designed_openings_into_the_job(self, window, job_dir):
        from profileos.projects import default_store

        window.page("Element").build_element()
        page = window.go_to_page("Projects")
        job = default_store().create("עבודה")
        window.session.set_job(job)
        page.save_current()
        pump()

        saved = default_store().load(job.job_id)
        assert saved.schedule is not None
        assert saved.opening_count == len(window.session.builds)
        assert saved.unit_count >= saved.opening_count

    def test_saving_without_an_open_job_explains_itself(self, window, job_dir, monkeypatch):
        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Projects")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page = window.go_to_page("Projects")
        window.session.job = None
        page.save_current()
        assert recorded and "אין פרויקט פתוח" in recorded[0]

    def test_opening_a_job_rebuilds_its_elements(self, window, job_dir):
        from profileos.projects import default_store

        window.page("Element").build_element()
        page = window.go_to_page("Projects")
        store = default_store()
        job = store.create("לפתיחה")
        window.session.set_job(job)
        page.save_current()

        window.session.clear_builds()
        assert not window.session.builds

        page.refresh()
        page.jobs_table.setCurrentCell(0, 0)
        page.open_job()
        pump()
        assert len(window.session.builds) == 1
        assert window.session.job.job_id == job.job_id

    def test_status_advances_only_where_the_rules_allow(self, window, job_dir, monkeypatch):
        from profileos.projects import JobStatus, default_store

        page = window.go_to_page("Projects")
        job = default_store().create("סטטוס")
        page.refresh()
        page.jobs_table.setCurrentCell(0, 0)
        pump()
        # The picker only ever offers reachable statuses.
        offered = {
            page.status_combo.itemData(i) for i in range(page.status_combo.count())
        }
        assert offered == {"quoted", "lost"}

        page.status_combo.setCurrentIndex(page.status_combo.findData("quoted"))
        page.advance_status()
        pump()
        assert default_store().load(job.job_id).status is JobStatus.QUOTED

    def test_the_selected_job_is_described_without_a_click(self, window, job_dir):
        from profileos.projects import default_store

        default_store().create("בלי קליק")
        page = window.go_to_page("Projects")
        pump()
        assert "בלי קליק" in page.job_summary.text()


class TestSessionSchedule:
    def test_the_schedule_round_trips_through_the_builder(self, window):
        window.page("Element").build_element()
        original = [b.opening.element_id for b in window.session.builds]

        schedule = window.session.to_schedule(name="בדיקה")
        window.session.clear_builds()
        problems = window.session.load_schedule(schedule)

        assert not problems
        assert [b.opening.element_id for b in window.session.builds] == original

    def test_an_opening_that_cannot_be_rebuilt_is_reported_not_fatal(self, window):
        from profileos.elements.model import ElementSchedule, Opening

        schedule = ElementSchedule(
            name="חלקי",
            openings=[
                Opening(element_id="W-01", name="W-01", width=1200, height=1400),
                Opening(element_id="W-02", name="W-02", width=1200, height=1400,
                        system_id="a-system-that-does-not-exist"),
            ],
        )
        problems = window.session.load_schedule(schedule)
        # Whatever happens to the unknown system, the good opening still builds.
        assert any(b.opening.element_id == "W-01" for b in window.session.builds)
        assert isinstance(problems, list)


def _shop_has_rates() -> None:
    """A shop that entered its estimating rates (System page) — the only
    figures a line no price list covers may be priced from."""
    from profileos.core.config import get_settings

    get_settings().estimate_rates = {"profile": 5.5, "glass_m2": 60.0, "hardware": 12.0,
                                     "gasket_m": 1.1, "labour_hour": 45.0}


class TestQuoteReachesTheJob:
    def test_issuing_a_quotation_records_it_on_the_open_job(
        self, window, job_dir, tmp_path, monkeypatch
    ):
        from PySide6.QtWidgets import QFileDialog

        from profileos.projects import JobStatus, default_store

        _shop_has_rates()
        job = default_store().create("עבודה מתומחרת")
        window.session.set_job(job)

        window.page("Element").build_element()
        page = window.go_to_page("Quotation")
        page.start_draft()
        pump()

        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *args, **kwargs: str(tmp_path)),
        )
        # Sills have no rate category: the person is told, and issues anyway.
        monkeypatch.setattr(page, "_unpriced_ok", lambda: True)
        page.save_documents()
        pump()

        saved = default_store().load(job.job_id)
        assert saved.quote_total > 0
        assert saved.status is JobStatus.QUOTED

    def test_a_won_job_is_not_dragged_back_by_reprinting(
        self, window, job_dir, tmp_path, monkeypatch
    ):
        from PySide6.QtWidgets import QFileDialog

        from profileos.projects import JobStatus, default_store

        _shop_has_rates()
        store = default_store()
        job = store.create("כבר הוזמן")
        job.advance(JobStatus.QUOTED)
        job.advance(JobStatus.WON)
        store.save(job)
        window.session.set_job(job)

        window.page("Element").build_element()
        page = window.go_to_page("Quotation")
        page.start_draft()
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *args, **kwargs: str(tmp_path)),
        )
        monkeypatch.setattr(page, "_unpriced_ok", lambda: True)
        page.save_documents()
        pump()
        assert store.load(job.job_id).status is JobStatus.WON

    def test_a_price_that_leaves_something_out_is_said_before_it_goes_out(
        self, window, job_dir, monkeypatch
    ):
        """No rate nobody entered: without the shop's rates the material and
        the labour are not in the price — and the person is told so."""
        from PySide6.QtWidgets import QMessageBox

        window.page("Element").build_element()
        page = window.go_to_page("Quotation")
        page.start_draft()
        said: list[str] = []

        def answer(box):
            said.append(box.text())
            return 0

        monkeypatch.setattr(QMessageBox, "exec", answer)
        assert page._unpriced_ok() is False           # "back to complete it" is the default
        assert "פריטי חומר אין מחיר" in said[0] and "שעות העבודה לא נכללו" in said[0]
        sheet = page.draft.internal_sheet()
        assert any("תעריף לשעת עבודה" in warning for warning in sheet["warnings"])


class TestDroppedFiles:
    def test_a_dropped_drawing_opens_on_the_profile_page(self, window, mullion_dxf):
        window.open_path(mullion_dxf)
        pump()
        assert window.stack.currentWidget().title == "Profile"
        assert window.session.section_properties is not None

    def test_a_dropped_job_file_is_filed_and_opened(self, window, job_dir, tmp_path):
        from profileos.projects import JobFile, default_store

        incoming = tmp_path / "mailed.json"
        incoming.write_text(
            JobFile(job_id="J-2026-0777", name="הגיע במייל").model_dump_json(),
            encoding="utf-8",
        )
        window.open_path(incoming)
        pump()
        assert window.session.job.job_id == "J-2026-0777"
        assert default_store().load("J-2026-0777").name == "הגיע במייל"

    def test_a_json_that_is_not_a_job_is_refused_quietly(self, window, job_dir, tmp_path):
        stray = tmp_path / "stray.json"
        stray.write_text('{"hello": "world"}', encoding="utf-8")
        window.open_path(stray)
        pump()
        assert window.session.job is None
        assert any("אינו קובץ פרויקט" in t.text() for t in window._toasts)

    def test_only_known_suffixes_are_accepted(self, window):
        assert set(window.DROP_SUFFIXES) == {".dxf", ".dwg", ".json"}


class TestPlumbingPage:
    def test_the_demand_follows_the_counts_without_a_button(self, window):
        page = window.go_to_page("Plumbing")
        page.counts["basin"].setValue(40)
        pump()
        assert "יחידות עומס" in page.demand_label.text()

    def test_designing_sizes_supply_drainage_hot_water_and_the_list(self, window):
        page = window.go_to_page("Plumbing")
        page.run_design()
        pump()
        assert page.supply_table.rowCount() == 3
        assert page.drainage_table.rowCount() == 4
        assert page._takeoff is not None and page.takeoff_table.rowCount() > 5
        assert page._hot_values["קו חוזר"].text() != "—"

    def test_an_empty_schedule_is_reported_not_crashed(self, window, monkeypatch):
        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Plumbing")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page = window.go_to_page("Plumbing")
        for box in page.counts.values():
            box.setValue(0)
        page.run_design()
        assert recorded and "כלי סניטרי" in recorded[0]

    def test_flush_valves_demand_more_than_cisterns(self, window):
        page = window.go_to_page("Plumbing")
        page.supply_kind.setCurrentIndex(page.supply_kind.findData("tank"))
        page.run_design()
        pump()
        with_tanks = page._schedule.total_demand()

        page.supply_kind.setCurrentIndex(page.supply_kind.findData("valve"))
        page.run_design()
        pump()
        assert page._schedule.total_demand() > with_tanks

    def test_the_takeoff_exports_a_readable_csv(self, window, tmp_path, monkeypatch):
        import csv

        from PySide6.QtWidgets import QFileDialog

        page = window.go_to_page("Plumbing")
        page.run_design()
        target = tmp_path / "takeoff.csv"
        monkeypatch.setattr(
            QFileDialog, "getSaveFileName",
            staticmethod(lambda *args, **kwargs: (str(target), "")),
        )
        page.export_takeoff()
        rows = list(csv.reader(target.read_text(encoding="utf-8-sig").splitlines()))
        assert rows[0] == ["סוג", "תיאור", "כמות", "יחידה", "הערה"]
        assert len(rows) > 5


class TestSystemsLibrary:
    def test_every_series_is_listed_with_what_it_may_be_used_for(self, window):
        page = window.go_to_page("Catalogue")
        pump()
        assert page.systems_table.rowCount() >= 19
        assert "סדרות" in page.systems_status.text()

    def test_classifying_a_series_records_who_decided(self, window, job_dir):
        from profileos.systems import DIRECTORY, default_decisions

        page = window.go_to_page("Catalogue")
        index = page._system_ids.index("klil-7000")
        page.systems_table.setCurrentCell(index, 0)
        page.family_combo.setCurrentIndex(page.family_combo.findData("sliding"))
        page.decided_by.setText("דאדי — קטלוג קליל")
        page.classify_system()
        pump()

        assert DIRECTORY.get("klil-7000").family.value == "sliding"
        saved = default_decisions().all()
        assert any(d.entry_id == "klil-7000" and "דאדי" in d.source for d in saved)

    def test_classifying_without_a_source_is_refused_with_a_reason(
        self, window, job_dir, monkeypatch
    ):
        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Catalogue")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page = window.go_to_page("Catalogue")
        page.systems_table.setCurrentCell(0, 0)
        page.decided_by.setText("")
        page.classify_system()
        assert recorded and "מקור" in recorded[0]

    def test_nothing_is_cuttable_until_a_catalogue_is_ingested(self, window):
        """The honest state of a fresh installation, said on the screen."""
        page = window.go_to_page("Catalogue")
        pump()
        assert "ללא נתוני היצרן" in page.systems_status.text()


class TestDensity:
    """The interface has to fit the laptop the shop already owns."""

    def test_a_small_screen_gets_a_tighter_grid(self):
        from profileos.ui.theme import DENSITIES, density_for

        assert density_for(1920, 1080) == "comfortable"
        assert density_for(1366, 768) == "compact"
        assert density_for(1280, 700) == "tight"
        assert DENSITIES["compact"]["unit"] < DENSITIES["comfortable"]["unit"]

    def test_applying_a_density_moves_every_derived_number(self):
        from profileos.ui.theme import METRICS, set_density

        try:
            set_density("compact")
            assert METRICS.space(6) < 24
            assert METRICS.row_height == 26
            assert METRICS.sidebar_width == 200
        finally:
            set_density("comfortable")
        assert METRICS.space(6) == 24

    def test_the_window_never_asks_for_more_than_the_screen_has(self, window):
        from PySide6.QtGui import QGuiApplication

        available = QGuiApplication.primaryScreen().availableGeometry()
        window._size_to_screen()
        assert window.width() <= available.width()
        assert window.height() <= available.height()
        assert window.minimumWidth() <= 900

    def test_a_narrow_window_folds_the_sidebar_to_its_icons(self, window):
        window.resize(1000, 700)
        window.apply_responsive_layout()
        pump()
        assert window.sidebar.width() < 100
        assert window.sidebar.buttons[0].label.isHidden()
        # The name is still reachable, as a tooltip.
        assert window.sidebar.buttons[0].toolTip()

        window.resize(1400, 900)
        window.apply_responsive_layout()
        pump()
        assert not window.sidebar.buttons[0].label.isHidden()


class TestFindingThings:
    """Two screens used to start blank. Now both start with a search."""

    def test_a_profile_is_chosen_from_the_library_and_loads(self, window, monkeypatch):
        from profileos.library import sample_profiles

        chosen = sample_profiles()[0]
        monkeypatch.setattr("profileos.ui.finder.find_profile", lambda parent: chosen)
        page = window.go_to_page("Profile")
        page.find_profile()
        pump()

        assert window.session.section_properties is not None
        assert window.session.section_path == chosen.path

    def test_cancelling_the_search_changes_nothing(self, window, monkeypatch):
        monkeypatch.setattr("profileos.ui.finder.find_profile", lambda parent: None)
        page = window.go_to_page("Profile")
        page.find_profile()
        pump()
        assert window.session.section_properties is None

    def test_a_picked_opening_is_built_without_typing_anything(self, window):
        from profileos.library import search_openings

        page = window.go_to_page("Element")
        page.apply_preset(search_openings("הזזה 3 כנפיים 6000/2200")[0])
        pump()

        assert window.session.builds
        build = window.session.builds[-1]
        assert (build.opening.width, build.opening.height) == (6000, 2200)
        assert build.opening.column_count == 3
        assert page.cuts.rowCount() > 0

    def test_a_series_asked_for_by_name_is_the_one_it_is_built_in(self, window):
        from profileos.library import search_openings

        page = window.go_to_page("Element")
        page.apply_preset(search_openings("הזזה 2400/1400 קליל 7300")[0])
        pump()

        assert window.session.builds[-1].opening.system_id == "klil-7300"

    def test_an_unclassified_series_is_refused_with_the_reason(self, window, monkeypatch):
        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Element")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page = window.go_to_page("Element")
        index = page.system.findData("klil-9200")
        assert index > 0
        page.system.setCurrentIndex(index)
        page.build_element()
        assert recorded and "סווג" in recorded[0]

    def test_a_preset_arrives_marked_the_way_the_shop_marks_things(self, window):
        from profileos.library import search_openings

        page = window.go_to_page("Element")
        page.apply_preset(search_openings("הזזה 2 כנפיים 2400/1400")[0])
        page.apply_preset(search_openings("דלת כניסה 1000/2100")[0])
        pump()

        marks = {build.opening.name for build in window.session.builds}
        assert marks == {"S-01", "D-01"}

    def test_the_finder_lists_and_filters(self, qt_app):
        from profileos.ui.finder import FinderDialog, _opening_rows

        dialog = FinderDialog(
            None, title="ספריית פתחים", placeholder="", fetch=_opening_rows
        )
        everything = dialog.results.count()
        assert everything > 10
        dialog.search.setText("דלת")
        pump()
        assert 0 < dialog.results.count() <= everything
        dialog.search.setText("קורקינט")
        pump()
        assert dialog.results.count() == 0
        assert "נסה" in dialog.hint.text()
        dialog.deleteLater()

    def test_the_palette_finds_an_opening_by_name(self, window):
        from profileos.ui.palette_search import CommandPalette

        palette = CommandPalette(window)
        palette._filter("פתח: חלון ממ")
        assert palette.results.count() >= 1
        item = palette.results.item(0)
        from PySide6.QtCore import Qt

        item.data(Qt.ItemDataRole.UserRole).run()
        pump()
        assert window.session.builds
        assert window.stack.currentWidget().title == "Element"
        palette.deleteLater()


class TestServiceAndCollectionScreens:
    """The two screens about what happens after the window is in the wall."""

    def test_a_call_logged_appears_on_the_board(self, window, job_dir):
        from datetime import date

        from profileos.service import ServiceCall, Symptom, default_register

        default_register().add(ServiceCall(
            job_id="J-1", customer_name="משה כהן", element_name="W-04",
            symptom=Symptom.WATER, delivered=date(2025, 1, 1),
        ))
        page = window.go_to_page("Service")
        page.refresh()
        pump()
        assert page.calls_table.rowCount() == 1
        assert "משה כהן" in page.calls_table.item(0, 1).text()

    def test_a_fault_that_recurs_is_shown_as_a_pattern(self, window, job_dir):
        from datetime import date

        from profileos.service import Cause, ServiceCall, Symptom, default_register

        register = default_register()
        for index in range(3):
            call = ServiceCall(
                job_id="J-1", customer_name="לקוח", symptom=Symptom.DROPPED,
                opened=date(2026, 1, 1 + index),
            )
            call.close(date(2026, 1, 5 + index), Cause.MANUFACTURE, minutes=60)
            register.add(call)
        page = window.go_to_page("Service")
        page.refresh()
        pump()
        assert page.patterns_table.rowCount() >= 1

    def test_an_overdue_call_is_marked_in_the_danger_colour(self, window, job_dir):
        from datetime import date

        from profileos.service import ServiceCall, Symptom, default_register

        default_register().add(ServiceCall(
            customer_name="לקוח", symptom=Symptom.BROKEN_GLASS,
            opened=date(2020, 1, 1),
        ))
        page = window.go_to_page("Service")
        page.refresh()
        pump()
        assert page.calls_table.item(0, 5).foreground().color().name().lower() == (
            window.colours.danger.lower()
        )

    def test_a_post_dated_cheque_cannot_be_deposited_from_the_screen(
        self, window, monkeypatch, job_dir
    ):
        from datetime import date, timedelta

        from profileos.erp.collection import Cheque

        recorded: list[str] = []
        monkeypatch.setattr(
            type(window.page("Collection")), "report",
            lambda self, exc, context="": recorded.append(str(exc)),
        )
        page = window.go_to_page("Collection")
        page.book().add(Cheque(
            customer="כהן", amount=1000, due=date.today() + timedelta(days=60)
        ))
        page.refresh()
        pump()
        page.cheques_table.setCurrentCell(0, 0)
        page.deposit()
        assert recorded and "דחוי" in recorded[0]

    def test_the_drawer_totals_what_is_still_expected(self, window, job_dir):
        from datetime import date, timedelta

        from profileos.erp.collection import Cheque

        page = window.go_to_page("Collection")
        book = page.book()
        for index in range(3):
            book.add(Cheque(
                customer="כהן", amount=1000,
                due=date.today() + timedelta(days=30 * index),
            ))
        page.refresh()
        pump()
        assert page.cheques_table.rowCount() == 3
        assert book.in_hand == 3000

    def test_a_cheque_entered_is_still_there_after_a_restart(self, window, job_dir):
        """The drawer is on disk: closing the program must not empty it."""
        from datetime import date, timedelta

        from profileos.erp.collection import Cheque, default_cheques

        page = window.go_to_page("Collection")
        page.book().add(Cheque(
            customer="כהן", amount=2500, due=date.today() + timedelta(days=30),
            job_id="J-2026-0001",
        ))
        page._save()
        reopened = default_cheques()
        assert len(reopened) == 1
        cheque = next(iter(reopened))
        assert cheque.amount == 2500 and cheque.customer == "כהן"
        assert cheque.due == date.today() + timedelta(days=30)

    def test_the_costing_panel_answers_for_the_selected_job(self, window, job_dir):
        from profileos.projects import default_store

        store = default_store()
        store.save(store.create(name="דירה בבית אל"))
        page = window.go_to_page("Projects")
        page.refresh()
        pump()
        assert page.costing_table.rowCount() > 0
        assert "דירה בבית אל" in page.costing_headline.text()


class TestDeliveryScreen:
    """The lorry, and the days the fitters are on site."""

    def _element(self, window):
        from profileos.library import search_openings

        page = window.go_to_page("Element")
        page.apply_preset(search_openings("הזזה 2 כנפיים 1800/1400")[0])
        pump()
        return page

    def test_with_no_work_it_says_so_rather_than_showing_an_empty_grid(self, window):
        page = window.go_to_page("Delivery")
        page.refresh()
        pump()
        assert page.loads_table.rowCount() == 0
        assert "אין פתחים" in page.delivery_notes.toPlainText()

    def test_the_open_work_becomes_a_loading_list(self, window):
        self._element(window)
        page = window.go_to_page("Delivery")
        page.refresh()
        pump()
        assert page.loads_table.rowCount() >= 1
        assert page.days_table.rowCount() >= 1

    def test_a_smaller_lorry_needs_more_loads(self, window):
        self._element(window)
        page = window.go_to_page("Delivery")
        page.vehicle.setCurrentIndex(page.vehicle.findData("truck_12t"))
        page.replan()
        pump()
        big = int(page.stats.value("loads"))
        page.vehicle.setCurrentIndex(page.vehicle.findData("van"))
        page.replan()
        pump()
        assert int(page.stats.value("loads")) >= big

    def test_a_renovation_takes_more_days_than_a_new_build(self, window):
        self._element(window)
        page = window.go_to_page("Delivery")
        page.condition.setCurrentIndex(page.condition.findData("new_build"))
        page.replan()
        pump()
        new_build = page.days_table.rowCount()
        page.condition.setCurrentIndex(page.condition.findData("occupied"))
        page.replan()
        pump()
        assert page.days_table.rowCount() >= new_build


class TestJobAttachments:
    def test_a_file_attached_to_a_job_is_listed(self, window, job_dir, tmp_path):
        from profileos.projects import default_store
        from profileos.projects.attachments import AttachmentKind, attachments_for

        store = default_store()
        job = store.create(name="דירה")
        store.save(job)
        photo = tmp_path / "opening.jpg"
        photo.write_bytes(b"\xff\xd8\xff" + b"x" * 64)
        attachments_for(job.job_id).add(
            photo, kind=AttachmentKind.SURVEY_PHOTO, caption="לפני פירוק",
        )

        page = window.go_to_page("Projects")
        page.refresh()
        pump()
        assert page.files_table.rowCount() == 1
        assert "צילום מדידה" in page.files_table.item(0, 0).text()

    def test_a_replaced_document_is_called_out(self, window, job_dir, tmp_path):
        from profileos.projects import default_store
        from profileos.projects.attachments import AttachmentKind, attachments_for

        store = default_store()
        job = store.create(name="דירה")
        store.save(job)
        signed = tmp_path / "signed.pdf"
        signed.write_bytes(b"%PDF original")
        files = attachments_for(job.job_id)
        attachment = files.add(signed, kind=AttachmentKind.SIGNED_QUOTE)
        files.path_of(attachment).write_bytes(b"%PDF replaced")

        page = window.go_to_page("Projects")
        page.refresh()
        pump()
        assert "שונו" in page.files_note.text()
