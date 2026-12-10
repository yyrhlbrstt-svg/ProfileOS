"""The quotation the client actually receives.

One self-contained HTML file: the letterhead, an elevation drawing of every
opening, the lines the display policy allows, the options side by side, VAT,
validity and payment terms. Self-contained because it is sent by email and
opened on whatever the client has — no external fonts, no scripts required to
read it, and an ``@page`` rule so the browser's own print-to-PDF produces a
clean A4 without anything being built for it.

Two documents come out of one draft, and the difference between them is the
whole reason the display policy exists:

* the **customer copy**, which shows what the policy allows and never shows
  cost or margin — those are not options that can be switched on, they simply
  are not rendered here;
* the **internal sheet**, which shows everything: the cost waterfall, labour
  hours, the operator's overrides with who made them and why, and what the
  edits did to the margin.

The elevations are the same drawings the shop works from, so the client
approves the thing that will be built, not an illustration of it.
"""

from __future__ import annotations

import html
from datetime import date
from typing import Any

from ..core.logging_setup import get_logger
from ..i18n import get_locale, translate
from .editor import QuoteDraft

_log = get_logger("quoting.document")


def _esc(value: Any) -> str:
    return html.escape(str(value))


def _plex_face_css() -> str:
    """IBM Plex Sans Hebrew embedded (regular and semibold): the document
    renders in the interface's own face on a machine that never saw it."""
    import base64

    from ..design import FONT_DIR

    rules = []
    for weight, name in ((400, "Regular"), (600, "SemiBold"), (300, "Light")):
        face = FONT_DIR / f"IBMPlexSansHebrew-{name}.ttf"
        if face.is_file():
            data = base64.b64encode(face.read_bytes()).decode("ascii")
            rules.append("@font-face{font-family:'Plex';font-style:normal;"
                         f"font-weight:{weight};src:url(data:font/ttf;base64,{data}) format('truetype');}}")
    return "".join(rules)


def _document_css() -> str:
    """The paper version of the Anodised look: white, graphite ink, hairline
    rules, one accent — the shop's own colour — and the Plex face."""
    from ..design.tokens import STATUS, font_face_css

    return (
        _plex_face_css() + font_face_css(embed=True)
        + f"""
:root{{--ink:#161A1F;--muted:#56606A;--line:#DCE1E6;
      --line-strong:#C2C9D0;--accent:__ACCENT__;
      --accent-deep:__ACCENT__;--soft:#F3F5F7;--paper:#FFFFFF;
      --warn:{STATUS.warn};--warn-wash:{STATUS.warn_wash}}}
"""
        + _CSS_BODY
    )


