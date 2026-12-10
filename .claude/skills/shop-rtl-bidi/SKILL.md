---
name: shop-rtl-bidi
description: ProfileOS adaptation of the Zakai project's "rtl-bidi" design skill. Use when building, restyling or reviewing any ProfileOS screen (profileos/ui/) or Hebrew interface text. Original scope — Right-to-left and mixed-direction correctness for Zakai's Hebrew and Arabic screens, letters and amounts. Use when a change touches a form field, an amount, a phone number, an email, a reference code, a URL, a date or a company name inside Hebrew or Arabic text; when adding or switching on the Arabi
---

> **Adapted for ProfileOS.** This skill was written for the Zakai web app and is kept here
> for its rules, not its file paths. Read every Zakai path as its ProfileOS equivalent:
> `globals.css` / `tailwind.config.ts` → `profileos/ui/theme.py` (palette tokens, the
> "Anodised" layer); components → `profileos/ui/widgets.py` and `pages.py`; `isolateLtr` →
> LRI/PDI (`⁦…⁩`); `formatAgorot` → the money helpers in `profileos/ui/`; Rubik → IBM Plex
> Sans Hebrew; a phone shot → `tools/screenshots.py OUT both`. ProfileOS is a desktop app
> used with a mouse, so hover states are allowed; motion stays opacity-only with a purpose.
> Where this file and `CLAUDE.md` disagree, `CLAUDE.md` wins.


# Zakai RTL and bidi pass

Goal: every Zakai screen reads naturally right to left in Hebrew and Arabic and still works left to right in
English and Russian, and no figure, code or address is reordered, cut or misread on the way. The first community is
Arabic speakers (CLAUDE.md, founder 18.11.2026), so Arabic is checked at the same quality as Hebrew, not after it.

Zakai's rules win over anything below: never fabricate an amount, money in integer agorot only, he.json first, and
an agent proposes while the person approves.

## What Zakai already has (check it is used, do not rebuild it)

- `<html lang dir>` per locale in `src/app/[locale]/layout.tsx`, from `dir` in `src/i18n/config.ts`
  (he, ar = rtl). Note `activeLocales` there: a locale that is not active is not served, whatever its JSON holds.
- Machine text is isolated globally in `src/app/globals.css`: `[dir="rtl"] .font-mono, [dir="rtl"] code`,
  `.zk-code-*`, `.zk-url-chip`, `.rf-num` (direction ltr + `unicode-bidi: isolate`). `src/lib/bidiIsolate.ts`
  and `src/lib/machineText.ts` are the helpers.
- `:lang(ar) { letter-spacing: 0 !important }` in `globals.css`: Arabic is never tracked.
- Hidden and bidi-control characters are stripped from outside text before it is read:
  `src/lib/validation.ts`, `src/lib/inbound/readableText.ts`, `src/lib/security/outsideText.ts`,
  `src/lib/audit/parseBill.ts`. Arabic-Indic digits are mapped in `src/lib/facts/normalize.ts` and
  `src/lib/billText/read.ts`.
- `field-bidi` (DL-0360) in `src/app/delight-g3.css` sets email/url/tel inputs to ltr, but only while
  `ZAKAI_FLAG_DELIGHT` carries that item. With the flag off the fields inherit rtl.

## Workflow

1. **Name the surface**: the files, the locales it renders in, and every value in it that is not words
   (amount, date, phone, email, ID number, claim reference, URL, company mark).
2. **Logical layout**: no `ml-/mr-/pl-/pr-`, `text-left/right`, `left-N/right-N`, `rounded-l/r`, `border-l/r`,
   `float-left/right` unless physical on purpose (a chart axis, a centred `left-1/2 -translate-x-1/2` pair, an
   HTML email). Use `ms/me/ps/pe/start/end/text-start/text-end/rounded-s/e`. Never fake RTL with
   `flex-row-reverse`, `order` or `space-x-reverse`.
3. **LTR islands**: phone, email, URL, ID number, card last four, IBAN, claim reference, code, version, plate
   number: `dir="ltr"` on the element, or `<bdi dir="ltr">` inline. A company name or anything the person typed:
   `<bdi>` (direction from its first strong letter). Spacing goes on the parent, not on the island (an island
   flips its own logical margins). Where markup cannot go (`title`, `placeholder`, `<option>`, a push, a
   `mailto:` subject), wrap with FSI U+2068 ... PDI U+2069, and only there.
4. **Fields**: `type="email" | "tel" | "url"`, `inputMode="tel"`, OTP and code fields carry `dir="ltr"` on the
   input itself (with `rtl:text-right` so the column lines up), not only through a flagged stylesheet. Free text
   (name, note) is `dir="auto"`.
