"""Precision: the figures a shop acts on, exact — found by a hand recomputation."""

from __future__ import annotations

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