_CSS_BODY = """
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
     font:13.5px/1.55 'Plex','Heebo','Segoe UI','Noto Sans Hebrew',Arial,sans-serif}
.page{max-width:820px;margin:0 auto;padding:34px 40px}
.num{font-variant-numeric:tabular-nums}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;
       padding-bottom:16px;margin-bottom:20px;border-bottom:1px solid var(--line)}
h1{margin:0;font-size:30px;font-weight:600;letter-spacing:-.3px;color:var(--ink)}
.quote-id{color:var(--muted);font-size:12.5px;margin-top:2px}
.letterhead{font-size:11.5px;color:var(--muted);text-align:end;line-height:1.55}
.letterhead strong{display:block;color:var(--ink);font-size:15px;font-weight:600}
.meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:2px 18px;
      border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin-bottom:22px}
.meta b{display:block;font-size:11px;color:var(--muted);font-weight:400}
.meta span{font-size:13.5px;font-weight:600}
h2{font-size:14px;margin:26px 0 10px;color:var(--ink);font-weight:600}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th{border-bottom:1px solid var(--line-strong);padding:6px 8px;font-size:11px;color:var(--muted);
   font-weight:400}
td{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}
th,td{text-align:start}
.n{text-align:end}
.totals{margin-top:12px;margin-inline-start:auto;width:300px}
.totals td{border:0;padding:3px 8px}
.totals tr.grand td,.totals tr:last-child td{border-top:1px solid var(--ink);font-weight:600;
       font-size:17px;padding-top:8px}
.totals tr:last-child td.n{color:var(--accent)}
.elevations{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px}
.elevations figure{margin:0;border:1px solid var(--line);border-radius:12px;padding:8px;
                   page-break-inside:avoid}
.elevations svg{width:100%;height:auto}
.elevations .pair{display:grid;grid-template-columns:1fr 1fr;gap:8px;align-items:center}
.elevations figcaption{font-size:12px;color:var(--muted);text-align:center;padding-top:4px}
.visual{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:12px}
.visual figure{margin:0;page-break-inside:avoid}
.visual img{width:100%;border-radius:12px;border:1px solid var(--line)}
.visual figcaption{font-size:12px;color:var(--muted);padding-top:4px}
.badge{display:inline-block;font-size:10px;border:1px solid var(--line);border-radius:99px;
       padding:1px 8px;color:var(--muted);margin-inline-start:6px;vertical-align:middle}
.options td:first-child{font-weight:600}
.stages td{padding:6px 8px}
.promise{border-inline-start:3px solid var(--accent);padding:8px 14px;margin:18px 0 0;
         background:var(--soft);border-radius:0 10px 10px 0;font-size:13px}
.terms{font-size:12px;color:var(--muted);border-top:1px solid var(--line);
       margin-top:26px;padding-top:12px;white-space:pre-line}
.sign{display:grid;grid-template-columns:1fr 1fr 1fr;gap:24px;margin-top:22px;font-size:12px;
      color:var(--muted);page-break-inside:avoid}
.sign div{border-top:1px solid var(--line-strong);padding-top:6px}
.warn{background:var(--warn-wash);border:1px solid var(--warn);border-radius:10px;
      padding:10px 14px;font-size:12px;margin:14px 0}
.internal{background:var(--soft);border:1px solid var(--line-strong);border-radius:12px;
          padding:2px 14px 10px;margin-top:26px}
.internal h2{margin-top:12px}
.muted{color:var(--muted);font-size:12px}
.parties{display:flex;justify-content:space-between;gap:24px;margin:18px 0 8px;
         font-size:13px;line-height:1.6}
.issuer{text-align:end;font-size:12px;line-height:1.6;color:var(--muted)}
.issuer strong{color:var(--ink);font-size:14px}
footer{margin-top:12px;font-size:10.5px;color:var(--muted);text-align:center;
       border-top:1px solid var(--line);padding-top:8px;
       break-before:avoid;page-break-before:avoid;break-inside:avoid}
.closing{break-inside:avoid;page-break-inside:avoid}
@media print{
  .page{max-width:none;padding:0}
  @page{size:A4;margin:14mm 13mm}
  .elevations figure{break-inside:avoid}
}
"""


def _elevation_svg(build: Any, language: Any) -> str:
    from ..drawing.elevation import ElevationStyle, elevation
    from ..drawing.svg import to_svg

    drawing = elevation(
        build,
        style=ElevationStyle(scale=20, show_glass_sizes=False, show_dimensions=True),
    )
    return to_svg(drawing, scale=20, background="#ffffff")


def _render_3d_svg(build: Any, colour: str) -> str:
    """A 3D picture of one opening, as SVG — drawn without a graphics card,
    so every computer and every PDF gets it. Empty if it cannot be drawn."""
    try:
        from ..viz3d import (
            RenderOptions,
            ViewStyle,
            build_element_scene,
            finish_materials,
            presentation_camera,
            render_svg,
        )

        scene = build_element_scene(build, style=ViewStyle(show_glass=True))
        options = RenderOptions(
            width=520, height=400, materials=finish_materials(colour),
            background="#ffffff",
        )
        return render_svg(scene, presentation_camera(scene), options)
    except Exception:  # noqa: BLE001 - the drawing is still there
        return ""


