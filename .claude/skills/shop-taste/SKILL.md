---
name: shop-taste
description: ProfileOS adaptation of the Zakai project's "taste" design skill. Use when building, restyling or reviewing any ProfileOS screen (profileos/ui/) or Hebrew interface text. Original scope — Anti-slop taste pass for a Zakai screen or its copy, before a pull request or a phone shot is shown to the founder. Use when building, restyling or reviewing anything under src/app/[locale] or src/components that a person sees, when a screen "looks generic, robotic or AI-made", or when writing Hebre
---

> **Adapted for ProfileOS.** This skill was written for the Zakai web app and is kept here
> for its rules, not its file paths. Read every Zakai path as its ProfileOS equivalent:
> `globals.css` / `tailwind.config.ts` → `profileos/ui/theme.py` (palette tokens, the
> "Anodised" layer); components → `profileos/ui/widgets.py` and `pages.py`; `isolateLtr` →
> LRI/PDI (`⁦…⁩`); `formatAgorot` → the money helpers in `profileos/ui/`; Rubik → IBM Plex
> Sans Hebrew; a phone shot → `tools/screenshots.py OUT both`. ProfileOS is a desktop app
> used with a mouse, so hover states are allowed; motion stays opacity-only with a purpose.
> Where this file and `CLAUDE.md` disagree, `CLAUDE.md` wins.


# Zakai taste

A model writes the screen that fits the most apps. Zakai's screens must fit one person, one company and one sum. This
skill is the list of habits that make a screen read as machine-made, each with the move that replaces it, held to the
rules Zakai already has. Where an outside rule disagrees with ours, ours wins; the conflicts are listed at the end.

Read first, every time: `CLAUDE.md` ("Zero effort", item 5, the reference look), `docs/DESIGN_RULES_HE.md`,
`docs/DESIGN_RULEBOOK_HE.md`. The reference screen is the cases list: `src/app/[locale]/chats/page.tsx`,
`src/components/chats/CaseCardRow.tsx`, `src/lib/chats/caseCard.ts`.

This skill runs nothing. It has no script, no hook and no network call. The only commands it names are the repo's own
tests, which already run in CI.

## 1. The screen: one object, one line, one button

Before looking at pixels, write four lines for yourself (not on the screen):

