"""Plumbing jobs, the price book, work lines on quotes, and what a job is owed."""

from __future__ import annotations

from datetime import date

import pytest

from profileos.erp.collection import Cheque, ChequeBook
from profileos.projects import JobFile, JobLine, LineKind, Payment, Trade
from profileos.projects.account import invoices_missing_allocation, job_account
from profileos.projects.model import InvoiceRecord
from profileos.quoting.editor import QuoteDraft
from profileos.quoting.pricebook import PriceBook, PriceItem

RATES = {"profile": 5.5, "glass_m2": 60, "hardware": 12, "gasket_m": 1.1}


class TestTrade:
    def test_a_job_knows_its_trade_and_survives_the_round_trip(self):
        job = JobFile(job_id="J-1", name="דירה", trade=Trade.PLUMBING)
        again = JobFile.model_validate_json(job.model_dump_json())
        assert again.trade is Trade.PLUMBING
        assert Trade.BOTH.includes(Trade.PLUMBING)
        assert not Trade.ALUMINIUM.includes(Trade.PLUMBING)

    def test_an_old_job_file_is_aluminium(self):
        job = JobFile.model_validate({"job_id": "J-1", "name": "ישן"})
        assert job.trade is Trade.ALUMINIUM and job.lines == []


class TestPriceBook:
    def test_a_new_book_has_the_kinds_of_work_and_no_invented_prices(self, tmp_path):
        book = PriceBook(tmp_path / "pricebook.json").load()
        assert len(book) > 20
        assert all(item.price == 0 for item in book)
        assert book.for_fixture("basin").code == "PL-BASIN"

    def test_a_price_is_kept_with_its_source(self, tmp_path):
        path = tmp_path / "pricebook.json"
        book = PriceBook(path).load()
        book.save()
        book.set_price("PL-BLOCKAGE", 350, source="מחירון 2026")
        again = PriceBook(path).load()
        item = again.get("PL-BLOCKAGE")
        assert item.price == 350 and item.source == "מחירון 2026"
        assert again.get("PL-LEAK").price == 0

    def test_two_copies_do_not_erase_each_others_items(self, tmp_path):
        path = tmp_path / "pricebook.json"
        first = PriceBook(path).load()
        first.save()
        here, there = PriceBook(path).load(), PriceBook(path).load()
        there.add(PriceItem(code="PL-900", name="ניקוי מרזב", trade="plumbing"))
        here.set_price("AL-CRANE", 450)
        final = PriceBook(path).load()
        assert final.get("PL-900") is not None and final.get("AL-CRANE").price == 450


class TestQuoteLines:
    def test_work_lines_are_printed_and_counted(self):
        draft = QuoteDraft.start([], project_name="אינסטלציה", fallback_rates=RATES)
        draft.add_extra_line("פתיחת סתימה", unit_price=350)
        draft.add_extra_line("צנרת ניקוז — הנחה", quantity=6, unit="מ״א", unit_price=120)
        assert draft.totals()["net"] == 350 + 720
        assert [row["unit"] for row in draft.customer_lines()] == ["יח׳", "מ״א"]

    def test_an_unpriced_line_is_named(self):
        draft = QuoteDraft.start([], project_name="x", fallback_rates=RATES)
        draft.add_extra_line("איתור נזילה")
        assert [line.description for line in draft.unpriced_extras()] == ["איתור נזילה"]

    def test_undo_takes_a_line_back(self):
        draft = QuoteDraft.start([], project_name="x", fallback_rates=RATES)
        draft.add_extra_line("מנוף", unit_price=450)
        draft.undo()
        assert draft.extra_lines == [] and draft.totals()["net"] == 0

    def test_a_plumbing_quotation_has_no_window_drawings(self):
        from profileos.quoting.document import render_quotation

        draft = QuoteDraft.start([], project_name="x", fallback_rates=RATES)
        draft.add_extra_line("החלפת דוד מים חמים", unit_price=2400)
        html = render_quotation(draft)
        assert "החלפת דוד מים חמים" in html
        assert "<h2>" in html and 'class="pair"' not in html


