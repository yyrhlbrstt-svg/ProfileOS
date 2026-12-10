"""Precision: the figures a shop acts on, exact — found by a hand recomputation."""

from __future__ import annotations

import os
from datetime import date, timedelta
from types import SimpleNamespace

import pytest


def test_free_lines_are_not_counted_as_profit_and_below_cost_is_said():
    from profileos.elements.model import Opening
    from profileos.quoting.editor import QuoteDraft

    openings = [Opening(element_id="EL-1", name="W1", width=1800, height=1300,
                        quantity=2, system_id="generic")]
    draft = QuoteDraft.start(openings, system_id="generic")
    cost = draft.quotation.total_cost
    draft.add_extra_line("מנוף", unit_price=1500.0)
    sheet = draft.internal_sheet()
    assert sheet["extras_net"] == 1500.0
    openings_net = draft.totals()["net"] - 1500.0
    assert sheet["margin_after_edits"] == pytest.approx(openings_net - cost, abs=0.01)
    # The sheet ends on the printed figures, not the calculated ones.
    labels = [label for label, _value in sheet["breakdown_he"]]
    assert labels[-1] == "מחיר בהצעה כולל מע״מ"
    assert sheet["breakdown_he"][-1][1] == draft.totals()["gross"]


def test_payment_stages_add_up_to_the_total_to_the_agora():
    from profileos.projects.payplan import view

    plan = {"signing": 33.33, "before_install": 33.33, "handover": 33.34}
    for total in (48_586.39, 10_000.01, 7_777.77, 123_456.78):
        account = SimpleNamespace(total_gross=total, received=0.0, in_cheques=0.0)
        job = SimpleNamespace(status=SimpleNamespace(value="won"), job_id="J")
        stages = view(job, plan=plan, account=account).stages
        assert round(sum(stage.amount for stage in stages), 2) == round(total, 2)


def test_a_cheque_is_not_deposited_or_cleared_on_a_day_still_to_come():
    from profileos.core.errors import ProfileOSError
    from profileos.erp.collection import Cheque

    today = date.today()
    cheque = Cheque(customer="לוי", amount=1000, due=today - timedelta(days=1), number="1")
    with pytest.raises(ProfileOSError):
        cheque.deposit(today + timedelta(days=2))
    cheque.deposit(today)
    with pytest.raises(ProfileOSError):
        cheque.clear(today + timedelta(days=2))
    with pytest.raises(ProfileOSError):
        cheque.clear(today - timedelta(days=5))       # before it was deposited
    cheque.clear(today)


def test_the_calendar_knows_the_eve_of_rosh_hashana_and_moves_yom_hashoah():
    from profileos.hebrew_calendar import holiday_on, holidays_between

    assert holiday_on(date(2028, 9, 20)).kind.value == "eve"
    shoah = [h.day for h in holidays_between(date(2025, 4, 20), date(2025, 4, 30))
             if "שואה" in h.hebrew]
    assert shoah == [date(2025, 4, 24)]          # 27 Nisan fell on a Friday


def test_a_question_naming_a_customer_is_about_that_customer():
    from profileos.ask import answer
    from profileos.projects import JobFile, JobStatus

    jobs = [JobFile(job_id="J-1", name="א", customer_name="משפחת אורן",
                    status=JobStatus.INSTALLED, quote_total=5_000),
            JobFile(job_id="J-2", name="ב", customer_name="משפחת שגיא",
                    status=JobStatus.INSTALLED, quote_total=9_000)]
    said = answer("מה משפחת אורן חייבים?", {"jobs": jobs, "cheques": []},
                  today=date(2026, 12, 1))
    assert said.title.startswith("משפחת אורן")
    assert "5,900" in said.title                   # 5,000 + 18% VAT, not both families


def test_a_window_without_a_sill_height_says_so_rather_than_asserting():
    from profileos.elements import ElementBuilder
    from profileos.elements.model import Opening

    build = ElementBuilder().build(
        Opening(element_id="EL-1", name="W1", width=1500, height=1200, system_id="generic"))
    safety = [w for w in build.warnings if "בטיחותית" in w]
    if safety:
        assert all("גובה הסף לא הוזן" in w for w in safety)
        assert all(" mm" not in w for w in safety)


