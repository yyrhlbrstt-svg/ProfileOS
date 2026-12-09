"""The getting-to-know-you questionnaire: who the shop is, in its own words.

A program set up by guesswork quotes by guesswork. Eight short steps ask what
a new shop is never asked anywhere else in the program — which series it
cuts, whom it buys from, how many people stand in the workshop, how it is
paid — and three things follow from the answers:

* the settings a figure can set are set (the workshop's weekly hours, the
  material wait, the payment stages, the saw's kerf, the bar length), each
  only when it was answered, never over an answer with a default;
* a summary in Hebrew — the answers, and what this shop should do next in the
  program, worked out from the answers and from what is already loaded
  (a supplier named without a price list, an invoicing program not linked);
* that summary as a file in Documents, to send to whoever helps set it up.

Answers are kept in ``shop_profile.json`` through :mod:`core.storage`, so an
unfinished questionnaire is picked up where it was left. Nothing is invented:
a question not answered stays unanswered, in the summary too.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

#: Kinds of answer: one line, a paragraph, one of, any of, a number.
TEXT, LONG, CHOICE, MULTI, NUMBER = "text", "long", "choice", "multi", "number"


@dataclass(frozen=True)
class Question:
    key: str
    label: str
    kind: str = TEXT
    options: tuple[str, ...] = ()
    hint: str = ""
    #: For a number: its unit as shown, and the range it may take.
    unit: str = ""
    low: float = 0.0
    high: float = 1_000_000.0


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    why: str
    questions: tuple[Question, ...] = field(default_factory=tuple)


def _makers() -> tuple[str, ...]:
    try:
        from .systems.israel import MANUFACTURERS

        return tuple(m.hebrew for m in MANUFACTURERS if m.country == "IL") + tuple(
            m.hebrew for m in MANUFACTURERS if m.country != "IL")[:4] + ("אחר",)
    except Exception:  # noqa: BLE001 - the question is still asked, as text
        return ("אחר",)


SECTIONS: tuple[Section, ...] = (
    Section("business", "העסק", "כדי שכל הצעה, חשבון והודעה יצאו בשם שלכם ובשפה שלכם.", (
        Question("name", "שם העסק", hint='כפי שיודפס בהצעה — למשל: אלומיניום הגליל בע"מ'),
        Question("registration_number", "ח.פ. / ע.מ."),
        Question("city", "עיר"),
        Question("phone", "טלפון המשרד"),
        Question("owner_phone", "נייד לוואטסאפ", hint="אליו מגיעות התראות והסיכום היומי"),
        Question("email", "אימייל"),
        Question("products", "מה אתם מייצרים", MULTI, (
            "חלונות", "דלתות", "ויטרינות וחזיתות", "קירות מסך", "תריסים", "רשתות",
            "פרגולות", "מעקות", "מחיצות משרדים", "סקיילייטים")),
        Question("customers", "מי הלקוחות", MULTI, (
            "פרטיים", "קבלנים", "אדריכלים ומעצבים", "מוסדות ומכרזים")),
        Question("jobs_per_month", "כמה עבודות בחודש", CHOICE, (
            "עד 5", "6–15", "16–40", "יותר מ־40")),
    )),
    Section("series", "סדרות וספקים", "כדי שהמידות, החיתוך והמחירים יבואו מהקטלוג של הספק — לא מהערכה.", (
        Question("profile_suppliers", "מאיזה ספקי פרופילים קונים", MULTI, _makers()),
        Question("series", "הסדרות שעובדים איתן הכי הרבה", LONG,
                 hint="שורה לכל סדרה — למשל: קליל 7300 הזזה, קליל 4300 ציר"),
        Question("glass_supplier", "ספק הזכוכית"),
        Question("hardware_supplier", "ספק הפרזול"),
        Question("price_list_form", "באיזו צורה מגיע המחירון מהספק", CHOICE, (
            "קובץ Excel", "קובץ PDF", "על נייר / בטלפון", "אין מחירון קבוע")),
        Question("discount", "הנחה ממחירון הספק", NUMBER, unit="%", high=90.0),
        Question("bar_length", "אורך מוט שמזמינים", NUMBER, unit="מ״מ", low=0.0, high=8000.0,
                 hint="ברוב הסדרות ⁦6000⁩ או ⁦6500⁩"),
        Question("colours", "הגוונים הנפוצים", hint="למשל: לבן ⁦9016⁩, אפור אנתרציט, ברונזה"),
    )),
    Section("pricing", "תמחור והצעות", "כדי שהצעת המחיר תחושב כמו שאתם מתמחרים — ותצא בדרך שלכם.", (
        Question("quote_method", "איך מתמחרים היום", CHOICE, (
            "לפי מ״ר", "לפי פריט", "לפי חומר ושעות עבודה", "בטבלת Excel")),
        Question("labour_hour", "עלות שעת עבודה במפעל", NUMBER, unit="₪", high=1000.0),
        Question("shutter_m2", "תריס — מחיר למ״ר כולל הכול", NUMBER, unit="₪", high=10000.0),
        Question("screen_m2", "רשת — מחיר למ״ר כולל הכול", NUMBER, unit="₪", high=10000.0),
        Question("sill_m", "אדן — מחיר למטר", NUMBER, unit="₪", high=5000.0),
        Question("margin", "רווח שמכוונים אליו", NUMBER, unit="%", high=200.0),
        Question("quote_valid_days", "כמה ימים הצעה בתוקף", NUMBER, unit="ימים", high=365.0),
        Question("quote_channel", "איך שולחים הצעה ללקוח", MULTI, (
            "וואטסאפ", "אימייל", "מודפסת", "פגישה אצל הלקוח")),
    )),
    Section("workshop", "המפעל", "כדי לתת ללקוח תאריך אמיתי, ולחתוך עם כמה שפחות פחת.", (
        Question("workers", "כמה עובדים במפעל (בלי צוותי התקנה)", NUMBER, unit="עובדים", high=200.0),
        Question("hours_per_worker", "שעות עבודה לעובד בשבוע", NUMBER, unit="שעות", high=80.0,
                 hint="בדרך כלל ⁦42⁩–⁦45⁩"),
        Question("material_days", "כמה ימי עבודה לוקח לחומר להגיע", NUMBER, unit="ימים", high=120.0),
        Question("machines", "המכונות במפעל", MULTI, (
            "מסור כפול ראש", "מסור ראש אחד", "מרכז עיבוד CNC", "מכונת קופינג",
            "מכבש פינות", "מכונת שטנץ", "תנור צבע")),
        Question("kerf", "עובי להב המסור", NUMBER, unit="מ״מ", high=10.0, hint="בדרך כלל ⁦3⁩–⁦4.5⁩"),
        Question("min_remnant", "שארית שמורה במדף מאורך של", NUMBER, unit="מ״מ", high=3000.0),
        Question("labels", "מדביקים מדבקה על כל חלק?", CHOICE, ("כן", "לא", "רוצים להתחיל")),
    )),
    Section("install", "מדידה והתקנה", "כדי שכל יום התקנה ייצא מוכן — בלי נסיעה מיותרת.", (
        Question("crews", "כמה צוותי התקנה", NUMBER, unit="צוותים", high=30.0),
        Question("crew_size", "אנשים בצוות", NUMBER, unit="אנשים", high=10.0),
        Question("measure", "מי מודד באתר", CHOICE, (
            "אני (הבעלים)", "מודד קבוע", "צוות ההתקנה", "הלקוח / האדריכל")),
        Question("blind_frames", "מתקינים משקוף עיוור לפני החלונות?", CHOICE, (
            "תמיד", "לפעמים", "אף פעם")),
        Question("crane", "כמה פעמים צריך מנוף", CHOICE, ("כמעט אף פעם", "לפעמים", "בהרבה עבודות")),
    )),
    Section("money", "כסף וגבייה", "כדי שכל שקל שמגיע לכם ייגבה בזמן — ושלא תצטרכו לזכור.", (
        Question("pay_signing", "אחוז בחתימה", NUMBER, unit="%", high=100.0),
        Question("pay_before_install", "אחוז לפני התקנה", NUMBER, unit="%", high=100.0),
        Question("pay_handover", "אחוז במסירה", NUMBER, unit="%", high=100.0),
        Question("pay_methods", "איך משלמים לכם", MULTI, (
            "צ׳קים", "העברה בנקאית", "כרטיס אשראי", "ביט / פייבוקס", "מזומן")),
        Question("invoicing", "תוכנת החשבוניות", CHOICE, (
            "Morning (חשבונית ירוקה)", "iCount", "רווחית", "חשבשבת", "רואה החשבון מפיק",
            "אחר")),
        Question("payment_note", "פרטי תשלום ללקוח", LONG,
                 hint="יופיעו בהודעת היתרה — בנק, סניף, חשבון, ביט"),
    )),
    Section("service", "שירות ואחריות", "כדי שלקוח שחוזר אחרי שנה יקבל תשובה — ושלקוח מרוצה ימליץ.", (
        Question("warranty_years", "כמה שנות אחריות", NUMBER, unit="שנים", high=30.0),
        Question("review_link", "קישור לביקורת בגוגל", hint="נשלח ללקוח מרוצה אחרי המסירה"),
        Question("service_calls", "כמה קריאות שירות בחודש", CHOICE, (
            "כמעט אין", "1–5", "6–15", "יותר מ־15")),
    )),
    Section("goals", "מה הכי חשוב לכם", "כדי שנתחיל ממה שחוסך לכם הכי הרבה זמן וכסף.", (
        Question("pains", "מה הכי מציק היום", MULTI, (
            "הצעות מחיר לוקחות יותר מדי זמן", "טעויות במידות ובחיתוך", "חומר שחסר או מגיע מאוחר",
            "פחת ושאריות", "גבייה וצ׳קים", "תיאום מדידות והתקנות", "מעקב אחרי לקוחות שלא חזרו",
            "לא יודעים אם עבודה הרוויחה")),
        Question("users", "מי יעבוד בתוכנה", MULTI, (
            "אני", "המשרד", "המפעל (מחשב או טאבלט)", "צוותי ההתקנה (טלפון)")),
        Question("wish", "מה הייתם רוצים שהתוכנה תעשה בשבילכם", LONG),
    )),
)

QUESTIONS: dict[str, Question] = {q.key: q for s in SECTIONS for q in s.questions}


# --------------------------------------------------------------------------- #
# Answers: kept, read, counted
# --------------------------------------------------------------------------- #
def profile_path() -> Path:
    from .core.config import get_settings

    return Path(get_settings().data_dir) / "shop_profile.json"


def load_answers(path: Path | None = None) -> dict[str, Any]:
    """The answers so far. A damaged file raises, never reads as empty."""
    from .core.storage import read_json

    raw = read_json(path or profile_path(), default=None)
    if not isinstance(raw, dict):
        return {}
    answers = raw.get("answers", raw)
    return {k: v for k, v in answers.items() if k in QUESTIONS} if isinstance(answers, dict) else {}


def save_answers(answers: dict[str, Any], *, finished: bool = False,
                 path: Path | None = None) -> None:
    from .core.storage import write_json

    kept = {k: v for k, v in answers.items() if k in QUESTIONS and answered(v)}
    payload: dict[str, Any] = {"answers": kept, "updated": date.today().isoformat()}
    if finished:
        payload["finished"] = date.today().isoformat()
    write_json(path or profile_path(), payload)


def is_finished(path: Path | None = None) -> bool:
    from .core.storage import read_json

    try:
        raw = read_json(path or profile_path(), default=None)
    except Exception:  # noqa: BLE001 - unknown is "not finished": asked again
        return False
    return isinstance(raw, dict) and bool(raw.get("finished"))


def answered(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, (list, tuple, set)):
        return bool(value)
    if isinstance(value, (int, float)):
        return value > 0
    return bool(str(value).strip())


def progress(answers: dict[str, Any]) -> tuple[int, int]:
    return sum(1 for key in QUESTIONS if answered(answers.get(key))), len(QUESTIONS)


# --------------------------------------------------------------------------- #
# What the answers set
# --------------------------------------------------------------------------- #
def _number(answers: dict[str, Any], key: str) -> float:
    try:
        value = float(answers.get(key) or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return value if value > 0 else 0.0


def apply_to_settings(answers: dict[str, Any], settings: Any) -> list[str]:
    """Set what the answers say, and only that. Returns what was set, in Hebrew."""
    done: list[str] = []
    company = dict(getattr(settings, "company", {}) or {})
    for key in ("name", "registration_number", "city", "phone", "email"):
        if answered(answers.get(key)):
            company[key] = str(answers[key]).strip()
    if company != dict(getattr(settings, "company", {}) or {}):
        settings.company = company
        if company.get("name"):
            settings.brand_id = "custom"
        done.append("פרטי העסק")
    if answered(answers.get("owner_phone")):
        settings.owner_phone = str(answers["owner_phone"]).strip()
        done.append("הנייד לוואטסאפ")
    workers, hours = _number(answers, "workers"), _number(answers, "hours_per_worker")
    if workers and hours:
        settings.workshop_hours_per_week = round(workers * hours, 1)
        done.append(f"שעות המפעל בשבוע: ⁦{settings.workshop_hours_per_week:g}⁩")
    if _number(answers, "material_days"):
        settings.material_lead_working_days = int(round(_number(answers, "material_days")))
        done.append(f"זמן הגעת חומר: ⁦{settings.material_lead_working_days}⁩ ימי עבודה")
    if _number(answers, "kerf"):
        settings.nesting.kerf_mm = _number(answers, "kerf")
        done.append(f"עובי להב: ⁦{settings.nesting.kerf_mm:g}⁩ מ״מ")
    if _number(answers, "min_remnant"):
        settings.nesting.min_reusable_remnant_mm = _number(answers, "min_remnant")
        done.append(f"שארית למדף מ־⁦{settings.nesting.min_reusable_remnant_mm:g}⁩ מ״מ")
    bar = _number(answers, "bar_length")
    if bar >= 1000:
        lengths = [bar] + [length for length in settings.nesting.stock_lengths_mm if length != bar]
        settings.nesting.stock_lengths_mm = lengths
        done.append(f"אורך מוט: ⁦{bar:g}⁩ מ״מ")
    stages = {"signing": _number(answers, "pay_signing"),
              "before_install": _number(answers, "pay_before_install"),
              "handover": _number(answers, "pay_handover")}
    if any(stages.values()) and abs(sum(stages.values()) - 100.0) < 0.5:
        settings.payment_plan = {k: v for k, v in stages.items() if v > 0}
        done.append("שלבי התשלום: " + " / ".join(f"⁦{v:g}%⁩" for v in stages.values()))
    if answered(answers.get("payment_note")):
        settings.payment_note = str(answers["payment_note"]).strip()
        done.append("פרטי התשלום ללקוח")
    if answered(answers.get("review_link")):
        settings.review_link = str(answers["review_link"]).strip()
        done.append("קישור הביקורת")
    rates = dict(getattr(settings, "estimate_rates", {}) or {})
    for key in ("labour_hour", "shutter_m2", "screen_m2", "sill_m"):
        if _number(answers, key):
            rates[key] = _number(answers, key)
    if rates != dict(getattr(settings, "estimate_rates", {}) or {}):
        settings.estimate_rates = rates
        done.append("תעריפי המפעל")
    return done


def stage_problem(answers: dict[str, Any]) -> str:
    """The payment stages, when given, add up to 100 — or it is said."""
    stages = [_number(answers, k) for k in ("pay_signing", "pay_before_install", "pay_handover")]
    if any(stages) and abs(sum(stages) - 100.0) >= 0.5:
        return f"אחוזי התשלום מסתכמים ב־⁦{sum(stages):g}%⁩ ולא ב־⁦100%⁩ — הם לא נשמרו כשלבי תשלום."
    return ""


# --------------------------------------------------------------------------- #
# What to do next, for this shop
# --------------------------------------------------------------------------- #
def _price_list_suppliers() -> list[str]:
    try:
        from .quoting.suppliers import all_suppliers

        return [s.name for s in all_suppliers()]
    except Exception:  # noqa: BLE001 - none known: every supplier is "to load"
        return []


def _invoicing_linked() -> bool:
    try:
        from .erp.morning import load_account

        return bool(load_account().ready)
    except Exception:  # noqa: BLE001 - unknown is "not linked"
        return False


#: A pain, and where the program answers it.
_ANSWERS_TO_PAINS = {
    "הצעות מחיר לוקחות יותר מדי זמן":
        "הצעה מהירה: Ctrl+E בכל מסך — מידות ופתיחה, ומחיר לפי התעריפים שלכם בתוך דקה.",
    "טעויות במידות ובחיתוך":
        "מדידה באתר בטאבלט, והשוואה אוטומטית מול ההצעה לפני החיתוך (מסך ״מדידה באתר״).",
    "חומר שחסר או מגיע מאוחר":
        "הזמנת חומר מתוך הפרויקט, מחושבת במוטות שלמים, ושליחה לספק בוואטסאפ.",
    "פחת ושאריות":
        "אופטימיזציית חיתוך עם מדף שאריות — שארית שנשמרה נכנסת לחיתוך הבא.",
    "גבייה וצ׳קים":
        "מסך ״גבייה״: צ׳קים לפי תאריך, תזכורת יתרה בוואטסאפ, ושלבי תשלום לפני כל התקנה.",
    "תיאום מדידות והתקנות":
        "יומן התקנות עם בדיקת מוכנות יומיים לפני, ותזכורת ללקוח ערב קודם.",
    "מעקב אחרי לקוחות שלא חזרו":
        "״שווה לבדוק היום״ בדף הבית: הצעות שלא נענו, עם הודעת מעקב מוכנה.",
    "לא יודעים אם עבודה הרוויחה":
        "״חשבון הפרויקט״: חומר, שעות ותוספות מול מה שהוצע — רווח אמיתי לכל עבודה.",
}


def next_steps(answers: dict[str, Any], *, loaded_suppliers: list[str] | None = None,
               invoicing_linked: bool | None = None) -> list[str]:
    """What this shop should do next in the program, from its own answers."""
    steps: list[str] = []
    loaded = loaded_suppliers if loaded_suppliers is not None else _price_list_suppliers()
    loaded_text = " ".join(loaded)
    for maker in answers.get("profile_suppliers") or []:
        if maker == "אחר":
            continue
        if maker not in loaded_text:
            how = {"קובץ Excel": "טענו את קובץ ה־Excel", "קובץ PDF": "העבירו את טבלת ה־PDF ל־Excel וטענו"}\
                .get(str(answers.get("price_list_form", "")), "בקשו מהספק מחירון ב־Excel וטענו")
            steps.append(f"מחירון {maker}: {how} במסך ״קטלוג״ ← מחירוני ספקים. "
                         "בלי מחירון, ההצעה מתומחרת לפי התעריפים שלכם בלבד.")
    if answered(answers.get("series")):
        names = [line.strip() for line in str(answers["series"]).splitlines() if line.strip()]
        steps.append("אשרו את נתוני הסדרות (" + ", ".join(names[:4])
                     + ") מהקטלוג של הספק — הניכויים והמידות לחיתוך יבואו מהם, לא מהערכה.")
    invoicing = str(answers.get("invoicing", ""))
    linked = _invoicing_linked() if invoicing_linked is None else invoicing_linked
    if invoicing.startswith("Morning") and not linked:
        steps.append("חברו את Morning במסך ״מערכת״ ← חיבורים — חשבונית תצא מהפרויקט בלחיצה, "
                     "ותמיד באישור שלכם.")
    elif invoicing and not invoicing.startswith("Morning"):
        steps.append(f"החשבוניות ב{invoicing}: חיבור ישיר יש כרגע רק ל־Morning — "
                     "בינתיים רשמו בפרויקט את מספר החשבונית שהופקה, והגבייה תעקוב אחריה.")
    if "צוותי ההתקנה (טלפון)" in (answers.get("users") or []) or \
            "המפעל (מחשב או טאבלט)" in (answers.get("users") or []):
        steps.append("הפעילו ״גישה מהטלפון״ במסך ״מערכת״ ← טלפונים — סריקת חלקים במפעל "
                     "וחתימת מסירה באתר.")
    if not (_number(answers, "workers") and _number(answers, "hours_per_worker")):
        steps.append("בלי מספר העובדים ושעותיהם אין תאריך אספקה אמיתי — השלימו בשלב ״המפעל״.")
    if stage_problem(answers):
        steps.append(stage_problem(answers))
    for pain in answers.get("pains") or []:
        if pain in _ANSWERS_TO_PAINS:
            steps.append(f"{pain} → {_ANSWERS_TO_PAINS[pain]}")
    return steps


# --------------------------------------------------------------------------- #
# The summary
# --------------------------------------------------------------------------- #
def _said(value: Any, question: Question) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if question.kind == NUMBER:
        number = float(value)
        return f"⁦{number:g}⁩ {question.unit}".strip()
    # A paragraph answer on one line of the summary: "7300 הזזה; 4300 ציר".
    return "; ".join(line.strip() for line in str(value).splitlines() if line.strip())


def summary(answers: dict[str, Any], *, applied: list[str] | None = None,
            steps: list[str] | None = None) -> str:
    """The answers and what follows from them, as one Hebrew text."""
    done, total = progress(answers)
    name = str(answers.get("name") or "").strip() or "המפעל"
    lines = [f"שאלון היכרות — {name}", f"מולא ב־⁦{date.today():%d/%m/%Y}⁩ · "
             f"⁦{done}⁩ מתוך ⁦{total}⁩ שאלות נענו", ""]
    for section in SECTIONS:
        rows = [f"  • {q.label}: {_said(answers[q.key], q)}"
                for q in section.questions if answered(answers.get(q.key))]
        missing = [q.label for q in section.questions if not answered(answers.get(q.key))]
        lines.append(f"▪ {section.title}")
        lines += rows or ["  • (לא נענה)"]
        if rows and missing:
            lines.append("  לא נענה: " + ", ".join(missing))
        lines.append("")
    if applied:
        lines += ["▪ מה הוגדר בתוכנה מהתשובות"] + [f"  • {item}" for item in applied] + [""]
    steps = next_steps(answers) if steps is None else steps
    if steps:
        lines += ["▪ הצעדים הבאים"] + [f"  {i}. {s}" for i, s in enumerate(steps, 1)]
    return "\n".join(lines).rstrip() + "\n"


def write_summary(text: str, folder: Path, name: str = "") -> Path:
    """The summary as a file in ``folder`` (the person's Documents)."""
    from .core.storage import atomic_write_text

    safe = "".join(ch for ch in (name or "המפעל") if ch not in '\\/:*?"<>|').strip() or "המפעל"
    path = Path(folder) / f"שאלון היכרות — {safe}.txt"
    atomic_write_text(path, text)
    return path


__all__ = [
    "Question", "SECTIONS", "Section", "QUESTIONS", "apply_to_settings", "answered",
    "is_finished", "load_answers", "next_steps", "profile_path", "progress", "save_answers",
    "stage_problem", "summary", "write_summary",
]