class TestAccount:
    def _job(self) -> JobFile:
        return JobFile(
            job_id="J-7", name="וילה", quote_total=10_000,
            lines=[
                JobLine(kind=LineKind.EXTRA, description="חלון נוסף", unit_price=2_000,
                        approved="אושר בוואטסאפ"),
                JobLine(kind=LineKind.EXTRA, description="רשת", unit_price=300),
            ],
            payments=[Payment(amount=5_000), Payment(amount=1_000, withheld=300)],
        )

    def test_what_is_owed_counts_agreed_extras_payments_and_withholding(self):
        account = job_account(self._job())
        assert account.total_net == 12_000
        assert account.total_gross == pytest.approx(14_160)
        assert account.pending_extras_net == 300
        assert account.received == 6_300
        assert account.uncovered == pytest.approx(7_860)

    def test_cheques_with_the_jobs_number_are_on_their_way(self):
        book = ChequeBook()
        book.add(Cheque(customer="משה", amount=4_000, job_id="J-7", due=date(2026, 12, 1)))
        book.add(Cheque(customer="משה", amount=999, job_id="J-8"))
        account = job_account(self._job(), book)
        assert account.in_cheques == 4_000
        assert account.uncovered == pytest.approx(3_860)

    def test_a_business_invoice_without_allocation_number_is_caught(self):
        job = self._job()
        job.invoices = [InvoiceRecord(number="1001", net=12_000, business_customer=True)]
        assert invoices_missing_allocation(job)
        job.invoices[0].allocation_number = "123456789"
        assert not invoices_missing_allocation(job)


def test_a_materials_order_reads_down_a_phone_screen():
    from profileos.sharing import material_list_message

    message = material_list_message(
        [("pipe", "צינור PPR 25", "24", "מ׳", ""), ("fitting", "זווית 25", "0", "יח׳", ""),
         ("fitting", "ברז כדורי 3/4", "2", "יח׳", "פליז")],
        brand_name="דאדי", job_name="וילה", site="בית אל",
    )
    assert "⁦24⁩ מ׳ — צינור PPR 25" in message
    assert "זווית" not in message  # nothing to order
    assert "(פליז)" in message and "בית אל" in message


@pytest.fixture
def shop(tmp_path, monkeypatch):
    from profileos.core.config import reload_settings

    data = tmp_path / "data"
    monkeypatch.setenv("PROFILEOS_DATA_DIR", str(data))
    reload_settings()
    data.mkdir(parents=True, exist_ok=True)
    yield data
    monkeypatch.delenv("PROFILEOS_DATA_DIR", raising=False)
    reload_settings()


def test_a_plumbing_job_goes_from_fixtures_to_a_quotation(shop):
    pytest.importorskip("PySide6")
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication

    from profileos.projects import default_store
    from profileos.quoting.pricebook import default_pricebook
    from profileos.ui.main_window import MainWindow
    from profileos.ui.theme import LIGHT

    QApplication.instance() or QApplication([])
    book = default_pricebook()
    book.save()
    book.set_price("PL-BASIN", 450, source="מחירון הבדיקה")

    store = default_store()
    job = store.create("דירה בעפרה", trade=Trade.PLUMBING)
    window = MainWindow(LIGHT)
    window.session.set_job(store.load(job.job_id))
    plumbing = window.go_to_page("Plumbing")
    for box in plumbing.counts.values():
        box.setValue(0)
    plumbing.counts["basin"].setValue(2)
    plumbing.counts["shower"].setValue(1)
    plumbing.send_to_quote()

    quote = window.page("Quotation")
    lines = {line.description: line for line in quote.draft.extra_lines}
    assert lines["התקנת כיור רחצה"].quantity == 2
    assert lines["התקנת כיור רחצה"].unit_price == 450
    assert lines["התקנת מקלחת"].unit_price == 0  # no price entered: never invented
    saved = store.load(job.job_id)
    assert saved.plumbing.fixtures == {"basin": 2, "shower": 1}
    assert saved.trade is Trade.PLUMBING
    window.close()
    window.deleteLater()
    QCoreApplication.processEvents()


def test_the_account_window_shows_what_is_owed_and_records_payments(shop):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from profileos.projects import default_store
    from profileos.ui.money_dialogs import JobAccountDialog

    QApplication.instance() or QApplication([])
    store = default_store()
    job = store.create("וילה")
    job.quote_total = 10_000
    store.save(job)
    dialog = JobAccountDialog(job.job_id, store)
    assert "11,800" in dialog.headline.text()
    dialog._change(lambda j: j.payments.append(Payment(amount=11_800)), "התשלום")
    assert "שולם במלואו" in dialog.headline.text()
    assert store.load(job.job_id).payments[0].amount == 11_800


