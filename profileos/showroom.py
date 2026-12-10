"""A showroom: the program as a busy shop sees it, in a folder of its own.

Shown to somebody new, an empty program says nothing — zeros on the home
page, an empty job list. This fills a separate data folder with a month of a
believable aluminium shop: enquiries, quotations out, jobs in production, a
building on two stages with its blind frames, cheques in the drawer and one
that came back, visits today and tomorrow, a service call.

It never touches the shop's own data: the folder is its own, every name in it
is invented, and the window says "הדגמה" in its title so nobody mistakes it
for the real books. Prices here are demonstration figures, not quotations.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

#: The variable a showroom window is started with.
ENV = "PROFILEOS_SHOWROOM"
#: Written last into a finished showroom: proof the folder is a showroom's,
#: and the day it was built (a showroom's "today" is the day it was built).
MARKER = "showroom.json"

_CUSTOMERS = (
    ("C-0101", "משפחת אורן", "052-4410023", "עפרה", "רחוב הגפן 12"),
    ("C-0102", "י.ש. בנייה וקבלנות", "054-6612290", "ירושלים", "פרויקט גבעת שאול"),
    ("C-0103", "משפחת ברק", "050-7781334", "בית אל", "רחוב הארזים 4"),
    ("C-0104", "דנה ואבי לוין", "053-2219987", "כוכב יעקב", "רחוב התאנה 8"),
    ("C-0105", "מרכז רפואי הגבעה", "02-6543210", "ירושלים", "שדרות הגבעה 30"),
    ("C-0106", "משפחת שגיא", "058-3324411", "שילה", "רחוב השקד 17"),
    ("C-0107", "גלעד מזרחי", "052-9901122", "פסגות", "רחוב הנוף 3"),
    ("C-0108", "מוסדות חינוך ההר", "02-9970011", "בית אל", "קריית החינוך"),
)

#: (job, customer, status, what is in it, days since it was opened, total before VAT)
_JOBS = (
    ("J-2026-0141", "C-0101", "installed", [("W1", "חלון הזזה", 2400, 1500, 2),
                                            ("W2", "חלון ציר", 1000, 1200, 3),
                                            ("D1", "דלת הזזה למרפסת", 3200, 2300, 1)], 75, 48_600),
    ("J-2026-0148", "C-0103", "in_production", [("W1", "חלון הזזה", 1800, 1300, 4),
                                                ("W2", "חלון נטוי-נפתח", 800, 1100, 2),
                                                ("D1", "דלת הזזה למרפסת", 3600, 2400, 1)], 34, 62_400),
    ("J-2026-0152", "C-0102", "won", [(f"W{n}", "חלון הזזה", 1500, 1300, 8) for n in range(1, 4)]
                                     + [("D1", "דלת הזזה למרפסת", 2800, 2200, 8)], 21, 236_000),
    ("J-2026-0155", "C-0104", "won", [("W1", "חלון ציר", 1100, 1300, 3),
                                      ("D1", "דלת כניסה", 1000, 2200, 1)], 12, 31_800),
    ("J-2026-0157", "C-0105", "quoted", [("W1", "חזית מסחרית", 4200, 2800, 2),
                                         ("W2", "חלון נטוי-נפתח", 1200, 1400, 12)], 9, 184_500),
    ("J-2026-0159", "C-0106", "quoted", [("W1", "חלון הזזה", 2000, 1400, 3),
                                         ("W2", "חלון ציר", 900, 1100, 2)], 6, 27_900),
    ("J-2026-0160", "C-0107", "quoted", [("D1", "הרמה והזזה", 4500, 2400, 1)], 4, 58_000),
    ("J-2026-0162", "C-0108", "enquiry", [("W1", "חלון הזזה", 1600, 1200, 24)], 2, 0),
    ("J-2026-0128", "C-0106", "installed", [("W1", "חלון הזזה", 2200, 1400, 3),
                                            ("W2", "חלון ציר", 900, 1200, 2)], 120, 29_400),
    ("J-2026-0131", "C-0107", "lost", [("W1", "חלון הזזה", 1800, 1400, 4)], 100, 24_800),
    ("J-2026-0136", "C-0104", "lost", [("D1", "דלת כניסה", 1000, 2200, 1)], 90, 14_500),
    ("J-2026-0163", "C-0103", "enquiry", [("W1", "חלון ציר", 600, 600, 1)], 1, 0),
)


#: The showroom shop's estimating rates (System ← operator): ₪/kg of profile,
#: ₪/m² of glass, ₪ a hardware set, ₪/m of gasket, ₪ a workshop hour.
SHOWROOM_RATES = {"profile": 58.0, "glass_m2": 240.0, "hardware": 120.0,
                  "gasket_m": 6.0, "labour_hour": 150.0}


def showroom_dir() -> Path:
    """Beside the shop's documents, never inside its data folder."""
    from .ui.widgets import documents_dir

    return Path(documents_dir()) / "ProfileOS הדגמה"


