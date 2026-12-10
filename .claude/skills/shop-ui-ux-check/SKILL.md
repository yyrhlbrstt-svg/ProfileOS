---
name: shop-ui-ux-check
description: ProfileOS adaptation of the Zakai project's "ui-ux-check" design skill. Use when building, restyling or reviewing any ProfileOS screen (profileos/ui/) or Hebrew interface text. Original scope — The usability and accessibility checklist for a Zakai phone screen, in priority order (accessibility, touch, speed, layout, type and colour, motion, forms, navigation, charts), every rule bent to Hebrew right-to-left at 390 px. Use before a pull request that changes a screen in src/app/[locale] or s
---

> **Adapted for ProfileOS.** This skill was written for the Zakai web app and is kept here
> for its rules, not its file paths. Read every Zakai path as its ProfileOS equivalent:
> `globals.css` / `tailwind.config.ts` → `profileos/ui/theme.py` (palette tokens, the
> "Anodised" layer); components → `profileos/ui/widgets.py` and `pages.py`; `isolateLtr` →
> LRI/PDI (`⁦…⁩`); `formatAgorot` → the money helpers in `profileos/ui/`; Rubik → IBM Plex
> Sans Hebrew; a phone shot → `tools/screenshots.py OUT both`. ProfileOS is a desktop app
> used with a mouse, so hover states are allowed; motion stays opacity-only with a purpose.
> Where this file and `CLAUDE.md` disagree, `CLAUDE.md` wins.


# Zakai UI/UX check

A screen can follow the reference look and still fail a thumb, a screen reader or a slow phone. This is the list that
catches that, in the order that costs a person the most. Every rule is checkable: it names a size, a ratio, a state or
a file. Zakai's own rules come first (`CLAUDE.md`, `docs/DESIGN_RULES_HE.md`, `docs/DESIGN_RULEBOOK_HE.md`,
`docs/ACCESSIBILITY_TESTING.md`); where an outside rule disagrees, the conflict is listed at the end and ours wins.

This skill runs nothing and fetches nothing. The search script, data files and installers of the source were not
adopted (see Provenance). The only commands it names are the repo's own.

## How to use it

1. Name the screen, its states, and the one action (the same four lines as `zakai-taste`).
2. Open it at 390 x 844, `dir="rtl"`, Hebrew, signed out and signed in where both exist; also 320 wide for overflow,
   once with "reduce motion" on, once at 200% text size. Playwright with the pre-installed Chromium is enough.
3. Walk sections 1 to 9 in order. Stop and report at the first CRITICAL failure that blocks the one action.
4. Each finding: `file:line`, what the person sees or cannot do, the rule id below, the change, the state that proves it.

## 1. Accessibility (CRITICAL)

- `a11y-contrast`: body text 4.5:1 on its real surface, large text (24 px, or 19 px bold) and icons that carry meaning
  3:1. Measure on the composed result (glass bar over a busy card, `ink-soft` on `raised`), not on the token alone.
  `src/lib/design/contrast.test.ts` holds the token pairs.
- `a11y-focus`: every control shows a visible focus ring that does not animate and is never hidden under the top bar
  or the bottom tab bar (`--bottom-nav-h`). Tab order follows the reading order, which in Hebrew is right to left.
- `a11y-names`: an icon-only button has an `aria-label` from next-intl; a decorative icon beside its text is
  `aria-hidden`; a company mark that stands alone carries the company name.
- `a11y-live`: a status that changes on its own (a call that is answered, a reading that finishes, a count) is
  announced once as a whole phrase (`aria-live="polite"` or `role="status"`); `role="alert"` only for what needs the
  person now. Never two live regions announcing the same change.
- `a11y-not-colour`: money in, money out, a passed deadline, an error: sign, word or icon as well as colour.
- `a11y-lang`: every page has `lang` and `dir`; a run of LTR inside Hebrew (a phone, a sum, a reference, a key
  sequence, a URL) is isolated (`isolateLtr` in `src/lib/bidiIsolate.ts`, `<bdi>`, or `dir="ltr"` on its own element).
- `a11y-motion`: under `prefers-reduced-motion` every animation and every programmatic smooth scroll is off, and
  nothing that was waiting for an animation to end stays hidden.
- `a11y-escape`: every sheet, dialog and multi-step flow has a visible way back or out; the system back gesture works.

## 2. Touch (CRITICAL)

- `touch-44`: every target 44 x 44 px (`min-h-11`), or a text link marked `zk-hit` (the 44 px band in `globals.css`).
  `min-h-10` (40 px) and a bare underlined caption link are under it. Measure with `getBoundingClientRect` at 390 px.
- `touch-gap`: 8 px between neighbouring targets; `npm run verify:thumb` fails when a `zk-hit` band covers a neighbour.
- `touch-thumb`: the one action within the thumb's reach at the bottom of the visible area, and never under the
  floating tab bar or the camera button.