class TestField:
    def test_the_next_working_day_skips_the_weekend(self):
        from profileos.projects.agenda import next_working_day

        assert next_working_day(date(2026, 10, 22)) == date(2026, 10, 25)  # Thu → Sun
        assert next_working_day(date(2026, 10, 25)) == date(2026, 10, 26)

    def test_a_reminder_names_the_day_and_the_visit(self):
        from profileos.projects.agenda import Appointment, VisitKind, reminder_text

        visit = Appointment(on=date(2026, 10, 25), kind=VisitKind.SURVEY, time="09:00",
                            customer_name="משה")
        text = reminder_text(visit, brand_name="דאדי", today=date(2026, 10, 22))
        assert "שלום משה" in text and "ביום ראשון" in text and "מדידה" in text
        assert "⁦09:00⁩" in text

    def test_the_diary_keeps_visits_and_who_was_told(self, tmp_path):
        from profileos.projects.agenda import Agenda, Appointment

        path = tmp_path / "agenda.json"
        diary = Agenda(path).load()
        visit = diary.add(Appointment(on=date(2026, 10, 25), customer_name="דוד"))
        assert [a.customer_name for a in diary.unreminded(date(2026, 10, 25))] == ["דוד"]
        diary.mark_reminded(visit.appointment_id)
        again = Agenda(path).load()
        assert again.unreminded(date(2026, 10, 25)) == []
        again.move(visit.appointment_id, date(2026, 10, 26))
        assert Agenda(path).load().unreminded(date(2026, 10, 26))  # a new day, a new reminder

    def test_plumbing_faults_go_to_the_plumber(self):
        from profileos.service import Symptom
        from profileos.service.model import Severity

        assert Symptom.BLOCKAGE.trade == "plumbing"
        assert Symptom.DROPPED.trade == "aluminium"
        assert Symptom.BURST.likely_severity is Severity.BLOCKING


class TestProgressBills:
    def _job(self) -> JobFile:
        return JobFile(job_id="J-20", name="בניין בעלי", quote_total=100_000)

    def test_each_bill_is_what_the_new_percentage_adds(self):
        from profileos.projects.progress import bill_figures, next_bill, retention_held

        job = self._job()
        job.progress_bills.append(next_bill(job, 30, withholding_pct=5))
        job.progress_bills.append(next_bill(job, 60, withholding_pct=5))
        first, second = bill_figures(job)
        assert first.this_net == 30_000 and second.this_net == 30_000
        assert second.cumulative_net == 60_000
        assert second.retention == 1_500 and second.withholding == 1_500
        assert second.to_pay == pytest.approx(30_000 + 5_400 - 1_500 - 1_500)
        assert retention_held(job) == 3_000

    def test_a_bill_that_goes_backwards_is_refused(self):
        from profileos.core.errors import ProfileOSError
        from profileos.projects.progress import next_bill

        job = self._job()
        job.progress_bills.append(next_bill(job, 40))
        with pytest.raises(ProfileOSError):
            next_bill(job, 35)