def is_showroom() -> bool:
    return os.environ.get(ENV) == "1"


def _opening(mark: str, kind: str, width: float, height: float, quantity: int,
             system_id: str) -> Any:
    from .library import search_openings
    from .quoting.estimate import opening_from_preset

    found = search_openings(f"{kind} {width:.0f}x{height:.0f}", limit=1)
    if not found:
        found = search_openings(kind, limit=1)
    opening = opening_from_preset(found[0], name=mark)
    opening.width, opening.height = float(width), float(height)
    opening.reference = mark
    opening.quantity = quantity
    opening.system_id = system_id
    return opening


def build(folder: Path, *, today: date | None = None) -> Path:
    """Fill ``folder`` with the showroom shop. Returns its data folder.

    Writes only under ``folder``: the caller points the settings there first.
    """
    from .core.config import get_settings
    from .elements.model import ElementSchedule
    from .erp.collection import Cheque, default_cheques
    from .projects import (
        JobFile, JobStatus, MaterialOrder, Payment, PaymentMethod, default_customers,
        default_store,
    )
    from .projects.agenda import Appointment, VisitKind, default_agenda
    from .projects.blindframes import record_check, record_installed, set_two_stage
    from .projects.followups import Kind, Task, default_tasks
    from .projects.model import Customer, Snag
    from .service.model import ServiceCall, Symptom
    from .service.register import default_register

    today = today or date.today()
    data = Path(get_settings().data_dir)
    folder = Path(folder)
    # Only ever into an empty showroom folder whose data folder is the one in
    # force: never over a shop's books, never twice over the same folder.
    if not is_showroom():
        raise RuntimeError("a showroom is built only in a showroom window's own folder")
    if data.resolve() != (folder / "data").resolve():
        raise RuntimeError("the showroom is built only in its own folder")
    # (The settings may already have made empty working folders in it.)
    if data.exists() and (any(data.glob("*.json")) or (data / "jobs").exists()):
        raise RuntimeError("the showroom folder already holds records — nothing was written")
    data.mkdir(parents=True, exist_ok=True)
    system = "klil-7300"

    # The showroom shop's own estimating rates — its own, as any shop enters
    # them on the System page — so every price below comes out of the same
    # engine the quotation page uses, and the pages agree with one another.
    from .core.config import save_settings

    settings = get_settings()
    settings.estimate_rates = dict(SHOWROOM_RATES)
    # A sample shop's own name — never the real shop's that opened the window.
    settings.brand_id = "custom"
    settings.company = {"name": "אלומיניום לדוגמה", "tagline": "מפעל הדגמה · נתונים לדוגמה בלבד"}
    settings.onboarded = True
    # The sample shop: four people, a 44-hour week; profiles and glass in a
    # week and a half.
    settings.workshop_hours_per_week = 176.0
    settings.material_lead_working_days = 8
    settings.payment_plan = {"signing": 30.0, "before_install": 50.0, "handover": 20.0}
    save_settings(settings)
    from .quoting.editor import QuoteDraft
    from .quoting.rates import shop_labour, shop_rates

    hours_of: dict[int, dict[str, float]] = {}

    def priced(openings: list[Any]) -> float:
        draft = QuoteDraft.start(openings, system_id="generic",
                                 fallback_rates=shop_rates(), labour=shop_labour())
        draft.set_margin(25.0)
        # The workshop hours the norms give, kept on the job as a quotation
        # does — what "when can we promise?" counts the queue in.
        from .quoting.labour_learning import norm_hours

        hours_of[id(openings)] = norm_hours(draft.variant().builds)
        return round(draft.totals()["net"], -2)

    customers = {cid: Customer(customer_id=cid, name=name, phone=phone, city=city,
                               address=address)
                 for cid, name, phone, city, address in _CUSTOMERS}
    default_customers().save_all(customers.values())

    store = default_store()
    order = [JobStatus.ENQUIRY, JobStatus.QUOTED, JobStatus.WON, JobStatus.IN_PRODUCTION,
             JobStatus.INSTALLED]
    jobs: dict[str, Any] = {}
    for job_id, cid, status, openings, age, net in _JOBS:
        customer = customers[cid]
        opened = today - timedelta(days=age)
        job = JobFile(job_id=job_id, name=f"{customer.name} — {customer.city}",
                      customer_id=cid, customer_name=customer.name,
                      site_address=f"{customer.address}, {customer.city}", system_id=system,
                      created=opened.isoformat(), source="המלצה" if age % 2 else "גוגל")
        job.schedule = ElementSchedule(name=job.name, system_id=system, openings=[
            _opening(mark, kind, w, h, q, system) for mark, kind, w, h, q in openings])
        target = JobStatus(status)
        if net:
            net = priced(job.schedule.openings)
            job.norm_hours = hours_of.get(id(job.schedule.openings), {})
        if target is JobStatus.LOST:
            job.record_quote(float(net))
            job.quoted_on = (opened + timedelta(days=2)).isoformat()
            job.advance(JobStatus.QUOTED, "הדגמה")
            job.lost_reason = "מחיר"
            job.advance(JobStatus.LOST, "הדגמה")
            _backdate(job, opened, today)
            jobs[job_id] = job
            continue
        for step in order[1:order.index(target) + 1]:
            if step is JobStatus.QUOTED and net:
                job.record_quote(float(net))
                job.quoted_on = (opened + timedelta(days=2)).isoformat()
            job.advance(step, "הדגמה")
        _backdate(job, opened, today)
        if net and not job.quote_total:
            job.record_quote(float(net))
        if target in (JobStatus.WON, JobStatus.IN_PRODUCTION, JobStatus.INSTALLED):
            job.due_date = (today + timedelta(days=max(5, 40 - age))).isoformat()
        jobs[job_id] = job

    # Money: a deposit by transfer, cheques for the rest.
    drawer = default_cheques()
    banks = ("לאומי", "הפועלים", "מזרחי טפחות", "דיסקונט")
    number = 4410
    for index, (job_id, job) in enumerate(jobs.items()):
        if job.status not in (JobStatus.WON, JobStatus.IN_PRODUCTION, JobStatus.INSTALLED):
            continue
        gross = round(job.quote_total * 1.18)
        deposit = round(gross * 0.3, -2)
        job.payments.append(Payment(amount=deposit, method=PaymentMethod.TRANSFER,
                                    on=(today - timedelta(days=10 + index)).isoformat(),
                                    reference="מקדמה"))
        rest = gross - deposit
        for month in range(3):
            if job_id == "J-2026-0128" and month == 2:
                continue                      # the last third still owed after handover
            number += 1
            due = today + timedelta(days=30 * month - 20 + index * 3)
            part = round(rest / 3) if month < 2 else rest - 2 * round(rest / 3)
            cheque = Cheque(customer=job.customer_name, amount=part, due=due,
                            received=today - timedelta(days=8), bank=banks[index % 4],
                            number=f"{number:07d}", job_id=job_id)
            if job_id == "J-2026-0141" and month == 1:
                # The second of the plan came back: the job is owed that again.
                cheque.due = today - timedelta(days=6)
                drawer.add(cheque)
                cheque.deposit(today - timedelta(days=6))
                cheque.bounce(today - timedelta(days=3), "אין כיסוי מספיק")
                continue
            if job.status is JobStatus.INSTALLED and month == 0:
                # The first of the plan, already in the bank: taken a month
                # back, due two weeks ago, cleared two days after — never a
                # date still to come.
                cheque.received = today - timedelta(days=40)
                cheque.due = today - timedelta(days=14 + index)
                drawer.add(cheque)
                cheque.deposit(cheque.due)
                cheque.clear(cheque.due + timedelta(days=2))
                continue
            drawer.add(cheque)
    supplier = Cheque(customer="קליל — אספקת פרופילים", amount=38_400,
                      due=today + timedelta(days=9), number="0000612", outgoing=True)
    drawer.add(supplier)
    drawer.save()

    # The building on two stages: blind frames in, waiting on the plaster.
    building = jobs["J-2026-0152"]
    set_two_stage(building, True)
    marks = [opening.reference for opening in building.schedule.openings]
    record_installed(building, marks, by="צוות א׳", level_mark="קו המטר של הקבלן",
                     on=today - timedelta(days=38))
    record_check(building, marks[:2], ok=True, on=today - timedelta(days=2))
    record_check(building, [marks[2]], ok=False, note="טיח בתוך המשקוף בקומה ב׳",
                 on=today - timedelta(days=2))
    # Orders that were really placed: the profiles of the job, line by line,
    # as the material-order page would have sent them.
    from .projects.materials import propose, to_order

    def placed(job: Any, days_ago: int) -> Any:
        try:
            lines = [line for line in propose(job).lines if line.unit == "bar"]
            order = to_order(lines, supplier="קליל")
        except Exception:  # noqa: BLE001 - a sample without lines is still a sample
            order = MaterialOrder(supplier="קליל")
        order.ordered_on = (today - timedelta(days=days_ago)).isoformat()
        return order

    building.material_orders.append(placed(building, 4))
    production = jobs["J-2026-0148"]
    production.material_orders.append(placed(production, 20))
    jobs["J-2026-0141"].snags.append(Snag(description="ידית בחדר הילדים נתקעת"))

    for job in jobs.values():
        store.save(job)

    # The shop floor: the job in production, part cut and assembled.
    from .mes.store import save_work_order
    from .mes.tracking import Stage, work_order_from_builds
    from .projects.materials import build_job

    builds, _problems = build_job(production)
    floor = work_order_from_builds(builds, project_id=production.job_id, name=production.name)
    for count, item in enumerate(floor.items):
        if count % 3 == 2:
            continue
        floor.scan(item.item_id, Stage.CUT, operator="משה", station="מסור")
        if count % 2 == 0:
            floor.scan(item.item_id, Stage.MACHINED, operator="משה", station="CNC")
    save_work_order(floor, production.job_id, store)

    # The sample shop's supplier folder, under watch: the agents' card shows
    # a check that ran, not an empty promise.
    from .catalogue.watch import Kind as WatchKind
    from .catalogue.watch import check_all, default_watch

    supplier_folder = Path(folder) / "ספקים" / "קליל"
    supplier_folder.mkdir(parents=True, exist_ok=True)
    try:
        watch = default_watch()
        watch.add(WatchKind.FOLDER, str(supplier_folder), supplier="קליל")
        watch.save()
        check_all(only_due=False)
    except Exception:  # noqa: BLE001 - the showroom stands without its watch
        pass

    agenda = default_agenda()
    # Visits on the shop's working days only: nobody installs on Shabbat.
    from .projects.agenda import next_working_day

    first = today if today.weekday() not in (4, 5) else next_working_day(today)
    second = next_working_day(first)
    for visit in (
        Appointment(on=first, time="07:30", kind=VisitKind.INSTALLATION,
                    customer_name="דנה ואבי לוין", job_id="J-2026-0155",
                    address="רחוב התאנה 8, כוכב יעקב", crew="צוות א׳"),
        Appointment(on=first, time="13:00", kind=VisitKind.SURVEY,
                    customer_name="מוסדות חינוך ההר", job_id="J-2026-0162",
                    address="קריית החינוך, בית אל", crew="צוות ב׳"),
        Appointment(on=second, time="08:00", kind=VisitKind.INSTALLATION,
                    customer_name="משפחת ברק", job_id="J-2026-0148",
                    address="רחוב הארזים 4, בית אל", crew="צוות א׳"),
        # Booked by someone else on the phone: the same crew, the same day —
        # the board and the home page say so (part of what the showroom shows).
        Appointment(on=second, time="12:00", kind=VisitKind.BLIND_FRAMES,
                    customer_name="מוסדות חינוך ההר", job_id="J-2026-0152",
                    address="קריית החינוך, בית אל", crew="צוות א׳"),
        Appointment(on=next_working_day(second), time="09:00", kind=VisitKind.SERVICE,
                    customer_name="משפחת אורן", job_id="J-2026-0141",
                    address="רחוב הגפן 12, עפרה", crew="יוסי"),
    ):
        agenda.add(visit)
    agenda.save()

    tasks = default_tasks()
    for task in (
        Task(kind=Kind.CHASE_QUOTE, what="לשאול אם יש החלטה על החזית", about="job:J-2026-0157",
             subject_name="מרכז רפואי הגבעה", due=today - timedelta(days=1), assigned_to="אבי"),
        Task(kind=Kind.CHASE_QUOTE, what="להתקשר לגבי ההצעה", about="job:J-2026-0159",
             subject_name="משפחת שגיא", due=today, assigned_to="אבי"),
        Task(kind=Kind.CHASE_PAYMENT, what="צ׳ק שחזר — לבקש צ׳ק חדש", about="job:J-2026-0141",
             subject_name="משפחת אורן", due=today, assigned_to="אבי"),
    ):
        tasks.add(task, save=False)
    tasks.save()

    register = default_register()
    register.add(ServiceCall(job_id="J-2026-0141", customer_name="משפחת אורן",
                             element_name="W2", symptom=Symptom.HANDLE,
                             description="הידית בחדר הילדים נתקעת בסגירה",
                             delivered=today - timedelta(days=20), phone="052-4410023",
                             site="רחוב הגפן 12, עפרה"))
    register.save()

    # The showroom's own settings and a backup of it, so the home page shows
    # the shop's day and not the showroom's setup.
    from .core.backup import write_backup
    from .core.config import save_settings

    settings = get_settings()
    settings.withholding_certificate_until = (today + timedelta(days=210)).isoformat()
    settings.books_certificate_until = (today + timedelta(days=210)).isoformat()
    settings.backup_folder = Path(folder) / "backups"
    save_settings(settings)
    write_backup(settings.backup_folder)
    from .core.storage import write_json

    write_json(folder / MARKER, {"built_on": today.isoformat(), "open_job": production.job_id})
    return data