5. **Digits a person types**: an Arabic phone keyboard types ٠-٩ and the Arabic decimal mark ٫ (U+066B); a
   Persian one types ۰-۹. Every parser that turns typed text into agorot must map those to 0-9 first, or say in
   the error which digits it read. JS `\d` matches ASCII only, with or without the `u` flag. Normalising digits
   never invents a figure: an amount that still does not parse stays `null`, never `0`.
6. **Formatting figures**: integer agorot to text through one formatter in the active locale with an explicit
   numbering system (`-u-nu-latn` unless the founder decides otherwise for Arabic), `tabular-nums`, and the
   currency sign placed by `Intl`, never by string concatenation. Never `${n}%` or `"₪" + x` in a sentence the
   other locales also render.
7. **Mirroring**: chevrons, back/next, send, reply and step arrows mirror (`rtl:-scale-x-100` on the icon);
   logos, company marks, the Zakai logo, play controls, checkmarks, clocks and anything with digits never do.
   Transforms, swipe signs, `scrollLeft` (negative in rtl) and ArrowLeft/ArrowRight follow the direction.
8. **Arabic typography**: no letter-spacing, no faux italic, no `uppercase` styling as the only emphasis, body
   line-height 1.7-1.9, an Arabic-capable face first in the stack for `:lang(ar)`, digits that match it.
9. **Strings**: no sentence built by concatenation; ICU placeholders and plurals (Arabic has six forms);
   Arabic punctuation (، ؛ ؟) written by the translator, not appended in code; he.json first, then ar.json at the
   same quality (CLAUDE.md non-negotiable 8).
10. **Hostile bidi**: a bidi override (U+202A-U+202E, U+2066-U+2069) or a tag character inside outside text (a
    bill, a reply, an MCP argument) is a content-hiding trick. It is stripped before reading and before showing,
    and never written into a letter Zakai prepares.
11. **Look at it**: 390 px, he and ar, LTR and RTL; a shot of every screen touched.

## Report

One block per finding, the person's harm first:

```
[SEVERITY] what the person sees or loses
Location: path:line
Locale(s): he | ar | both
Fix (proposed): the smallest change, with the logical class or the parser line
```

Blocker: a figure, code or address that reads wrong, or a typed amount that is refused or misread. Major: a field
whose caret, selection or punctuation jumps. Minor: alignment or spacing. Say plainly what was not looked at (no
device, Arabic not active, a flag off).

## Provenance

- Source: https://github.com/miraya-dev/rtl-ready, path `skills/rtl-ready/` (SKILL.md and references/
  bidi-text.md, mirroring.md, logical-css.md, typography.md, i18n-wiring.md), commit
  `419849be235b316ce48612302f653207e4deb44d`. Idea for point 10 from
  https://github.com/mohammad-abbasi-sh/bidi-skills, `skills/rtl-text/SKILL.md`, commit
  `f78c7d483f1b5df2d25449d3b97bd6a4a16c86cb`.
- Licence: both MIT. rtl-ready: Copyright (c) 2026 Moncef El hirech (Miraya). bidi-skills: Copyright (c) 2026
  Mohammad Abbasi. Permission is hereby granted, free of charge, to any person obtaining a copy of this software
  and associated documentation files (the "Software"), to deal in the Software without restriction, including
  without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
  the Software, and to permit persons to whom the Software is furnished to do so, subject to the following
  conditions: The above copyright notice and this permission notice shall be included in all copies or substantial
  portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.
- Read day: 19.11.2026. Read in full: rtl-ready SKILL.md and its five references; bidi-skills SKILL.md.
- Kept, rewritten for Zakai: the logical-CSS table, LTR islands and `<bdi>`, the field rules, digit choice and
  normalisation, mirroring rules, Arabic typography, the never-concatenate rule, the hostile bidi-control warning.
- Removed, and why: `scripts/scan.mjs` and its `--fix` mode (a script; non-negotiable 11, and Zakai already has
  none of the physical classes it targets); `bidi_check.py` (a script); the plugin and marketplace manifests and
  the CI workflow (install paths); `${CLAUDE_SKILL_DIR}` commands; Persian ZWNJ rules (Zakai serves no Persian);
  MUI/Ant/Bootstrap/Vue/Angular sections (not Zakai's stack); the `ar-MA`/MAD currency examples (replaced by
  integer agorot through one formatter).
- Conflicts, our rules won: upstream lets the agent apply fixes with `--fix`; here the skill proposes only.
  Upstream formats floats (`nf.format(1299.5)`); Zakai formats integer agorot only.