def test_a_sill_at_the_shops_rate_is_priced_whole_with_its_parts():
    from profileos.elements.model import Opening
    from profileos.quoting.editor import QuoteDraft

    rates = {"profile": 58.0, "glass_m2": 240.0, "hardware": 120.0, "gasket_m": 6.0,
             "sill_m": 180.0, "shutter_m2": 600.0, "screen_m2": 150.0, "trim_m": 40.0}
    opening = Opening(element_id="EL-1", name="W1", width=1500, height=1200, system_id="generic")
    opening.metadata["accessories"] = {"sill": "aluminium"}
    draft = QuoteDraft.start([opening], system_id="generic", fallback_rates=rates)
    codes = list(getattr(draft.quotation, "unpriced_codes", []) or [])
    assert not [code for code in codes if code.startswith("SILL")], codes
    sills = [line for line in draft.variant().bom.lines if line.code.startswith("SILL")]
    assert sills, "the opening has a sill"
    whole = [line for line in sills if line.metadata.get("family") == "sill"]
    length = float(whole[0].metadata["size_mm"].split("x")[0]) / 1000.0     # the sill overhangs
    assert whole[0].metadata["length_m"] == pytest.approx(length)
    assert whole[0].unit_price * whole[0].quantity == pytest.approx(180.0 * length)
    # Without the rate the sill is said to be unpriced, not given a price.
    bare = QuoteDraft.start([opening], system_id="generic",
                            fallback_rates={k: v for k, v in rates.items() if k != "sill_m"})
    assert any(code.startswith("SILL") for code in bare.quotation.unpriced_codes)



_RATES = {"profile": 58.0, "glass_m2": 240.0, "hardware": 120.0, "gasket_m": 6.0,
          "sill_m": 180.0, "shutter_m2": 600.0, "trim_m": 40.0}


def _draft(openings, rates=_RATES):
    from profileos.quoting.editor import QuoteDraft

    return QuoteDraft.start(openings, system_id="generic", fallback_rates=rates)


def _opening(element_id, width, height, accessories):
    from profileos.elements.model import Opening

    opening = Opening(element_id=element_id, name=element_id, width=width, height=height,
                      system_id="generic")
    opening.metadata["accessories"] = accessories
    return opening


def _priced(draft, family):
    lines = [l for l in draft.variant().bom.lines if l.metadata.get("family") == family]
    return sum(l.unit_price * l.quantity for l in lines), lines


def test_two_openings_sharing_an_accessory_code_are_both_priced():
    """Same shutter and sill codes on a narrow and a wide opening: the merged
    line is the area and the length of both, not of the first."""
    narrow = _opening("EL-1", 1000, 1200, {"sill": "aluminium", "shutter": {"drive": "strap"}})
    wide = _opening("EL-2", 3000, 1200, {"sill": "aluminium", "shutter": {"drive": "strap"}})
    one_each = [_priced(_draft([o]), family) for o in (narrow, wide)
                for family in ("sill", "shutter")]
    both = _draft([narrow, wide])
    for family in ("sill", "shutter"):
        total, lines = _priced(both, family)
        alone = sum(t for t, ls in one_each if ls and ls[0].metadata["family"] == family)
        assert total == pytest.approx(alone, rel=1e-3), (family, total, alone)


def test_a_trim_is_priced_by_every_metre_it_runs():
    trim = _opening("EL-1", 1500, 1200, {"trim": True})
    draft = _draft([trim])
    total, lines = _priced(draft, "trim")
    cut_metres = sum(l.quantity for l in draft.variant().bom.lines
                     if l.supplier_id == "included" and l.unit.value == "m")
    assert cut_metres > 1.5 * 2  # head and both jambs at least
    assert total == pytest.approx(40.0 * lines[0].metadata["length_m"])
    assert lines[0].metadata["length_m"] == pytest.approx(cut_metres)


def test_a_screen_without_a_rate_keeps_its_parts_priced_beside_an_all_in_shutter():
    opening = _opening("EL-1", 1500, 1200,
                       {"shutter": {"drive": "strap"}, "screen": {"kind": "sliding"}})
    draft = _draft([opening])
    included = [l for l in draft.variant().bom.lines if l.supplier_id == "included"]
    assert included, "the shutter's own parts are in its price"
    assert not [l for l in included if l.code.upper().startswith(("SCR", "MESH"))], \
        [l.code for l in included]