- `touch-feedback`: a press answers within 100 ms (`zk-press`), without changing the element's size in layout.
- `touch-no-hover`: nothing is only reachable by hover; nothing is only reachable by a swipe.
- `touch-busy`: a button that starts a request shows that it is working (spinner inside the button only) and cannot be
  sent twice; the button keeps its width.

## 3. Speed (HIGH)

- `perf-skeleton`: anything that takes longer than about 400 ms shows the shape of what is coming (skeleton), not a
  page spinner (`docs/DESIGN_RULES_HE.md` section 7).
- `perf-no-shift`: images and logos have width and height; async content has its space reserved; layout shift under
  0.1. A count or a clock that changes keeps its width (`tabular-nums`).
- `perf-weight`: a new client component, font or third-party script on a hot page is measured before and after
  (`zakai-perf` skill, `npm run speed`). No third-party script without a line in the vendor register.
- `perf-lists`: a list that can pass 50 rows is paged or virtualised.
- `perf-weak-phone`: heavy effects stop under `html[data-perf]` and while a finger scrolls (`html[data-moving]`).

## 4. Layout (HIGH)

- `layout-no-sideways`: no horizontal scroll at 320 and 390; a long unbroken token wraps (`overflow-wrap`), a sum does
  not.
- `layout-safe-area`: fixed bars respect `env(safe-area-inset-*)`; the last item of a scrolling list is never under
  the bottom bar.
- `layout-hierarchy`: weight follows the person's decision, by size, weight and space, not by colour alone. One figure,
  one line, at most one filled button (`src/lib/design/oneAsk.test.ts`).
- `layout-progressive`: what is not needed for the one action is folded (a `<details>` with a 44 px summary), never
  stacked as four lines of small grey text under the button.
- `layout-rtl`: arrows, chevrons, timelines (latest month on the right), progress fills (from the right), shadows and
  corner radii mirror. A `left`/`right` or `origin-left` class in a component is a question to answer, not a default.
- `layout-spacing`: the 4/8 px rhythm; a z-index from the existing layers, not a new number.

## 5. Type and colour (MEDIUM)

- `type-size`: running text 16 px; nothing a person must read under 13 px (`text-micro`, 12 px, is for timestamps and chip counts
  as `tailwind.config.ts` says, not a sentence).
- `type-line`: body line height 1.5 to 1.75; a line about 35 to 60 characters on a phone.
- `type-numbers`: tabular numerals on every sum, clock, date and key; one money formatter (`formatAgorot` in
  `src/lib/money.ts`), never a local reimplementation; never an ellipsis inside a number, a date or a sum.
- `type-wrap`: wrapping before truncation; when a company name must truncate, its full name is reachable.
- `colour-tokens`: colours from `src/app/globals.css` and `tailwind.config.ts`; no raw `rgba()` or hex in a component;
  dark and light checked separately where both exist.

## 6. Motion (MEDIUM)

- `motion-props`: only `transform` and `opacity` (`src/lib/design/motionRules.test.ts`); never `transition: all`;
  never width, height or position.
- `motion-meaning`: each animation shows a cause and its effect; one or two moving things in view at most.
- `motion-timing`: interface steps under 300 ms; leaving faster than arriving; one curve (`--ease-live`) for interface
  steps; no overshoot except on a gesture.
- `motion-interruptible`: a tap during an animation acts at once; correctness never depends on an `animationend`.
- `motion-frequency`: what is used many times a day does not animate (tabs, search, menu).

## 7. Forms (MEDIUM)

- `form-label`: a visible label above every field; the placeholder is an example, never the label
  (`src/lib/design/formRules.test.ts` holds part of this).
- `form-prefill`: a field Zakai can fill arrives filled for a one-tap check; a field the person still types is
  registered with its reason in `src/lib/zeroEffort/flows.ts` (CI counts them).
- `form-keyboard`: `inputmode` and `autocomplete` that open the right phone keyboard; paste always allowed; a field
  with a known shape is formatted while typing and cleaned on submit, never refused for its shape.
- `form-choices`: two or three options are visible radios or tiles, up to five a segmented control, more a list.
- `form-errors`: checked on submit or blur, not per keystroke; the error under its field, linked by
  `aria-describedby`, says the field and what to type; the first failed field takes focus; typed text is kept.
- `form-success`: success only after the server answered; the sent line repeats the button's words and says what
  happens next. Never "we will call you back" (non-negotiable 6).
- `form-destructive`: a destructive action is separated from the one action and asks once; an undo where possible.

## 8. Navigation (HIGH)

- `nav-tabs`: the bottom bar holds at most five top-level places, each with icon and word, the current one marked.
- `nav-back`: back returns to where the person was, with scroll, filters and typed text kept.
- `nav-deep-link`: every state a notification or a letter points to has its own URL (`?case=`, `?company=`).
- `nav-focus-route`: after a route change, focus moves to the main heading.
- `nav-no-ask-on-entry`: no banner, popup, install or push ask on arrival (`src/lib/promptPolicy.test.ts`).