1. Who opens this screen, and what are they trying to finish?
2. The one object the eye must find first (a company's mark with its sum, a clock, a key to press).
3. The one plain Hebrew line that says what happens here and what Zakai does next.
4. The one action. At most one filled button in any state (`src/lib/design/oneAsk.test.ts` holds part of this).

Then check the screen against them:

- **The company's real mark** through `src/components/ProviderMark.tsx` and `src/lib/providerLogos.ts`, in its own
  colours. A bare initial only where no mark exists. Never a drawn look-alike, never a recoloured logo.
- **Zakai's own logo whole** in every state (`src/components/Logo.tsx`).
- **One figure.** The person's own amount, sourced (non-negotiable 1), in integer agorot formatted by
  `formatAgorot` in `src/lib/money.ts`, never a local `₪${n/100}` helper.
- **Ordered by whose turn it is**; finished things folded behind one tap; an empty state that invites one bill photo.
- **Two boxes deep at most.** A card may hold a list; a list row never holds a card. No card in a card.
- **Small grey text is for labels, dates and sources only.** A screen that ends in four or five `text-caption
  text-ink-soft` lines under its button is a paragraph in disguise: keep the one that carries a source or a law, fold
  the rest behind one disclosure.

## 2. The copy tells (Hebrew first; the same holds in ar, en, ru)

Model copy is recognised by clusters, not by one word. Count them in the strings the screen renders
(`messages/he.json` first, non-negotiable 8).

**Ban, one is a tell:**

- Filler that stands in for a fact. In Hebrew: "חוויה", "מסע", "בקלות ובמהירות", "בלחיצת כפתור", "פתרון מקיף",
  "חכם" about ourselves, "מהפכני", "ללא מאמץ" as a slogan (the zero-effort rule is shown, never claimed). In English:
  seamless, effortless, unlock, empower, powerful, robust, next-level, game-changer. Replace the word with the fact it
  hides: the number of taps, the day, the sum, the company.
- Stock lines: "ברוכים הבאים ל…", "מוכנים להתחיל?", "הכל במקום אחד", "תגידו שלום ל…", "אל תחפשו יותר".
- Residue: a placeholder (`[שם]`, `{{x}}`, lorem ipsum), markdown asterisks on screen, "בטח!" or "שאלה מצוינת".
- Invented specifics or proof: a count of users, a percentage, a quote, a review, a "10,000 people already". Only what a
  row in the database or a kept source says (non-negotiable 1; "Fake traction metrics in UI" is an anti-pattern).
- A promise to call back (non-negotiable 6), a claim that something was filed when it was only drafted.
- Virtue words about Zakai: "שקוף", "הוגן", "אמין", "בכנות", "פשוט" about ourselves. Show it with a fact (who pays,
  what is kept, which source) instead.
- The long dash in the middle of a sentence, exclamation marks in body copy, emoji as bullets or in buttons
  (`src/lib/design/slopRules.ts` already counts sparkles and gradient text).

**Cap, fine once a screen, a tell when repeated:**

- Two-fragment headings ("חשבון אחד. כל הכסף."), "לא X אלא Y" and its substitutes ("במקום", "בלי ה…"), runs of "בלי X,
  בלי Y", a dry closing line on every paragraph, a strip of three figures each over a one-word label.
- The section template: label, slogan heading, two-line lede, three equal cards with icons, centred. This is the
  "hero of equal-weight cards" the look gate forbids.

**The moves that replace them:**

- A heading names a thing: the company, the bill, the day, the sum. Never a slogan, never a question.
- A button is a verb and what the person gets, 1 to 4 words ("לשלוח את המכתב", "לצלם חשבון"), never "עוד", "למידע
  נוסף", "לחצו כאן".
- Numbers sit in the sentence they prove, with their unit and their source.
- Microcopy carries the voice: the error says which field and what to type; the sent line repeats the button's words
  and says what happens next and when; the empty state invites the one photo.
- Read every line aloud as Zakai talking to the person. A sentence you would not say out loud is cut
  (`docs/DESIGN_RULEBOOK_HE.md`, check 4). Then the rival test: put another app's name in the heading. If it still
  reads true, it says nothing about this person's case.
- Over-correction: after the fixes, look for the habit that replaced the one removed (every sentence a fragment,
  everything in pairs, "במקום" multiplying). A rule that made a sentence worse is broken on purpose, and you say so.

## 3. Motion: answers, never decoration

Zakai's motion law is `docs/DESIGN_RULES_HE.md` section 5 and `src/lib/design/motionRules.test.ts`. On top of it:

- **Only `transform` and `opacity` move.** Never `transition: all`, never width, height, top, left, margin or padding.
  A progress line fills by `scaleX`, and in right-to-left it grows from the right edge (`origin-right`, or a logical
  equivalent), not from the left.
- **Frequency decides.** What is touched many times a day does not move; a tab switch, a search or a menu changes at
  once. A screen opened once (a call that was answered, a saving verified) may feel.
- **Every motion names its purpose in a few words** ("the representative answered", "the press was felt"). A motion
  with no purpose is cut.
- **Nothing moves because the page scrolled**: no card that fades or rises into view, no parallax, no scroll-jacking.
  A programmatic scroll (`window.scrollTo`, `scrollIntoView`) is `behavior: "smooth"` only when the person has not
  asked for reduced motion.
- **No overshoot in interface steps.** Spring only on gestures (`--ease-spring` is the exception, not the default).
- **Reduced motion and `html[data-perf]` / `html[data-moving]`**: everything rests on its finished frame and nothing
  stays hidden. A loop that runs past five seconds is either inside an agent surface that is waiting for something
  real (a call on hold) or has a way to stop.
- Focus rings never animate.

## 4. One system

- **The palette that exists.** Colours come from the tokens in `src/app/globals.css` and `tailwind.config.ts`
  (`ink`, `ink-soft`, `surface`, `raised`, `line`, `money`, `money-ink`, `verify`, `verify-text`, `danger`, `amber`).
  A raw `rgba(...)` or hex inside a component (`bg-[rgba(...)]`) is a finding: name the token or add one in the open.
  A company's own colour belongs inside its own mark, nowhere else.
- **Rubik only**, the two weights the layout loads (`src/app/[locale]/layout.tsx`); heavy for headings and sums.
- **Glass only on bars and sheets** (top bar, bottom bar, a sheet that opens). Money always on a solid surface.
- **One button pair** (one filled, one quiet), one radius family, one hairline, one link look per screen.
- **Tabular numerals on every sum, clock and date** (`tabular-nums`, `.font-display`); a sum never truncates with an
  ellipsis; an amount, a phone number, a reference or a key sequence is isolated so its order never flips in RTL
  (`isolateLtr` in `src/lib/bidiIsolate.ts`, or `dir="ltr"` on the element).
- **Touch targets 44 px** (`min-h-11`, or `zk-hit` for a text link). `min-h-10` (40 px) is under it.

## 5. Never

- A banner, popup or permission ask on entry (`src/lib/promptPolicy.test.ts`).
- A carousel, a timed rotation, a logo marquee, a card that tilts at the cursor, a magnetic button.
- Twinkling, glitter, hue cycling, scrambled text: every change shows a state, a step or real data.
- Stock photos of smiling people, a drawn imitation of a real company's logo.
- A caption that apologises for or explains a picture.
- Editing a shared component or `globals.css` to make one screen pass, without saying which other screens it touches.

## 6. How to run it

1. The four lines of section 1.
2. A phone shot at 390 px wide, `dir="rtl"`, Hebrew, of every state the change touches (idle, loading, empty, one item,
   many, error, a long company name). `docs/LOCAL_LOOP.md` says how to run the app; the look gate's agent says how to
   shoot. No shot, then say "not seen" and review the code only.
3. Walk sections 1 to 5 against the shot and the code. Each finding: the file and line, what the person sees or does
   differently, which rule, the concrete change.
4. `npx vitest run src/lib/design` stays green (it holds the countable part of this list).
5. Hand the screen to `zakai-look-gate` for the verdict.

## Conflicts with the outside source, and who wins

| Outside rule (taste-skill) | Zakai rule | Winner |
|---|---|---|
| Every page has a hero entrance and one or two "dealt moments" | Frequency decides; most screens do not move; no ask or show on entry | Zakai |
| Hover micro-animations on every card, button and photo | Phone first; there is no hover on a phone; press feedback only (`zk-press`) | Zakai |
| Fixed header opaque, "no blur or transparency" | Glass on bars is the founder's choice (`DESIGN_RULEBOOK_HE.md`), money on solid | Zakai |
| One accent at most, interface 90 to 95% neutral | Turquoise money, verify blue, amber countdown, the aurora the founder kept | Zakai |
| "Never violet" as a page rule | Zakai has `--violet` / `verify-text` in its own palette; the palette that exists wins | Zakai |
| Dealing palettes, fonts and heroes by script | One palette, Rubik, one reference look | Zakai |
| Real photographs as the lead visual | Real company marks lead; photos only where the founder asked (`DESIGN_RULEBOOK_HE.md`) | Zakai |
| Curly quotes in copy | Hebrew uses its own gershayim and quotation conventions | Zakai |
| No caption under a visual | Kept as is | both |
| No invented proof, figures, names | Kept, and stricter (non-negotiable 1) | both |

## Provenance

- Source: https://github.com/Leonxlnx/taste-skill
- Commit: `f6b76575f949707b4e3c37cd86cb44b0b98643e8`
- Licence: MIT, Copyright (c) 2026 Leonxlnx (the full notice is reproduced below, as MIT requires for a substantial
  portion; this file is a rewrite, not a copy).
- Read on 19.11.2026, read-only clone; nothing run, installed or linked.
- Files read in full and drawn from: `skills/taste-skill/SKILL.md`, `references/copy.md`, `references/copy-tells.md`,
  `references/copy-voice.md`, `references/copy-moves.md` (its microcopy part), `references/motion.md`,
  `references/system.md`, `references/cards.md`, `references/icons.md`, `references/perf.md`, `references/gate.md`.
  Headings only (website-only material, nothing taken): `layout-v4.md`, `sections.md`, `sections-library.md`,
  `moments.md`, `photos.md`, `effects-*.md`, `scenes.md`, `backgrounds.md`, `diagrams.md`, `copy-registers.md`.
- Kept, rewritten in our own words around Zakai: the copy tells and their fixes (ban, cap, over-correction, read aloud,
  the rival's-name test), the two-boxes-deep rule, transform/opacity-only motion with a stated purpose, no scroll
  reveals, no overshoot, reduced motion resting on the finished frame, one-system discipline, small grey text for
  labels only, real logos never redrawn or recoloured.
- Removed, and why:
  - The frontmatter `hooks: Stop:` entry that runs `node .../scripts/gate.mjs --hook claude` on every stop, searching
    `$CLAUDE_PLUGIN_ROOT`, `$CLAUDE_PROJECT_DIR` and `$HOME` for the script and writing `.taste-skill/*` files: a hook
    that executes outside code automatically widens what a session does without a person's tap.
  - `references/gate.md`'s instructions to add the same Stop hook to `.claude/settings.json`, `.codex/hooks.json` and
    `.agents/hooks.json`: widens permissions in the project settings.
  - Every script (`scripts/*.mjs`: `gate`, `consistency`, `copy-lint`, `perf`, `shoot`, `start`, `moments`, `icons`,
    `photos`, `effects`) and every asset (`assets/**`: CSS, JS, WebGL effects, components): executable code. Of these,
    `photos.mjs` calls `commons.wikimedia.org` and `picsum.photos`, `icons.mjs` calls `cdn.jsdelivr.net`, `start.mjs`
    writes Google Fonts links (data out to third parties); `gate.mjs`, `icons.mjs`, `effects.mjs` and
    `consistency.mjs` spawn child processes and a headless Chrome with remote debugging.
  - `install.sh` (symlinks into `~/.claude/skills`), `.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`
    (marketplace manifests), `.github/workflows/check-skills.yml` (an `npm install` in CI).
  - `library/palettes.json`, `library/type.json`: not copied; Zakai has one palette and one font.
  - Everything about marketing websites (heroes, one section per screen at 1440, dealt moments, shader effects,
    photographs as the lead, place/product/service kinds, contacts and maps): Zakai is a phone app, not a company site.

```text
MIT License

Copyright (c) 2026 Leonxlnx

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