@pytest.fixture
def qt_window():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication

    from profileos.ui.main_window import MainWindow
    from profileos.ui.theme import LIGHT

    QApplication.instance() or QApplication([])
    win = MainWindow(LIGHT)
    win.resize(1400, 900)
    yield win
    win.close()
    win.deleteLater()
    QCoreApplication.processEvents()


def test_a_door_starts_in_safety_glass_without_a_window_sill(qt_window):
    """A door chosen on the element form is glazed tempered on both panes and
    stands on its threshold — and is not reported unbuildable for it."""
    from profileos.elements.feasibility import check_element

    page = qt_window.page("Element")
    page.kind.setCurrentIndex(page.kind.findData("door"))
    assert page.glass.currentData() == "dgu-6-16-6"
    assert page.sill.currentData() == "none"
    page.width.setValue(1000.0)
    page.height.setValue(2200.0)
    page.columns.setValue(1)
    page.sash_type.setCurrentIndex(page.sash_type.findData("door"))
    page.build_element()
    report = check_element(qt_window.session.builds[-1])
    assert report.can_be_made, [f.hebrew for f in report.blockers]


def test_back_to_a_window_undoes_only_what_the_form_changed(qt_window):
    """Door then window again: the form's own swaps go back; a choice the
    person made in between stays."""
    page = qt_window.page("Element")
    page.kind.setCurrentIndex(page.kind.findData("window"))
    page.kind.setCurrentIndex(page.kind.findData("door"))
    assert page.sill.currentData() == "none"
    page.kind.setCurrentIndex(page.kind.findData("window"))
    assert page.glass.currentData() == "dgu-6-16-4"
    assert page.sill.currentData() == "aluminium"
    page.kind.setCurrentIndex(page.kind.findData("door"))
    page.sill.setCurrentIndex(page.sill.findData("aluminium"))   # person's choice
    page.kind.setCurrentIndex(page.kind.findData("window"))
    assert page.sill.currentData() == "aluminium"
    assert page.glass.currentData() == "dgu-6-16-4"


def test_the_installation_waits_for_the_shop_floor():
    """Open pieces on the floor push the installation past today; a finished
    work order lets it start on the next working day."""
    from profileos.promise import install_start

    today = date(2026, 12, 6)  # a Sunday
    job = SimpleNamespace(job_id="J-1", status="in_production",
                          norm_hours={"cutting": 40.0, "assembly": 40.0})
    stage = lambda value: SimpleNamespace(value=value)  # noqa: E731
    open_floor = SimpleNamespace(items=[SimpleNamespace(stage=stage("cut"))] * 3
                                 + [SimpleNamespace(stage=stage("inspected"))])
    timebook = []
    settings = SimpleNamespace(workshop_hours_per_week=40.0)
    start, why = install_start(job, open_floor, today=today, timebook=timebook,
                               settings=settings)
    assert start > today + timedelta(days=7)
    assert "⁦3⁩ מתוך ⁦4⁩ פריטים עוד בייצור" in why
    done = SimpleNamespace(items=[SimpleNamespace(stage=stage("inspected"))] * 4)
    start, why = install_start(job, done, today=today, timebook=timebook, settings=settings)
    assert start == today and why == ""


def test_the_installation_waits_for_the_material_and_names_what_is_missing():
    """A released work order with nothing counted yet is not installed
    tomorrow: not before the material is due in, and open needs are said."""
    from profileos.promise import install_start

    today = date(2026, 12, 9)
    stage = lambda value: SimpleNamespace(value=value)  # noqa: E731
    floor = SimpleNamespace(items=[SimpleNamespace(stage=stage("queued"))] * 5)
    order = SimpleNamespace(state=stage("sent"), needed_by="2026-12-16",
                            ordered_on="2026-12-09")
    need = SimpleNamespace(label="מדידה")
    job = SimpleNamespace(job_id="J-1", status="in_production", norm_hours={},
                          material_orders=[order], material_ordered=True, open_needs=[need])
    settings = SimpleNamespace(workshop_hours_per_week=0.0, material_lead_working_days=10)
    start, why = install_start(job, floor, today=today, timebook=[], settings=settings)
    assert start > date(2026, 12, 16)
    assert "החומר צפוי להגיע" in why and "מדידה" in why
    # Not ordered at all: the shop's lead time from today.
    job.material_orders, job.material_ordered = [], False
    start, why = install_start(job, floor, today=today, timebook=[], settings=settings)
    assert start > today + timedelta(days=10) and "לא הוזמן" in why
    # Received: the floor decides again.
    order.state = stage("received")
    job.material_orders, job.material_ordered, job.open_needs = [order], True, []
    start, _why = install_start(job, floor, today=today, timebook=[], settings=settings)
    assert start <= today + timedelta(days=2)