def render_quotation(
    draft: QuoteDraft,
    *,
    language: Any = "he",
    internal: bool = False,
    today: date | None = None,
    job: Any = None,
) -> str:
    """The quotation as one printable page.

    ``internal`` adds the shop's own section — cost, margin, overrides — and is
    never set on the copy that leaves the building. It is a separate render,
    not a stylesheet trick: hidden-by-CSS numbers are still in the file, and a
    client who opens the source has then seen the margin.
    """
    from ..branding import active_brand

    locale = get_locale(language)
    brand = active_brand()
    variant = draft.variant()
    quote = draft.quotation
    display = draft.display
    lines = draft.customer_lines()
    totals = draft.totals()
    when = today or date.today()

    def t(key: str) -> str:
        return translate(key, locale.language)

    def money(value: float) -> str:
        if locale.code == "he":
            # As everywhere in the program: the figure, then the shekel, isolated.
            return f"\u2066{value:,.2f} ₪\u2069"
        return locale.format_money(value, "₪" if locale.code in ("he", "ar") else quote.currency)

    # Regenerate line descriptions in the document's language, except where the
    # operator wrote one — a rewritten description is theirs, verbatim.
    from ..i18n import has
    from .editor import OverrideKind

    openings = {opening.element_id: opening for opening in draft.openings}
    for row in lines:
        if (row["code"], OverrideKind.DESCRIPTION.value) in draft.overrides:
            continue
        opening = openings.get(row["code"])
        if opening is None:
            continue
        kind_key = f"element.{opening.kind.value}"
        kind = t(kind_key) if has(kind_key) else (
            getattr(opening.kind, "hebrew", "") if str(getattr(locale.language, "value", locale.language)) == "he" else ""
        ) or opening.kind.value.replace("_", " ")
        row["description"] = (
            f"\u2066{opening.name or opening.element_id}\u2069 — {kind} "
            f"\u2066{opening.width:.0f} × {opening.height:.0f}\u2069 {t('unit.mm')}"
        )

    # A shop with its own colour prints in it; one that set none prints in
    # the program's glass-edge teal rather than an inherited default.
    accent = (brand.colours.document_colour() if brand.id not in ("custom", "profileos")
              else "#17786C")
    parts: list[str] = []
    parts.append(
        f'<!doctype html><html lang="{locale.code}" dir="{"rtl" if locale.rtl else "ltr"}">'
        f'<head><meta charset="utf-8"><title>{_esc(t("quote.quotation"))} — '
        f'{_esc(draft.project_name)}</title><style>{_document_css().replace("__ACCENT__", accent)}</style></head><body>'
        '<div class="page">'
    )

    # -- letterhead ---------------------------------------------------------- #
    head, *rest = brand.letterhead(locale.code) or [brand.name]
    letterhead = f"<strong>{_esc(head)}</strong>" + "<br>".join(_esc(line) for line in rest)
    parts.append(
        f"<header><div><h1>{_esc(t('quote.quotation'))}</h1>"
        f'<div class="quote-id num">\u2066{_esc(quote.quote_id)}\u2069</div></div>'
        f'<div class="letterhead">{letterhead}</div></header>'
    )

    # -- meta ---------------------------------------------------------------- #
    parts.append('<div class="meta">')
    hebrew = locale.code == "he"
    site = (getattr(job, "site_address", "") or "") if job is not None else ""
    phone = ""
    if job is not None:
        try:
            from ..sharing import customer_phone

            phone = customer_phone(job) or ""
        except Exception:  # noqa: BLE001 - the quotation prints without it
            phone = ""
    meta_rows = [
        (t("drawing.project"), draft.project_name),
        (t("drawing.client"), draft.customer),
    ]
    if site:
        meta_rows.append(("אתר" if hebrew else "Site", site))
    if phone:
        meta_rows.append(("טלפון" if hebrew else "Phone", f"\u2066{phone}\u2069"))
    meta_rows += [
        (t("drawing.date"), locale.format_date(when)),
        (t("quote.valid_until"), locale.format_date(quote.valid_until)),
    ]
    for label, value in meta_rows:
        parts.append(f"<div><b>{_esc(label)}</b><span>{_esc(value or '—')}</span></div>")
    parts.append("</div>")

    # -- elevations ------------------------------------------------------------ #
    if variant.builds:
        parts.append(f"<h2>{_esc(t('drawing.elevation'))}</h2>")
    parts.append('<div class="elevations">')
    from .editor import FINISH_RENDER_COLOUR

    colour = display.render_colour or FINISH_RENDER_COLOUR.get(variant.finish_id, "natural")
    for build in variant.builds:
        opening = build.opening
        quantity = f" ×{opening.quantity}" if opening.quantity > 1 else ""
        picture = _render_3d_svg(build, colour) if display.show_3d else ""
        parts.append(
            "<figure>"
            + (
                f'<div class="pair">{picture}{_elevation_svg(build, locale.language)}</div>'
                if picture else _elevation_svg(build, locale.language)
            )
            # The mark and the size isolated: a caption that opens on "W1"
            # was laid out left to right, the size before the name.
            + f"<figcaption class='num'>\u2066{_esc(opening.name or opening.element_id)}{quantity}\u2069 — "
            f"\u2066{opening.width:.0f} × {opening.height:.0f}\u2069 {_esc(t('unit.mm'))}</figcaption></figure>"
        )
    parts.append("</div>")

    # -- on the customer's own house ------------------------------------------ #
    pictures = _visualisations(job)
    if pictures:
        parts.append(f"<h2>{'כך זה ייראה אצלכם' if hebrew else 'On your house'}</h2>")
        parts.append('<div class="visual">')
        for caption, uri in pictures:
            parts.append(f'<figure><img src="{uri}" alt=""><figcaption>{_esc(caption)}</figcaption></figure>')
        parts.append("</div>")

    # -- lines ------------------------------------------------------------------ #
    parts.append(f"<h2>{_esc(t('quote.item'))}</h2><table><thead><tr>")
    headers = [t("quote.item"), t("quote.description"), t("quote.quantity")]
    if display.show_unit_prices:
        headers.append(t("quote.unit_price"))
    headers.append(t("quote.total"))
    parts.append("".join(
        f'<th class="{"n" if i >= 2 else ""}">{_esc(h)}</th>' for i, h in enumerate(headers)
    ))
    parts.append("</tr></thead><tbody>")
    for row in lines:
        cells = [
            f"<td class='num'>{_esc(row['code'] or '')}</td>",
            f"<td>{_esc(row['description'])}</td>",
            f"<td class='n num'>{locale.format_number(row['quantity'])} "
            f"{_esc(row['unit'] if row.get('extra') else t('unit.pieces'))}</td>",
        ]
        if display.show_unit_prices:
            cells.append(f"<td class='n num'>{money(row['unit_price'])}</td>")
        cells.append(f"<td class='n num'>{money(row['total'])}</td>")
        parts.append("<tr>" + "".join(cells) + "</tr>")
    parts.append("</tbody></table>")

    # -- totals: summed from the printed lines, always ---------------------------- #
    parts.append('<table class="totals"><tbody>')
    parts.append(
        f"<tr><td>{_esc(t('quote.subtotal'))}</td>"
        f"<td class='n num'>{money(totals['net'])}</td></tr>"
    )
    if display.show_vat:
        parts.append(
            f"<tr><td>{_esc(t('quote.vat'))} ({variant.policy.tax_pct:g}%)</td>"
            f"<td class='n num'>{money(totals['vat'])}</td></tr>"
        )
        parts.append(
            f"<tr><td>{_esc(t('quote.grand_total'))}</td>"
            f"<td class='n num'>{money(totals['gross'])}</td></tr>"
        )
    else:
        parts.append(
            f"<tr><td>{_esc(t('quote.grand_total'))}</td>"
            f"<td class='n num'>{money(totals['net'])}</td></tr>"
        )
    parts.append("</tbody></table>")

    # -- options ------------------------------------------------------------------ #
    if display.show_options_comparison and len(draft.variants) > 1:
        parts.append(f"<h2>{_esc(t('quote.option'))}</h2>")
        parts.append('<table class="options"><thead><tr>')
        for header in (t("quote.option"), t("member.glass"), "U", t("quote.total"), "±"):
            parts.append(f"<th>{_esc(header)}</th>")
        parts.append("</tr></thead><tbody>")
        for row in draft.compare():
            u_value = f"{row['u_value']:.2f}" if row["u_value"] else "—"
            difference = (
                "—" if abs(row["difference"]) < 0.005
                else f"{'+' if row['difference'] > 0 else '−'}{money(abs(row['difference']))}"
            )
            finish = row["finish_hebrew"] if locale.code == "he" else row["finish"]
            parts.append(
                f"<tr><td>{_esc(row['name'])}</td><td>{_esc(row['glass'])} · "
                f"{_esc(finish)}</td><td class='num'>{u_value}</td>"
                f"<td class='n num'>{money(row['net'])}</td>"
                f"<td class='n num'>{difference}</td></tr>"
            )
        parts.append("</tbody></table>")

    # -- terms ---------------------------------------------------------------- #
    terms = display.payment_terms or ""
    # The shop's standing payment line ("עד 12 תשלומים באשראי"): on a large
    # job, how to pay is part of whether to say yes.
    try:
        from ..core.config import get_settings

        standing = (get_settings().payment_note or "").strip()
    except Exception:  # noqa: BLE001 - a quotation prints without it
        standing = ""
    if standing and standing not in terms:
        terms = f"{terms}\n{standing}" if terms else standing
    if display.notes:
        terms = f"{terms}\n{display.notes}" if terms else display.notes
    if hebrew and not internal:
        parts.extend(_payment_and_date(job, totals, draft, money))
    if terms:
        parts.append(f'<div class="terms">{_esc(terms)}</div>')
    if hebrew and not internal:
        # The signature lines and the footer travel together: a page with
        # nothing on it but the footer looked like a printing mistake.
        parts.append('<div class="closing">')
        parts.append('<div class="sign"><div>שם הלקוח</div><div>חתימה</div><div>תאריך</div></div>')

    # -- the internal sheet ------------------------------------------------------ #
    if internal:
        sheet = draft.internal_sheet()
        parts.append('<div class="internal">')
        parts.append("<h2>פנימי — לעולם לא בעותק הלקוח</h2>")
        parts.append("<table><tbody>")
        for label, value in sheet["breakdown_he"]:
            parts.append(
                f"<tr><td>{_esc(label)}</td><td class='n num'>{money(value)}</td></tr>"
            )
        parts.append(
            f"<tr><td><b>רווח על הפתחים, אחרי עריכות</b></td>"
            f"<td class='n num'><b>{money(sheet['margin_after_edits'])}</b></td></tr>"
        )
        if sheet["extras_net"]:
            parts.append(
                f"<tr><td>שורות נוספות (עלותן לא ידועה, לא נספרו ברווח)</td>"
                f"<td class='n num'>{money(sheet['extras_net'])}</td></tr>"
            )
        parts.append("</tbody></table>")
        if sheet["below_cost"]:
            parts.append('<div class="warn">המחיר של הפתחים נמוך מהעלות שלהם — בדקו מחירים ידניים והנחות.</div>')
        if sheet["overrides"]:
            kinds = {"unit_price": "מחיר ליחידה", "discount_pct": "הנחה באחוזים",
                     "description": "תיאור", "hidden": "הוסתר"}
            parts.append("<h2>עריכות ידניות</h2><table><tbody>")
            for override in sheet["overrides"]:
                stale = ' <span class="badge">החישוב זז מאז</span>' if override["stale"] else ""
                parts.append(
                    f"<tr><td class='num'>{_esc(override['element'])}</td>"
                    f"<td>{_esc(kinds.get(override['kind'], override['kind']))}: "
                    f"\u2066{_esc(override['value'])}\u2069{stale}</td>"
                    f"<td>{_esc(override['by'] or '—')}</td>"
                    f"<td>{_esc(override['reason'] or '')}</td></tr>"
                )
            parts.append("</tbody></table>")
        for warning in sheet["warnings"]:
            parts.append(f'<div class="warn">{_esc(warning)}</div>')
        parts.append("</div>")

    issued_by = quote.metadata.get("issued_by", brand.name)
    contact = [line for line in brand.contact_lines(locale.code)] if hasattr(brand, "contact_lines") else []
    parts.append(f"<footer>{_esc(issued_by)}" + "".join(f" &nbsp;|&nbsp; {_esc(c)}" for c in contact) + "</footer>")
    if hebrew and not internal:
        parts.append("</div>")
    parts.append("</div></body></html>")
    document = "".join(parts)
    _log.info(
        "Rendered %s quotation %s: %d line(s), %d option(s)",
        "internal" if internal else "customer",
        quote.quote_id,
        len(lines),
        len(draft.variants),
    )
    return document


