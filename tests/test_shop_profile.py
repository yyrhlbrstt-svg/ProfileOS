"""The getting-to-know-you questionnaire: answers kept, settings set, next steps said."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    import profileos.branding as branding
    from profileos.core.config import reload_settings

    monkeypatch.setenv("PROFILEOS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PROFILEOS_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.delenv("PROFILEOS_SHOWROOM", raising=False)
    monkeypatch.setattr(branding, "_active_brand_id", None)
    reload_settings()
    yield tmp_path
    branding._active_brand_id = None
    monkeypatch.undo()
    reload_settings()


ANSWERS = {
    "name": "אלומיניום הגליל", "phone": "04-6000000", "owner_phone": "050-1234567",
    "profile_suppliers": ["קליל", "אלובין"], "series": "קליל 7300 הזזה\nקליל 4300 ציר",
    "price_list_form": "קובץ Excel", "bar_length": 6500.0,
    "workers": 4.0, "hours_per_worker": 43.0, "material_days": 8.0, "kerf": 4.0,
    "min_remnant": 400.0,
    "pay_signing": 30.0, "pay_before_install": 50.0, "pay_handover": 20.0,
    "invoicing": "Morning (חשבונית ירוקה)", "payment_note": "בנק לאומי 10, סניף 800",
    "shutter_m2": 650.0, "labour_hour": 120.0,
    "users": ["אני", "צוותי ההתקנה (טלפון)"],
    "pains": ["גבייה וצ׳קים", "פחת ושאריות"],
}


def test_the_answers_set_what_they_say_and_nothing_else(fresh):
    from profileos.core.config import get_settings
    from profileos.shop_profile import apply_to_settings

    settings = get_settings()
    before_lengths = list(settings.nesting.stock_lengths_mm)
    done = apply_to_settings(ANSWERS, settings)
    assert settings.company["name"] == "אלומיניום הגליל"
    assert settings.workshop_hours_per_week == pytest.approx(172.0)
    assert settings.material_lead_working_days == 8
    assert settings.nesting.kerf_mm == 4.0
    assert settings.nesting.min_reusable_remnant_mm == 400.0
    assert settings.nesting.stock_lengths_mm[0] == 6500.0
    assert set(before_lengths) <= set(settings.nesting.stock_lengths_mm)
    assert settings.payment_plan == {"signing": 30.0, "before_install": 50.0, "handover": 20.0}
    assert settings.estimate_rates["shutter_m2"] == 650.0
    assert settings.payment_note.startswith("בנק לאומי")
    assert "פרטי העסק" in done
    # Nothing answered, nothing changed.
    untouched = get_settings().model_copy(deep=True)
    assert apply_to_settings({}, untouched) == []


def test_stages_that_do_not_add_up_are_said_and_not_saved(fresh):
    from profileos.core.config import get_settings
    from profileos.shop_profile import apply_to_settings, next_steps, stage_problem

    answers = {"pay_signing": 30.0, "pay_before_install": 30.0}
    settings = get_settings()
    settings.payment_plan = {}
    apply_to_settings(answers, settings)
    assert settings.payment_plan == {}
    assert "⁦60%⁩" in stage_problem(answers)
    assert any("⁦60%⁩" in step for step in next_steps(answers, loaded_suppliers=[],
                                                          invoicing_linked=False))


def test_next_steps_are_this_shops_own(fresh):
    from profileos.shop_profile import next_steps

    steps = next_steps(ANSWERS, loaded_suppliers=["קליל בע״מ"], invoicing_linked=False)
    text = "\n".join(steps)
    assert "מחירון אלובין" in text and "מחירון קליל" not in text     # Klil's list is loaded
    assert "Excel" in text
    assert "קליל 7300 הזזה" in text
    assert "Morning" in text
    assert "גישה מהטלפון" in text
    assert "גבייה וצ׳קים →" in text and "פחת ושאריות →" in text
    linked = "\n".join(next_steps(ANSWERS, loaded_suppliers=[], invoicing_linked=True))
    assert "חברו את Morning" not in linked


def test_answers_are_kept_and_a_damaged_file_is_never_read_as_empty(fresh):
    from profileos.shop_profile import is_finished, load_answers, profile_path, save_answers

    save_answers(ANSWERS)
    assert load_answers()["workers"] == 4.0 and not is_finished()
    save_answers(ANSWERS, finished=True)
    assert is_finished()
    path = profile_path()
    path.write_text("{ broken", encoding="utf-8")
    backup = path.with_name(path.name + ".bak")
    if backup.exists():
        backup.write_text("{ broken too", encoding="utf-8")
    with pytest.raises(Exception):
        load_answers()


def test_the_summary_names_every_answer_and_the_unanswered(fresh):
    from profileos.shop_profile import summary, write_summary

    text = summary({"name": "אלומיניום הגליל", "workers": 4.0},
                   applied=["פרטי העסק"], steps=["לעשות משהו"])
    assert text.startswith("שאלון היכרות — אלומיניום הגליל")
    assert "  • כמה עובדים במפעל (בלי צוותי התקנה): ⁦4⁩ עובדים" in text
    assert "לא נענה:" in text
    assert "  1. לעשות משהו" in text
    path = write_summary(text, fresh, "אלומיניום/הגליל")
    assert path.read_text(encoding="utf-8") == text
    assert "/" not in path.name


def test_the_dialog_walks_through_saves_and_sets_up_the_shop(fresh, qapp, monkeypatch):
    from profileos.core.config import get_settings
    from profileos.shop_profile import SECTIONS, is_finished, load_answers
    from profileos.ui import shop_profile_dialog, widgets

    monkeypatch.setattr(widgets, "documents_dir", lambda: fresh)
    dialog = shop_profile_dialog.ShopProfileDialog()
    dialog.inputs["name"].setText("אלומיניום הגליל")
    dialog.inputs["workers"].setValue(3)
    dialog.inputs["hours_per_worker"].setValue(45)
    supplier_boxes = dialog.inputs["profile_suppliers"].checks
    next(box for box in supplier_boxes if box.text() == "קליל").setChecked(True)
    dialog.next_step()
    # Left halfway: the answers are on disk already.
    assert load_answers()["name"] == "אלומיניום הגליל"
    for _ in range(len(SECTIONS) - 1):
        dialog.next_step()
    assert dialog.pages.currentIndex() == len(SECTIONS)
    assert is_finished()
    assert get_settings().workshop_hours_per_week == pytest.approx(135.0)
    assert get_settings().company["name"] == "אלומיניום הגליל"
    assert dialog.summary_path is not None and dialog.summary_path.exists()
    assert "מחירון קליל" in dialog.summary_text.toPlainText()
    # Back from the summary to the last step, and the buttons say so.
    dialog.previous_step()
    assert dialog.later_button.text() == "להמשיך אחר כך"
    reopened = shop_profile_dialog.ShopProfileDialog()
    assert reopened.inputs["name"].text() == "אלומיניום הגליל"
