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
    """The makers an Israeli shop buys from: those held in stock here, by the
    directory's own flag — never by the order the list happens to be in."""
    try:
        from .systems.israel import MANUFACTURERS

        return tuple(m.hebrew for m in MANUFACTURERS if m.local_stock) + ("אחר",)
    except Exception:  # noqa: BLE001 - the question is still asked, as text
        return ("אחר",)


SECTIONS: tuple[Section, ...] = (
    Section("business", "העסק", "כדי שכל הצעת מחיר, חשבונית והודעה יצאו בשם העסק שלכם.", (
        Question("name", "שם העסק", hint='כפי שיודפס בהצעה — למשל: אלומיניום הגליל בע"מ'),
        Question("vat_status", "סוג העוסק", CHOICE, ("עוסק מורשה", "חברה בע״מ", "עוסק פטור"),
                 hint="נשמר לעיון — ההצעות עוד מחושבות כולל מע״מ"),
        Question("registration_number", "ח.פ. / ע.מ."),
        Question("address_line", "כתובת", hint="רחוב ומספר — כפי שיודפס בראש ההצעה"),
        Question("city", "עיר"),
        Question("phone", "טלפון המשרד"),
        Question("owner_phone", "נייד לוואטסאפ", hint="אליו מגיעות התראות והסיכום היומי"),
        Question("email", "אימייל"),
        Question("products", "מה אתם מייצרים", MULTI, (
            "חלונות", "דלתות", "חלונות ממ״ד", "ויטרינות וחזיתות", "קירות מסך", "תריסים",
            "רשתות", "פרגולות", "מעקות", "מחיצות משרדים", "סקיילייטים")),
        Question("customers", "מי הלקוחות שלכם", MULTI, (
            "פרטיים", "קבלנים", "אדריכלים ומעצבים", "מוסדות ומכרזים",
            "מתקינים אחרים (אספקה בלבד)")),
        Question("jobs_per_month", "כמה עבודות בחודש", CHOICE, (
            "עד ⁦5⁩", "⁦6–15⁩", "⁦16–40⁩", "יותר מ־⁦40⁩")),
        Question("units_per_month", "כמה פתחים (חלונות ודלתות) בחודש", NUMBER, unit="פתחים",
                 high=5000.0),
    )),
    Section("series", "סדרות וספקים", "כדי שהמידות, החיתוך והמחירים יבואו מהקטלוג של הספק — לא מהערכה.", (
        Question("profile_suppliers", "מאילו ספקים אתם קונים פרופילים", MULTI, _makers()),
        Question("series", "הסדרות שעובדים איתן הכי הרבה", LONG,
                 hint="שורה לכל סדרה: יצרן, מספר סדרה וסוג פתיחה — כפי שכתוב בקטלוג"),
        Question("thermal", "סדרות מבודדות (תרמיות)", CHOICE, (
            "כמעט אף פעם", "בחלק מהעבודות", "ברוב העבודות")),
        Question("price_list_form", "איך מגיע אליכם המחירון מהספק", CHOICE, (
            "קובץ Excel", "קובץ PDF", "על נייר / בטלפון", "אין מחירון קבוע")),
        Question("bar_lengths", "אורכי המוט שאתם מזמינים", TEXT,
                 hint="במ״מ, כפי שכתוב בהזמנה מהספק — אם יותר מאחד, עם פסיק"),
        Question("finish", "צבע הפרופילים", CHOICE, (
            "קונים צבוע או מאולגן מהמלאי", "שולחים לצביעה חיצונית", "צובעים במפעל", "גם וגם")),
        Question("colours", "הגוונים הנפוצים", hint="כפי שהם כתובים בהזמנה לספק"),
        Question("glass_supplier", "ספק הזכוכית"),
        Question("glazing", "הזכוכית", CHOICE, (
            "מזמינים לפי מידה ומזגגים במפעל", "מזמינים לפי מידה ומזגגים באתר",
            "הספק מזגג", "חותכים זכוכית במפעל")),
        Question("hardware_supplier", "ספק הפרזול"),
        Question("shutters_from", "תריסים", CHOICE, (
            "לא מייצרים", "מרכיבים במפעל", "קונים מוכן מיצרן תריסים")),
        Question("motor_share", "חלק התריסים עם מנוע", NUMBER, unit="%", high=100.0),
    )),
    Section("pricing", "תמחור והצעות", "כדי שהצעת המחיר תחושב כמו שאתם מתמחרים, ותישלח כמו שאתם רגילים.", (
        Question("quote_method", "איך מתמחרים היום", CHOICE, (
            "לפי מ״ר", "לפי פריט", "לפי חומר ושעות עבודה", "בטבלת Excel", "לפי כתב כמויות")),
        Question("vat_in_quote", "המחיר בהצעה ללקוח פרטי", CHOICE, (
            "כולל מע״מ", "לפני מע״מ (+ מע״מ)")),
        Question("labour_hour", "עלות שעת עבודה במפעל (שכר והוצאות, לפני רווח)", NUMBER,
                 unit="₪", high=1000.0),
        Question("shutter_m2", "תריס מותקן — מחיר למ״ר", NUMBER, unit="₪", high=10000.0,
                 hint="כולל חומר, הרכבה והתקנה; מנוע — אם כלול אצלכם במחיר"),
        Question("screen_m2", "רשת מותקנת — מחיר למ״ר", NUMBER, unit="₪", high=10000.0),
        Question("sill_m", "אדן — מחיר למטר", NUMBER, unit="₪", high=5000.0),
        Question("margin", "רווח, באחוזים ממחיר המכירה", NUMBER, unit="%", high=90.0,
                 hint="תוספת של ⁦30%⁩ על העלות היא בערך ⁦23%⁩ ממחיר המכירה"),
        Question("discount", "ההנחה שלכם ממחירון ספק הפרופילים", NUMBER, unit="%", high=90.0),
        Question("quote_valid_days", "כמה ימים הצעת מחיר בתוקף", NUMBER, unit="ימים", high=365.0),
        Question("quote_channel", "איך שולחים הצעת מחיר ללקוח", MULTI, (
            "וואטסאפ", "אימייל", "מודפסת", "פגישה אצל הלקוח")),
    )),
    Section("workshop", "המפעל", "כדי לתת ללקוח תאריך אמיתי, ולחתוך עם כמה שפחות פחת.", (
        Question("workers", "כמה אנשים עובדים במפעל", NUMBER, unit="אנשים", high=200.0),
        Question("production_hours", "שעות ייצור בפועל בשבוע — כל המפעל יחד", NUMBER,
                 unit="שעות", high=5000.0,
                 hint="רק חיתוך, עיבוד, הרכבה וזיגוג — בלי העמסה, ניקיון ונסיעות"),
        Question("days_stock", "ימי עבודה עד שפרופיל מהמלאי מגיע", NUMBER, unit="ימים",
                 high=120.0),
        Question("days_painted", "ימי עבודה עד שפרופיל צבוע מגיע", NUMBER, unit="ימים",
                 high=120.0, hint="כולל הצביעה, אם שולחים לצבע"),
        Question("days_glass", "ימי עבודה עד שזכוכית מגיעה", NUMBER, unit="ימים", high=120.0),
        Question("machines", "המכונות במפעל", MULTI, (
            "מסור דו־ראשי", "מסור חד־ראשי", "מרכז עיבוד CNC", "מכרסמת העתקה",
            "מכונת קופינג", "מכבש פינות", "מכונת שטנץ")),
        Question("kerf", "רוחב החיתוך של הלהב", NUMBER, unit="מ״מ", high=10.0,
                 hint="המספר האמצעי מתוך שלושת המספרים שכתובים על הלהב (קוטר, חיתוך, גוף)"),
        Question("min_remnant", "שארית קצרה מזה הולכת לגרוטאות", NUMBER, unit="מ״מ",
                 high=3000.0),
        Question("labels", "מדבקה על כל חלק", CHOICE, ("כן", "לא", "רוצים להתחיל")),
    )),
    Section("install", "מדידה והתקנה", "כדי שכל יום התקנה ייצא מוכן — בלי נסיעה מיותרת.", (
        Question("crews", "כמה צוותי התקנה", NUMBER, unit="צוותים", high=30.0),
        Question("crew_size", "אנשים בצוות", NUMBER, unit="אנשים", high=10.0),
        Question("measure", "מי מודד באתר", CHOICE, (
            "אני (הבעלים)", "מודד קבוע", "צוות ההתקנה", "הלקוח / האדריכל")),
        Question("blind_frames", "משקוף עיוור לפני החלונות", CHOICE, (
            "תמיד, אנחנו מספקים", "תמיד, הקבלן מספק", "לפעמים", "אף פעם")),
        Question("crane", "צריך מנוף בהתקנות", CHOICE, ("כמעט אף פעם", "לפעמים", "בהרבה עבודות")),
    )),
    Section("money", "כסף וגבייה", "כדי שכל שקל שמגיע לכם ייגבה בזמן — ושלא תצטרכו לזכור.", (
        Question("pay_signing", "לקוח פרטי — אחוז בחתימה", NUMBER, unit="%", high=100.0,
                 hint="שלושת האחוזים יחד: ⁦100%⁩"),
        Question("pay_before_install", "לקוח פרטי — אחוז לפני התקנה", NUMBER, unit="%", high=100.0),
        Question("pay_handover", "לקוח פרטי — אחוז במסירה", NUMBER, unit="%", high=100.0),
        Question("contractor_terms", "קבלנים משלמים", CHOICE, (
            "שוטף + 30", "שוטף + 60", "שוטף + 90", "לפי חשבונות חלקיים מאושרים",
            "לא עובדים עם קבלנים")),
        Question("retention", "עיכבון שהקבלן מחזיק", NUMBER, unit="%", high=30.0),
        Question("pay_methods", "איך משלמים לכם", MULTI, (
            "צ׳קים", "העברה בנקאית", "כרטיס אשראי", "ביט / פייבוקס", "מזומן")),
        Question("invoicing", "באיזו תוכנה מפיקים חשבוניות", CHOICE, (
            "Morning (חשבונית ירוקה)", "iCount", "EZcount", "SUMIT", "רווחית", "חשבשבת",
            "Priority", "רואה החשבון מפיק", "חשבונית ידנית", "אחר")),
        Question("payment_note", "פרטי תשלום ללקוח", LONG,
                 hint="יופיעו בהודעת היתרה ללקוח: בנק, סניף, מספר חשבון, ביט"),
    )),
    Section("service", "שירות ואחריות", "כדי שלקוח שחוזר אחרי שנה יקבל תשובה — ושלקוח מרוצה ימליץ.", (
        Question("warranty", "האחריות שאתם נותנים", LONG,
                 hint="לכל רכיב בנפרד — פרופילים, פרזול, מנועים, איטום הזכוכית"),
        Question("review_link", "קישור לביקורת בגוגל", hint="יישלח ללקוח מרוצה אחרי המסירה"),
        Question("service_calls", "כמה קריאות שירות בחודש", CHOICE, (
            "כמעט אין", "⁦1–5⁩", "⁦6–15⁩", "יותר מ־⁦15⁩")),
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

#: Answered to know the shop, not set anywhere yet — the summary says so.
FOR_REFERENCE = ("margin", "discount", "quote_valid_days", "warranty", "retention",
                 "contractor_terms", "vat_in_quote", "vat_status")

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
                 path: Path | None = None, step: int | None = None) -> None:
    from .core.storage import write_json

    kept = {k: v for k, v in answers.items() if k in QUESTIONS and answered(v)}
    payload: dict[str, Any] = {"answers": kept, "updated": date.today().isoformat()}
    if finished:
        payload["finished"] = date.today().isoformat()
    if step is not None:
        payload["step"] = int(step)
    write_json(path or profile_path(), payload)


def saved_step(path: Path | None = None) -> int:
    """The step the shop stopped at, to reopen there; the first when finished."""
    from .core.storage import read_json

    try:
        raw = read_json(path or profile_path(), default=None)
    except Exception:  # noqa: BLE001 - the start is a safe place to reopen
        return 0
    if not isinstance(raw, dict) or raw.get("finished"):
        return 0
    try:
        return max(0, min(int(raw.get("step") or 0), len(SECTIONS) - 1))
    except (TypeError, ValueError):
        return 0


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


def bar_lengths(answers: dict[str, Any]) -> list[float]:
    """The bar lengths the shop said it orders, in millimetres; nothing else."""
    import re

    found = []
    said = str(answers.get("bar_lengths") or "")
    # A comma separates lengths ("6000,6500"); only "6,5" alone is a decimal.
    said = re.sub(r"(?<![\d.,])(\d{1,2}),(\d{1,2})(?![\d.,])", r"\1.\2", said)
    # "6000.6500" is two lengths with a dot between, not a fraction of one.
    said = re.sub(r"(\d{3,})\.(\d{3,})", r"\1 \2", said)
    for text in re.findall(r"\d+(?:\.\d+)?", said):
        value = float(text)
        if value < 100:          # "6" or "6.5" — said in metres
            value *= 1000.0
        if 1000.0 <= value <= 9000.0 and value not in found:
            found.append(value)
    return sorted(found)


#: A blade's cutting width that a real aluminium saw has [mm].
KERF_RANGE = (1.5, 8.0)

_STAGE_NAMES = (("pay_signing", "signing", "בחתימה"),
                ("pay_before_install", "before_install", "לפני התקנה"),
                ("pay_handover", "handover", "במסירה"))


#: What a ready letterhead prints, carried over when the shop's own details
#: take its place.
_LETTERHEAD_FIELDS = ("legal_name", "tagline", "address_line", "city", "postcode",
                      "phone", "fax", "email", "website", "registration_number")
_ANSWERED_FIELDS = ("name", "registration_number", "address_line", "city", "phone", "email")


def apply_to_settings(answers: dict[str, Any], settings: Any) -> list[str]:
    """Set what the answers say, and only that. Returns what was set, in Hebrew."""
    done: list[str] = []
    company = dict(getattr(settings, "company", {}) or {})
    before = dict(company)
    brand_id = (getattr(settings, "brand_id", "") or "").strip().lower()
    if brand_id and brand_id not in ("custom", "profileos"):
        # Moving off a ready letterhead: what it printed and the answers do
        # not replace (street, postcode, fax, tagline) comes along, so no
        # quotation loses a line of the shop's own details.
        try:
            from .branding import get_brand

            current = get_brand(brand_id)
            for key in _LETTERHEAD_FIELDS:
                if not company.get(key) and getattr(current, key, None):
                    company[key] = str(getattr(current, key))
        except Exception:  # noqa: BLE001 - the answers still apply
            pass
    for key in ("name", "registration_number", "address_line", "city", "phone", "email"):
        if answered(answers.get(key)):
            company[key] = str(answers[key]).strip()
    if any(company.get(key) != before.get(key) for key in _ANSWERED_FIELDS):
        settings.company = company
        if company.get("name"):
            settings.brand_id = "custom"
        done.append("פרטי העסק")
    if answered(answers.get("owner_phone")):
        settings.owner_phone = str(answers["owner_phone"]).strip()
        done.append("הנייד לוואטסאפ")
    # The pace a promised date is counted in: productive hours, as the shop
    # said them — never attendance multiplied out.
    if _number(answers, "production_hours"):
        settings.workshop_hours_per_week = round(_number(answers, "production_hours"), 1)
        done.append(f"שעות ייצור בשבוע: ⁦{settings.workshop_hours_per_week:g}⁩")
    # One material wait for a promise: the longest one the shop named, so a
    # date is never earlier than the slowest material allows.
    waits = [_number(answers, key) for key in ("days_stock", "days_painted", "days_glass")]
    if any(waits):
        settings.material_lead_working_days = int(round(max(waits)))
        done.append(f"זמן הגעת חומר: ⁦{settings.material_lead_working_days}⁩ ימי עבודה "
                    "(הארוך מבין מה שנענה)")
    kerf = _number(answers, "kerf")
    if KERF_RANGE[0] <= kerf <= KERF_RANGE[1]:
        settings.nesting.kerf_mm = kerf
        done.append(f"רוחב חיתוך הלהב: ⁦{kerf:g}⁩ מ״מ")
    if _number(answers, "min_remnant"):
        settings.nesting.min_reusable_remnant_mm = _number(answers, "min_remnant")
        done.append(f"שומרים במדף שאריות מ־⁦{settings.nesting.min_reusable_remnant_mm:g}⁩ מ״מ")
    lengths = bar_lengths(answers)
    if lengths:
        # The lengths the shop orders, and only those: a plan on a bar
        # nobody orders is a plan the material order cannot follow.
        settings.nesting.stock_lengths_mm = lengths
        done.append("אורכי מוט: " + ", ".join(f"⁦{v:g}⁩" for v in lengths) + " מ״מ")
    stages = {stage: _number(answers, key) for key, stage, _he in _STAGE_NAMES}
    if any(stages.values()) and abs(sum(stages.values()) - 100.0) < 0.5:
        settings.payment_plan = {k: v for k, v in stages.items() if v > 0}
        done.append("שלבי התשלום: " + ", ".join(
            f"⁦{_number(answers, key):g}%⁩ {hebrew}" for key, _stage, hebrew in _STAGE_NAMES
            if _number(answers, key) > 0))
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


def problems_by_question(answers: dict[str, Any]) -> dict[str, str]:
    """Answers that cannot be right, by the question to fix — and why."""
    found: dict[str, str] = {}
    stages = [_number(answers, key) for key, _stage, _he in _STAGE_NAMES]
    if any(stages) and abs(sum(stages) - 100.0) >= 0.5:
        found["pay_signing"] = (
            f"אחוזי התשלום מסתכמים ב־⁦{sum(stages):g}%⁩ ולא ב־⁦100%⁩, ולכן לא נשמרו. "
            "תקנו בשלב ״כסף וגבייה״.")
    kerf = _number(answers, "kerf")
    if kerf and not KERF_RANGE[0] <= kerf <= KERF_RANGE[1]:
        found["kerf"] = (f"רוחב חיתוך של ⁦{kerf:g}⁩ מ״מ לא נראה כמו להב מסור אלומיניום, "
                         "ולכן לא נשמר. בדקו את המספר האמצעי שכתוב על הלהב.")
    if answered(answers.get("bar_lengths")) and not bar_lengths(answers):
        found["bar_lengths"] = "לא זוהה אורך מוט בתשובה — כתבו במ״מ, למשל ⁦6000⁩."
    return found


def problems(answers: dict[str, Any]) -> list[str]:
    """Answers that were not used because they cannot be right — and why."""
    return list(problems_by_question(answers).values())


def stage_problem(answers: dict[str, Any]) -> str:
    """The payment stages, when given, add up to 100 — or it is said."""
    return next((p for p in problems(answers) if "אחוזי התשלום" in p), "")


# --------------------------------------------------------------------------- #
# What to do next, for this shop
# --------------------------------------------------------------------------- #
def _price_list_suppliers() -> list[str]:
    try:
        from .quoting.suppliers import all_suppliers

        return [f"{s.id} {s.name}" for s in all_suppliers()]
    except Exception:  # noqa: BLE001 - none known: every supplier is "to load"
        return []


def _maker_names(hebrew: str) -> tuple[str, ...]:
    """Every name a maker's price list may go by: Hebrew, English, its id."""
    try:
        from .systems.israel import MANUFACTURERS

        maker = next((m for m in MANUFACTURERS if m.hebrew == hebrew), None)
    except Exception:  # noqa: BLE001 - the Hebrew name alone
        maker = None
    if maker is None:
        return (hebrew,)
    return (maker.hebrew, maker.name, maker.id, maker.name.split()[0])


def _invoicing_linked() -> bool:
    try:
        from .erp.morning import load_account

        return bool(load_account().ready)
    except Exception:  # noqa: BLE001 - unknown is "not linked"
        return False


#: A pain, and where the program answers it.
_ANSWERS_TO_PAINS = {
    "הצעות מחיר לוקחות יותר מדי זמן":
        "הערכת מחיר מהירה: ⁦Ctrl+E⁩ מכל מסך. מידות וסוג פתיחה, ומחיר לפי התעריפים שלכם תוך דקה.",
    "טעויות במידות ובחיתוך":
        "מסך ״מדידה באתר״: מדידה בטאבלט, והשוואה למידות שבהצעת המחיר לפני החיתוך.",
    "חומר שחסר או מגיע מאוחר":
        "הזמנת חומר מתוך הפרויקט, מחושבת במוטות שלמים, ונשלחת לספק בוואטסאפ.",
    "פחת ושאריות":
        "מסך ״אופטימיזציית חיתוך״ עם מדף שאריות: שארית שנשמרה נכנסת לחיתוך הבא.",
    "גבייה וצ׳קים":
        "מסך ״גבייה״: צ׳קים לפי תאריך, הודעת יתרה בוואטסאפ, ושלבי תשלום לפני כל התקנה.",
    "תיאום מדידות והתקנות":
        "מסך ״הובלה והרכבה״ ויומן הביקורים: בדיקת מוכנות יומיים לפני, ותזכורת ללקוח ערב לפני.",
    "מעקב אחרי לקוחות שלא חזרו":
        "״שווה לבדוק היום״ בדף הבית: הצעות מחיר שלא נענו, עם הודעת מעקב מוכנה.",
    "לא יודעים אם עבודה הרוויחה":
        "״חשבון הפרויקט״: חומר, שעות ותוספות מול מה שהוצע — רווח אמיתי לכל עבודה.",
}


def next_steps(answers: dict[str, Any], *, loaded_suppliers: list[str] | None = None,
               invoicing_linked: bool | None = None) -> list[str]:
    """What this shop should do next in the program, from its own answers."""
    steps: list[str] = []
    loaded = loaded_suppliers if loaded_suppliers is not None else _price_list_suppliers()
    loaded_text = " ".join(loaded).casefold()
    missing = [maker for maker in answers.get("profile_suppliers") or []
               if maker != "אחר" and not any(name.casefold() in loaded_text
                                              for name in _maker_names(maker))]
    if missing:
        how = {"קובץ Excel": "טענו את קובץ ה־Excel",
               "קובץ PDF": "העבירו את הטבלה מה־PDF ל־Excel וטענו"}.get(
            str(answers.get("price_list_form", "")), "בקשו מהספק מחירון ב־Excel וטענו")
        steps.append(f"מחירון {', '.join(missing)}: {how} במסך ״קטלוג״ ← מחירוני ספקים. "
                     "עד אז, הצעות המחיר מתומחרות לפי התעריפים שלכם בלבד.")
    if answered(answers.get("series")):
        names = [line.strip() for line in str(answers["series"]).splitlines() if line.strip()]
        steps.append("אשרו את נתוני הסדרות (" + ", ".join(names[:4])
                     + ") במסך ״קטלוג״, לפי הקטלוג של הספק. הניכויים ומידות החיתוך יבואו משם, "
                     "לא מהערכה.")
    invoicing = str(answers.get("invoicing", ""))
    linked = _invoicing_linked() if invoicing_linked is None else invoicing_linked
    if invoicing.startswith("Morning") and not linked:
        steps.append("חברו את Morning במסך ״מערכת״ ← חיבורים — חשבונית תצא מהפרויקט בלחיצה, "
                     "ותמיד באישור שלכם.")
    elif invoicing and not invoicing.startswith("Morning"):
        steps.append("חיבור ישיר לתוכנת חשבוניות יש כרגע רק ל־Morning. בינתיים רשמו בפרויקט את "
                     "מספר החשבונית שהופקה, והגבייה תעקוב אחריה.")
    users = answers.get("users") or []
    if "צוותי ההתקנה (טלפון)" in users or "המפעל (מחשב או טאבלט)" in users:
        steps.append("הפעילו ״גישה מהטלפון״ במסך ״מערכת״ ← טלפונים — סריקת חלקים במפעל "
                     "וחתימת מסירה באתר.")
    if answers.get("measure") == "הלקוח / האדריכל":
        steps.append("מידות מהלקוח או מהאדריכל: הזינו אותן במסך ״מדידה באתר״ — התוכנה משווה "
                     "אותן להצעת המחיר ומסמנת כל הפרש לפני החיתוך.")
    if "חלונות ממ״ד" in (answers.get("products") or []):
        steps.append("חלונות ממ״ד: אשרו במסך ״קטלוג״ את הסדרה שאתם מייצרים לממ״ד, לפי המפרט "
                     "של הספק — התוכנה לא מניחה מידות לממ״ד.")
    if not _number(answers, "production_hours"):
        steps.append("כדי לתת תאריך אספקה אמיתי חסרות שעות הייצור בשבוע. השלימו בשלב ״המפעל״.")
    steps += problems(answers)
    for pain in answers.get("pains") or []:
        if pain in _ANSWERS_TO_PAINS:
            steps.append(f"{pain}: {_ANSWERS_TO_PAINS[pain]}")
    return steps


# --------------------------------------------------------------------------- #
# The summary
# --------------------------------------------------------------------------- #
def _said(value: Any, question: Question) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if question.kind == NUMBER:
        number = float(value)
        if question.unit == "₪":
            return f"⁦{number:,.0f} ₪⁩"
        if question.unit == "%":
            return f"⁦{number:g}%⁩"
        return f"⁦{number:,.4g}⁩ {question.unit}".strip()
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
        lines += rows or ["  • (אין תשובות)"]
        if rows and missing:
            lines.append("  לא נענו: " + ", ".join(missing))
        lines.append("")
    if applied:
        lines += ["▪ מה הוגדר בתוכנה מהתשובות"] + [f"  • {item}" for item in applied] + [""]
    kept = [QUESTIONS[key].label for key in FOR_REFERENCE if answered(answers.get(key))]
    if kept:
        lines += ["▪ נשמר לעיון (עוד לא משנה הגדרה בתוכנה)", "  • " + ", ".join(kept), ""]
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
    "bar_lengths", "is_finished", "load_answers", "next_steps", "problems", "problems_by_question",
    "saved_step", "profile_path",
    "progress", "save_answers", "stage_problem", "summary", "write_summary",
]