def _backdate(job: Any, opened: date, today: date) -> None:
    """Each step of the job's story on its own day, between the day it was
    opened and today — not all at the moment the showroom was built."""
    from datetime import datetime

    steps = len(job.history)
    if not steps:
        return
    span = max((today - opened).days - 1, steps)
    for index, event in enumerate(job.history):
        day = opened + timedelta(days=round(span * (index + 1) / (steps + 1)))
        event.at = datetime.combine(min(day, today), datetime.min.time()).replace(
            hour=10).isoformat(timespec="seconds")
    job.created = opened.isoformat()
    job.updated = job.history[-1].at[:10]


def _prepare(folder: Path, today: date) -> bool:
    """Whether the showroom must be built. One built today is opened as it
    is; an older one (ours: it has the marker) is replaced, so its "today"
    is today; a folder without the marker is never deleted — it is moved
    aside and a fresh showroom is built."""
    import json
    import shutil
    from datetime import datetime

    marker = folder / MARKER
    if marker.is_file():
        try:
            built = json.loads(marker.read_text(encoding="utf-8")).get("built_on", "")
        except (OSError, ValueError):
            built = ""
        if built == today.isoformat():
            return False
        old = folder.with_name(folder.name + " (ישן)")
        if old.exists() and (old / MARKER).is_file():
            shutil.rmtree(old)
        if not old.exists():
            folder.rename(old)
            return True
    if folder.exists() and any(folder.iterdir()):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        folder.rename(folder.with_name(f"{folder.name} (לא הושלם {stamp})"))
    return True