def _visualisations(job: Any) -> list[tuple[str, str]]:
    """The saved pictures of this job's windows on the customer's house, the
    newest per opening, as embedded images — the PDF carries them."""
    if job is None:
        return []
    try:
        import base64

        from ..projects.attachments import AttachmentKind, attachments_for

        store = attachments_for(job.job_id)
        newest: dict[str, Any] = {}
        for item in store.of_kind(AttachmentKind.VISUALISATION):
            newest[item.element or item.name] = item
        found = []
        for item in list(newest.values())[:4]:
            path = store.path_of(item)
            if path.is_file() and path.stat().st_size < 4_000_000:
                kind = "png" if path.suffix.lower() == ".png" else "jpeg"
                data = base64.b64encode(path.read_bytes()).decode("ascii")
                found.append((item.caption or item.element or "", f"data:image/{kind};base64,{data}"))
        return found
    except Exception:  # noqa: BLE001 - a quotation prints without its pictures
        return []


def _payment_and_date(job: Any, totals: dict[str, float], draft: Any, money: Any) -> list[str]:
    """The shop's payment stages in shekels, and an installation date the
    shop can keep — each only when the shop has set what it rests on."""
    out: list[str] = []
    try:
        from types import SimpleNamespace

        from ..projects.payplan import shop_plan, view

        plan = shop_plan()
        if plan:
            account = SimpleNamespace(total_gross=totals["gross"], received=0.0, in_cheques=0.0)
            subject = job or SimpleNamespace(status=SimpleNamespace(value="won"), job_id="")
            stages = view(subject, plan=plan, account=account)
            if stages is not None:
                out.append("<h2>תנאי תשלום</h2><table class='stages'><tbody>")
                for stage in stages.stages:
                    out.append(f"<tr><td>{_esc(stage.hebrew)} (\u2066{stage.pct:g}%\u2069)</td>"
                               f"<td class='n num'>{money(stage.amount)}</td></tr>")
                out.append("</tbody></table>")
    except Exception:  # noqa: BLE001 - the quotation prints without the stages
        pass
    try:
        from ..promise import promise
        from ..quoting.labour_learning import norm_hours

        hours = sum(norm_hours(draft.variant().builds).values())
        said = promise(new_hours=hours, exclude_job=getattr(job, "job_id", "") or "")
        if said.install is not None:
            out.append(f"<div class='promise'>מועד התקנה משוער: <b>{_esc(said.install.strftime('%d/%m/%Y'))}</b>"
                       " — אם ההזמנה והמקדמה מאושרות השבוע, לפי העבודה שבתור אצלנו היום.</div>")
    except Exception:  # noqa: BLE001 - a date is not promised without its basis
        pass
    return out


__all__ = ["render_quotation"]