## 9. Charts (LOW)

- `chart-rtl`: months read right to left; axis labels with units; values labelled directly when there are few.
- `chart-text`: a one-line text summary or a table beside the chart; colour is never the only key.
- `chart-empty`: an empty chart invites the one bill photo; a failed load says so with a retry.

## Conflicts with the outside source, and who wins

| Outside rule (ui-ux-pro-max) | Zakai rule | Winner |
|---|---|---|
| `spring-physics`: prefer spring curves for a natural feel | Spring only on gestures; interface steps on one curve with no overshoot | Zakai |
| `stagger-sequence` and scroll reveals (GSAP presets) | Nothing moves because the page scrolled; frequency decides | Zakai |
| `state-transition`: every state change animates | Frequent states change at once (tabs, search, menu) | Zakai |
| `required-indicators`: mark required fields with an asterisk | Fewer fields; each typed field justified in the zero-effort registry | Zakai |
| `toast-dismiss` 3 to 5 s | A result stays on the screen as one line; no toast for a money result | Zakai |
| `no-emoji-icons`, "use Lucide/Heroicons" | Real company marks first (`ProviderMark`), filled icons (founder's taste) | Zakai |
| `color-palette-from-product`, style search, font pairing | One palette, Rubik, the reference look | Zakai |
| `web-target-size` 24 px (WCAG AA) | 44 px (`zk-hit`) | Zakai (stricter) |
| Smooth scroll on anchors (`ux-guidelines.csv` row 1) | Only without reduced motion | Zakai |

## Provenance

- Source: https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- Commit: `2de1134dc4d1cfe112934611ae5803ae17a1bd7e`
- Licence: MIT, Copyright (c) 2024 Next Level Builder (notice below). This file is a rewrite; rule ids are kept where
  they are the source's, so a reader can trace them.
- Read on 19.11.2026, read-only clone; nothing run, installed or linked.
- Files read in full and drawn from: `.claude/skills/ui-ux-pro-max/SKILL.md`, `references/quick-reference.md`,
  `references/pro-rules.md`, `.claude-plugin/plugin.json`, `stack/.claude/agents/design-review.md`,
  `stack/.mcp.json`, `stack/.claude/settings.json`. Sampled (headers and the rows quoted above): `data/ux-guidelines.csv`,
  `data/motion.csv`. Scanned for network calls and processes: `scripts/*.py`.
- Also from https://github.com/bergside/awesome-design-skills (commit `f631a09b4fcc0166f2e2c1a8c81906ef680c57e8`, MIT,
  Copyright (c) 2026 Bergside), one idea, rewritten: "no rule depends on an adjective alone; anchor each to a token, a
  threshold or an example" (its shared Quality Gates section). That is why every rule here names a number, a state or
  a file.
- Kept: the priority order, the rules of the ten categories that apply to a Hebrew phone app, the pre-delivery
  checklist folded into sections 1 to 9, the observe-first habit of the source's design-review agent (states, long
  strings, console) as "How to use it" step 2.
- Removed, and why:
  - Every instruction to run `python ${CLAUDE_PLUGIN_ROOT}/.../scripts/search.py` (with `--persist`, `--output-dir`,
    `--force`, `--preview`, `--tokens`): executable code that writes `design-system/*` files into the project.
    `preview.py` writes HTML that preconnects to `fonts.googleapis.com` and `fonts.gstatic.com` (data out).
  - `stack/.claude/settings.json`: `enableAllProjectMcpServers: true` and allow-rules for `Read(//home/**)`,
    `npx playwright:*`, `node scripts/design-audit.mjs:*` and three MCP servers. Widens permissions.
  - `stack/.mcp.json`: three MCP servers fetched unpinned at run time (`npx -y @playwright/mcp@latest`,
    `chrome-devtools-mcp@latest`, `shadcn@latest mcp`). Network installs, not pinned.
  - `stack/scripts/setup.sh`, `stack/scripts/design-audit.mjs`, `cli/**` (an installer that downloads from GitHub,
    `cli/src/utils/github.ts`), `gallery/**`, all `scripts/**` and their tests: executable code.
  - The sibling skills `brand`, `design`, `design-system`, `slides`, `banner-design`, `ui-styling` (logo, slide and
    banner generation, Tailwind/shadcn config generators, bundled fonts): not design review, and they carry scripts.
  - All data CSV/JSON (styles, 194 palettes, 74 font pairings, 1,935 Google Fonts, GSAP presets): not copied. Zakai has
    one palette and one font; a palette search would pull screens away from the reference look.
  - The `model: sonnet` and `tools: mcp__playwright, mcp__chrome-devtools` lines of the design-review agent.

```text
MIT License

Copyright (c) 2024 Next Level Builder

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

```text
MIT License

Copyright (c) 2026 Bergside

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