def test_hardware_goes_to_the_supplier_in_hebrew_and_one_is_singular():
    from profileos.projects.materials import ProposedLine, hebrew_name

    for english in ("Euro cylinder", "Door handle set", "Door hinge", "Multi-point lock",
                    "Sliding roller", "Friction hinge pair", "Tilt-and-turn gear set"):
        assert not hebrew_name(english).isascii(), english
    pair = ProposedLine("hardware", "HW-HINGE", "זוג צירי חיכוך", 1.0, "pair")
    assert pair.describe().startswith("⁦1⁩ זוג ")
    bars = ProposedLine("profile", "P-1", "", 1.0, "bar", 6000.0)
    assert bars.describe().startswith("⁦1⁩ מוט ")
    assert ProposedLine("profile", "P-1", "", 3.0, "bar", 6000.0).describe().startswith("⁦3⁩ מוטות ")


def test_installed_closes_the_installation_visit_and_crews_read_right(tmp_path):
    from profileos.projects.agenda import Agenda, Appointment, VisitKind, clashes

    agenda = Agenda(tmp_path / "agenda.json").load()
    day = date(2026, 12, 7)  # a Monday
    agenda.add(Appointment(on=day, kind=VisitKind.INSTALLATION, job_id="J-1", crew="צוות א׳"))
    agenda.add(Appointment(on=day, kind=VisitKind.INSTALLATION, job_id="J-2", crew="צוות א׳"))
    agenda.add(Appointment(on=day, kind=VisitKind.OTHER, job_id="J-1"))
    found = clashes(agenda, day)
    assert found and found[0].reason.startswith("צוות א׳ נשלח")
    assert "הצוות של צוות" not in found[0].reason
    assert agenda.close_installations("J-1") == 1
    assert [v.done for v in agenda.for_job("J-1")].count(True) == 1
    assert Agenda(tmp_path / "agenda.json").load().close_installations("J-1") == 0


def test_a_won_job_asks_only_for_what_it_does_not_already_say():
    from profileos.projects.winning import win

    opening = SimpleNamespace(finish="RAL 9016", glass_spec_id="dgu-6-16-6")
    job = SimpleNamespace(
        waiting_for=[], trade=SimpleNamespace(value="aluminium"),
        schedule=SimpleNamespace(openings=[opening]), advance=lambda *a: None,
    )
    win(job)
    assert [need.need for need in job.waiting_for] == ["measurement", "glass_choice"]


def test_a_subtitle_that_opens_on_a_code_still_reads_right_to_left():
    from profileos.ui.widgets import rtl_line

    assert rtl_line("D-01: 1000 × 2200").startswith("‏")
    assert rtl_line(rtl_line("x")) == "‏x" and rtl_line("") == ""


def test_the_home_page_never_points_at_an_optional_step(qt_window):
    home = qt_window.page("Home")
    qt_window.page("Element").build_element()
    home.refresh()
    assert "פרופיל" not in home.next_label.text()
    assert "CNC" not in home.next_label.text()


def test_the_nesting_page_starts_from_the_shops_blade_and_bars(qt_window):
    """The questionnaire's blade and bar lengths are what the nesting page
    cuts with — not a built-in 3.5 mm and 6000 mm."""
    from profileos.core.config import get_settings

    nesting = get_settings().nesting
    before = (nesting.kerf_mm, list(nesting.stock_lengths_mm))
    try:
        nesting.kerf_mm, nesting.stock_lengths_mm = 4.2, [6500.0]
        page = qt_window.page("Nesting")
        page._synced = None
        page.refresh()
        assert page.kerf.value() == 4.2 and page.stock.currentText() == "6500"
        page.kerf.setValue(3.0)                 # changed by hand: kept
        nesting.kerf_mm = 5.0
        page.refresh()
        assert page.kerf.value() == 3.0
    finally:
        nesting.kerf_mm, nesting.stock_lengths_mm = before
