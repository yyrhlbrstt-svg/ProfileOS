"""The agents' card: what ran on its own, and what it found."""

from __future__ import annotations

from datetime import date, timedelta
from types import SimpleNamespace

from profileos.agents import reports


def _insight(key, severity="info", title="t", page="Catalogue"):
    return SimpleNamespace(key=key, severity=severity, title=title, page=page)


def test_each_agent_reports_and_money_comes_first(tmp_path, monkeypatch):
    monkeypatch.setenv("PROFILEOS_DATA_DIR", str(tmp_path))
    from profileos.core.config import reload_settings

    reload_settings()
    try:
        found = reports(insights=[], jobs=[], last_backup=date.today())
        names = [r.name for r in found]
        assert names[0] == "מחירים עדכניים"
        assert "גיבוי" in names and "מעקב קטלוגים ומחירונים" in names
        watch = next(r for r in found if r.name == "מעקב קטלוגים ומחירונים")
        assert watch.state == "idle" and "הוסיפו" in watch.found   # not set up: said
    finally:
        monkeypatch.undo()
        reload_settings()


def test_a_dearer_price_is_the_price_agents_finding():
    found = reports(insights=[_insight("price-quoted:E1:J-1", "warning", "הצעה תומחרה לפני ההתייקרות")],
                    jobs=[], last_backup=None)
    price = found[0]
    assert price.state == "attention" and "התייקרות" in price.found
    backup = next(r for r in found if r.name == "גיבוי")
    assert backup.state == "attention"


def test_an_old_price_list_is_worth_asking_about():
    from profileos.insights import PRICE_LIST_STALE_DAYS, _price_lists

    old = (date.today() - timedelta(days=PRICE_LIST_STALE_DAYS + 30)).isoformat()
    edition = SimpleNamespace(supplier="קליל", valid_from=old, received_on=old, edition_id="E1")

    class Book:
        def pending(self):
            return []

        def suppliers(self):
            return ["klil"]

        def accepted(self, _supplier):
            return [edition]

    import profileos.quoting.pricelists as pricelists

    original = pricelists.impact
    pricelists.impact = lambda *a, **k: SimpleNamespace(quoted=[], to_order=[], buy_before="")
    try:
        found = _price_lists({"price_lists": Book(), "jobs": []}, date.today())
    finally:
        pricelists.impact = original
    assert any(i.key.startswith("price-age:E1") and "חודשים" in i.title for i in found)
