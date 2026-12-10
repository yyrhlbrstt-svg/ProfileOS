"""The program's agents, and what each of them did.

Several things run without being asked: a watch on the suppliers' folders and
download pages for new catalogues and price lists, a check of every open
quotation against the prices now in force, a check of each supplier invoice
against its order, the "worth a look today" scan across every book, the
lessons learned from the shop's own records, the backup. Each already does
its work; this says, in one place, *that* it ran, when, and what it found —
so an owner sees a system working for him, not a list of features.

Nothing here does the work itself or stores anything: it reads what the
agents left behind.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Iterable


@dataclass(frozen=True)
class AgentReport:
    name: str
    #: What it did, in a few words: "בדק 3 מקורות".
    did: str
    #: What came of it: "2 קבצים חדשים", "הכול תקין".
    found: str
    #: "ok" nothing to do, "attention" something waits, "idle" not set up.
    state: str = "ok"
    page: str = ""


def _when(text: str) -> str:
    try:
        moment = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return ""
    today = date.today()
    if moment.date() == today:
        return f"היום ⁦{moment:%H:%M}⁩"
    return f"⁦{moment:%d/%m}⁩"


def _supplier_watch() -> AgentReport:
    from .catalogue.watch import default_findings, default_watch

    try:
        sources = list(default_watch())
        findings = default_findings()
        waiting = findings.open_findings()
    except Exception:  # noqa: BLE001 - a book that cannot be read is said, not hidden
        return AgentReport("מעקב קטלוגים ומחירונים", "לא נקרא", "רשימת המקורות לא נקראה",
                           "attention", "Catalogue")
    if not sources:
        return AgentReport("מעקב קטלוגים ומחירונים", "עוד לא הוגדרו מקורות",
                           "הוסיפו תיקייה או דף הורדות של ספק — קטלוג ← מעקב ספקים",
                           "idle", "Catalogue")
    last = max((s.last_checked for s in sources if getattr(s, "last_checked", "")), default="")
    did = f"בודק ⁦{len(sources)}⁩ מקורות" + (f", לאחרונה {_when(last)}" if last else "")
    if waiting:
        return AgentReport("מעקב קטלוגים ומחירונים", did,
                           f"⁦{len(waiting)}⁩ קבצים חדשים מחכים לבדיקה", "attention", "Catalogue")
    return AgentReport("מעקב קטלוגים ומחירונים", did, "אין קבצים חדשים", "ok", "Catalogue")


def _prices(insights: Iterable[Any], jobs: list[Any]) -> AgentReport:
    open_quotes = [job for job in jobs if getattr(job.status, "value", "") == "quoted"]
    price = [i for i in insights if i.key.startswith(("price-quoted", "price-list", "price-order",
                                                      "price-load", "price-age"))]
    did = f"בודק ⁦{len(open_quotes)}⁩ הצעות פתוחות מול המחירונים שבתוקף"
    if price:
        return AgentReport("מחירים עדכניים", did, price[0].title, "attention", price[0].page)
    return AgentReport("מחירים עדכניים", did, "אין התייקרות שמשנה הצעה פתוחה", "ok", "Catalogue")


def _invoices(jobs: list[Any]) -> AgentReport:
    orders = [order for job in jobs for order in getattr(job, "material_orders", [])
              if getattr(order, "invoice_net", 0)]
    over = [order for order in orders if getattr(order, "overcharged", False)]
    did = f"השווה ⁦{len(orders)}⁩ חשבוניות ספק להזמנות"
    if over:
        return AgentReport("חשבוניות ספקים", did,
                           f"⁦{len(over)}⁩ חשבוניות גבוהות מההזמנה", "attention", "Projects")
    if not orders:
        return AgentReport("חשבוניות ספקים", "עוד לא נרשמו חשבוניות ספק",
                           "רושמים חשבונית בהזמנת החומר של הפרויקט", "idle", "Projects")
    return AgentReport("חשבוניות ספקים", did, "כולן תואמות את ההזמנה", "ok", "Projects")


def _scanner(insights: list[Any]) -> AgentReport:
    urgent = [i for i in insights if i.severity == "danger"]
    did = "סרק את הפרויקטים, הצ׳קים, היומן והמשימות"
    if urgent:
        return AgentReport("שווה לבדוק היום", did,
                           f"⁦{len(insights)}⁩ דברים, מהם ⁦{len(urgent)}⁩ דחופים — ברשימה בדף הזה",
                           "attention", "")
    if insights:
        return AgentReport("שווה לבדוק היום", did, f"⁦{len(insights)}⁩ דברים לבדיקה", "ok", "Home")
    return AgentReport("שווה לבדוק היום", did, "אין משהו שמחכה", "ok", "Home")


def _learning(jobs: list[Any]) -> AgentReport:
    try:
        from .erp.timesheets import default_timebook
        from .learning import lessons

        found = lessons(jobs, timebook=default_timebook())
    except Exception:  # noqa: BLE001
        found = []
    learned = [lesson for lesson in found if lesson.learned]
    if learned:
        return AgentReport("לומד מהמפעל", "מחשב מחדש מכל עבודה שנסגרת",
                           f"⁦{len(learned)}⁩ דברים שנלמדו מהרישומים שלכם", "ok", "Home")
    return AgentReport("לומד מהמפעל", "מחכה לעבודות שהסתיימו",
                       "לומד אחוזי סגירה, מחיר למ״ר וקצב עבודה מהרישומים", "idle", "Home")


def _backup(last: date | None) -> AgentReport:
    if last is None:
        return AgentReport("גיבוי", "עוד לא נלקח גיבוי", "מערכת ← גיבוי ושחזור", "attention", "System")
    days = (date.today() - last).days
    if days <= 1:
        return AgentReport("גיבוי", "גיבוי יומי", "נלקח " + ("היום" if days == 0 else "אתמול"),
                           "ok", "System")
    return AgentReport("גיבוי", "גיבוי יומי", f"הגיבוי האחרון לפני ⁦{days}⁩ ימים",
                       "attention", "System")


def reports(*, insights: list[Any], jobs: list[Any], last_backup: date | None) -> list[AgentReport]:
    """Every agent's line, in the order an owner cares: money first."""
    found = []
    for build in (lambda: _prices(insights, jobs), _supplier_watch, lambda: _invoices(jobs),
                  lambda: _scanner(insights), lambda: _learning(jobs), lambda: _backup(last_backup)):
        try:
            found.append(build())
        except Exception:  # noqa: BLE001 - one agent's line, not the card
            continue
    return found


__all__ = ["AgentReport", "reports"]