def showcase_job() -> str:
    """The job a showroom window opens on, so its design, 3D, drawings and
    shop-floor pages have something on them from the first click."""
    from .core.config import get_settings
    from .core.storage import read_json

    try:
        marker = read_json(get_settings().data_dir.parent / MARKER, default=None)
    except Exception:  # noqa: BLE001 - no marker, no job opened
        return ""
    return str((marker or {}).get("open_job", "")) if isinstance(marker, dict) else ""


def open_showroom(folder: Path | None = None) -> subprocess.Popen:
    """Build the showroom if it is not there, and open it in a window of its
    own — the shop's window stays as it is, on the shop's own data."""
    folder = Path(folder or showroom_dir())
    env = dict(os.environ)
    env["PROFILEOS_DATA_DIR"] = str(folder / "data")
    env["PROFILEOS_CONFIG_DIR"] = str(folder / "config")
    env[ENV] = "1"
    # The shop's own window already runs under the update launcher; a second
    # launcher would wait on its lock. The showroom installs nothing.
    env["PROFILEOS_NO_LAUNCHER"] = "1"
    fresh = _prepare(folder, date.today())
    folder.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, "-m", "profileos.showroom"] + (["--build"] if fresh else [])
    # What the window says if it fails to open, kept where it can be read.
    log = open(folder / "showroom.log", "w", encoding="utf-8")  # noqa: SIM115
    process = subprocess.Popen(args, env=env, stdout=log, stderr=subprocess.STDOUT,
                               cwd=str(Path(__file__).resolve().parents[1]))
    process.log_path = folder / "showroom.log"  # type: ignore[attr-defined]
    return process


def main(argv: list[str]) -> int:
    """``python -m profileos.showroom [--build]``: the window, on the showroom
    folder the environment names."""
    if not is_showroom():
        print("run through open_showroom(): the showroom needs its own folder")
        return 2
    if "--build" in argv:
        from .core.config import get_settings

        build(Path(get_settings().data_dir).parent)
    from .ui.app import run

    return run()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