class TestReviewFindings:
    """Each of these lost or misstated money before it was fixed."""

    def _window(self):
        from PySide6.QtWidgets import QApplication

        from profileos.ui.main_window import MainWindow
        from profileos.ui.theme import LIGHT

        QApplication.instance() or QApplication([])
        return MainWindow(LIGHT)

    @staticmethod
    def _close(window):
        from PySide6.QtCore import QCoreApplication

        window.close()
        window.deleteLater()
        QCoreApplication.processEvents()

    def test_issuing_keeps_a_line_added_to_the_job_after_the_draft_started(self, shop):
        pytest.importorskip("PySide6")
        from profileos.projects import JobLine, LineKind, default_store

        store = default_store()
        job = store.create("דירה", trade=Trade.PLUMBING)
        window = self._window()
        window.session.set_job(store.load(job.job_id))
        quote = window.go_to_page("Quotation")
        quote.start_draft()
        quote.draft.add_extra_line("החלפת דוד", unit_price=2_400)

        later = store.load(job.job_id)  # added from the account window meanwhile
        later.lines.append(JobLine(kind=LineKind.QUOTED, description="פירוק", unit_price=2_000))
        store.save(later)

        quote._record_in_job()
        saved = store.load(job.job_id)
        assert sorted(line.description for line in saved.lines) == ["החלפת דוד", "פירוק"]
        account = job_account(saved)
        assert account.contract_net == 2_400 + 2_000  # the late line on top, once
        self._close(window)

    def test_a_draft_never_writes_into_another_job(self, shop):
        pytest.importorskip("PySide6")
        from profileos.projects import JobLine, LineKind, default_store

        store = default_store()
        b = store.create("ב", trade=Trade.PLUMBING)
        c = store.create("ג", trade=Trade.PLUMBING)
        c.lines.append(JobLine(kind=LineKind.QUOTED, description="סתימה", unit_price=300))
        store.save(c)
        window = self._window()
        window.session.set_job(store.load(b.job_id))
        quote = window.go_to_page("Quotation")
        quote.start_draft()
        quote.draft.add_extra_line("דוד B", unit_price=3_000)
        window.session.set_job(store.load(c.job_id))
        assert quote.draft is None  # dropped with the job it belonged to
        saved = store.load(c.job_id)
        assert [line.description for line in saved.lines] == ["סתימה"]
        assert saved.quote_total == 0
        self._close(window)

    def test_sending_fixtures_twice_does_not_double_the_quotation(self, shop):
        pytest.importorskip("PySide6")
        from profileos.projects import default_store

        store = default_store()
        job = store.create("דירה", trade=Trade.PLUMBING)
        window = self._window()
        window.session.set_job(store.load(job.job_id))
        plumbing = window.go_to_page("Plumbing")
        plumbing.counts["basin"].setValue(2)
        plumbing.send_to_quote()
        plumbing = window.go_to_page("Plumbing")
        plumbing.counts["basin"].setValue(3)
        plumbing.send_to_quote()
        lines = [l for l in window.page("Quotation").draft.extra_lines
                 if l.origin == "plumbing-fixtures"]
        basins = [l for l in lines if l.description == "התקנת כיור רחצה"]
        assert len(basins) == 1 and basins[0].quantity == 3
        self._close(window)

    def test_one_jobs_fixtures_do_not_carry_into_the_next(self, shop):
        pytest.importorskip("PySide6")
        from profileos.projects import default_store

        store = default_store()
        plumbing_job = store.create("אינסטלציה", trade=Trade.PLUMBING)
        window_job = store.create("חלונות")
        window = self._window()
        window.session.set_job(store.load(plumbing_job.job_id))
        page = window.go_to_page("Plumbing")
        page.counts["basin"].setValue(2)
        page.save_to_job()
        window.session.set_job(store.load(window_job.job_id))
        page = window.go_to_page("Plumbing")
        assert page._counts() == {}
        self._close(window)

    def test_a_quoted_line_added_after_the_quotation_is_counted(self):
        job = JobFile(job_id="J-1", name="x", quote_total=10_000, lines=[
            JobLine(kind=LineKind.QUOTED, description="בהצעה", unit_price=1_000, in_quote="Q-1"),
            JobLine(kind=LineKind.QUOTED, description="נוסף אחר כך", unit_price=500),
        ])
        assert job_account(job).contract_net == 10_500

    def test_a_bill_already_sent_does_not_change_when_an_extra_is_approved(self):
        from profileos.projects.progress import bill_figures, next_bill

        job = JobFile(job_id="J-2", name="x", quote_total=100_000)
        job.progress_bills.append(next_bill(job, 50))
        before = bill_figures(job)[0].this_net
        job.lines.append(JobLine(kind=LineKind.EXTRA, description="תוספת",
                                 unit_price=20_000, approved="אושר"))
        assert bill_figures(job)[0].this_net == before == 50_000


class TestQAFindings:
    def test_a_price_changed_without_a_source_drops_the_old_source(self, tmp_path):
        book = PriceBook(tmp_path / "p.json").load()
        book.save()
        book.set_price("PL-BLOCKAGE", 350, source="מחירון ספק X 2025")
        book.set_price("PL-BLOCKAGE", 420)
        assert "ספק X" not in book.get("PL-BLOCKAGE").source

    def test_an_invoice_exactly_at_the_threshold_needs_allocation(self):
        job = JobFile(job_id="J-1", name="x")
        job.invoices = [InvoiceRecord(number="1", net=5_000, business_customer=True)]
        assert invoices_missing_allocation(job)

    def test_switching_job_in_the_visit_dialog_replaces_its_customer(self):
        pytest.importorskip("PySide6")
        from PySide6.QtWidgets import QApplication

        from profileos.ui.dialogs import AppointmentDialog

        QApplication.instance() or QApplication([])
        a = JobFile(job_id="J-A", name="א", customer_name="משה", site_address="עפרה")
        b = JobFile(job_id="J-B", name="ב", customer_name="דוד", site_address="שילה",
                    trade=Trade.PLUMBING)
        dialog = AppointmentDialog(jobs=[a, b], customer_lookup=lambda job_id: {
            "J-A": "050-111-1111", "J-B": "052-222-2222"}[job_id])
        dialog.job.setCurrentIndex(dialog.job.findData("J-A"))
        dialog.job.setCurrentIndex(dialog.job.findData("J-B"))
        visit = dialog.appointment()
        assert (visit.customer_name, visit.address, visit.phone) == ("דוד", "שילה", "052-222-2222")
        assert visit.kind.value == "plumbing"


def test_a_withholding_larger_than_the_payment_is_refused(shop, monkeypatch):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import (QApplication, QDialog, QDialogButtonBox,
                                   QDoubleSpinBox, QLabel)

    from profileos.projects import default_store
    from profileos.ui.money_dialogs import JobAccountDialog

    QApplication.instance() or QApplication([])
    store = default_store()
    job = store.create("וילה")
    job.quote_total = 10_000
    store.save(job)
    account = JobAccountDialog(job.job_id, store)
    said: list[str] = []

    def fill(self, got, kept, presses):
        spins = self.findChildren(QDoubleSpinBox)
        spins[0].setValue(got)
        spins[1].setValue(kept)
        ok = self.findChildren(QDialogButtonBox)[0]
        for _ in range(presses):
            ok.accepted.emit()
        said.append(" ".join(l.text() for l in self.findChildren(QLabel)
                             if l.objectName() == "FieldError"))
        return self.result()

    monkeypatch.setattr(QDialog, "exec", lambda self: fill(self, 1_000, 50_000, 2))
    account.add_payment()
    assert store.load(job.job_id).payments == []
    assert "גדול מהסכום שהתקבל" in said[-1]
    # More than the balance: said once, recorded when pressed again.
    monkeypatch.setattr(QDialog, "exec", lambda self: fill(self, 20_000, 0, 1))
    account.add_payment()
    assert store.load(job.job_id).payments == [] and "מהיתרה הפתוחה" in said[-1]
    monkeypatch.setattr(QDialog, "exec", lambda self: fill(self, 20_000, 0, 2))
    account.add_payment()
    assert store.load(job.job_id).payments[0].amount == 20_000


def test_a_service_call_checks_its_phone_and_job_and_reads_the_handover(shop):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication

    from profileos.projects import JobStatus, default_store
    from profileos.ui.dialogs import NewServiceCallDialog

    QApplication.instance() or QApplication([])
    dialog = NewServiceCallDialog()
    dialog.customer.setText("משה")
    dialog.phone.setText("abc")
    dialog.job_id.setText("J-9999-0000")
    dialog.accept()
    assert dialog.result() == 0
    assert "טלפון" in dialog.problem.text() and "לא נמצא פרויקט" in dialog.problem.text()
    # Not known is not today: no warranty counted from the day of the call.
    assert dialog.values()["delivered"] is None

    store = default_store()
    job = store.create("בית כהן")
    job.customer_name = "כהן"
    job.status = JobStatus.WON
    job.advance(JobStatus.IN_PRODUCTION, "")
    job.advance(JobStatus.INSTALLED, "")
    store.save(job)
    fresh = NewServiceCallDialog()
    fresh.job_id.setText(job.job_id.lower())
    fresh._from_job()
    assert fresh.customer.text() == "כהן"
    assert fresh.values()["delivered"] is not None
    fresh.phone.setText("0521234567")
    fresh.accept()
    assert fresh.result() == 1 and fresh.values()["job_id"] == job.job_id
