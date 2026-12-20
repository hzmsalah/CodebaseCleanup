# Design direction: "<!-- TEMPLATE: the direction in a few words, e.g. "Editorial density, warm neutral palette" -->"

Not normative: the rules are in `SPEC.md` Section 9.1 (tokens), 9.2 (styling rules), 9.4 (layout and components) and
2.4 (UI/UX requirements). This file explains the intent behind them, so later choices can follow it. Chosen in
<!-- TEMPLATE: phase and date -->.

The mockups live <!-- TEMPLATE: where, and who owns them -->. Coding agents can't open a design canvas, so everything needed to
build the design is written down here and in the spec.

## Who uses it, and where
<!-- TEMPLATE: the main users, their device and setting, and how often they come back. This decides most of what
follows:
- on the move, on a phone, a few seconds at a time: designed for the phone first, primary actions within thumb
  reach, little on each screen;
- at a desk, for hours: dense tables, several panes, keyboard shortcuts, still usable on a phone;
- both: say which one each page is for. -->

## Principles
<!-- TEMPLATE: three to five choices, each with its reason. Answer these to find them:
1. **What is the hero?** The one thing each main page exists to show or do. It is the largest thing on the page, and
   nothing competes with it above the fold.
2. **What can wait?** Show what most people need first; put the rest behind a tab, an expander or a details page.
   Remove what nobody needs, hide what few need, shrink what must stay, then arrange what's left.
3. **What should people pick instead of remember?** Recent items, sensible defaults, suggestions as they type, and
   choices they can see instead of codes they must recall.
4. **What does colour mean?** Each colour has one job (accent, status, selection). A starting balance is mostly
   neutral surfaces, a secondary colour for structure, and one accent kept for actions and the hero, roughly
   60/30/10. Every coloured state also has a word or icon.
5. **Which conventions do we follow on purpose?** Platform habits (back gestures, where the menu and cart live),
   local ones (right-to-left reading, number and date formats), and any we break, with the reason. -->

## Layout at a glance
<!-- TEMPLATE: the bands and regions of each main page, top to bottom, and how they change between phone and
desktop. -->

## Tokens
<!-- TEMPLATE: the primitive palette in a sentence (e.g. "olive neutrals, one gold accent, green and orange for
status"), and what each semantic token is for. The values themselves are in Section 9.1. -->

## Space and scale
The rules are in Section 9.1 (D-15, D-16); this is why they're there.
- **Everything scales with the text.** People who enlarge their text use the browser's text-size setting more often
  than zoom. Zoom scales `px` and `rem` alike, but the text-size setting changes only the root font size, so a layout
  in `px` keeps its widths while its text grows, and it overlaps. A pixel-sized table looks right at 100% and
  overlaps at 150%. In `rem`, the whole layout grows together, and a container query in `rem` turns a table that
  no longer fits into stacked rows on its own.
- **Space says what belongs together.** Four levels (inside a control, related items, groups, sections), each
  clearly larger than the one inside it, let the eye group things without extra borders or boxes. Squint at a
  screen: the groups should still be obvious.
- **Calm and even beats tight.** The same kind of thing is spaced the same way everywhere, edges line up, and a
  heading belongs to the text below it. Irregular gaps read as mistakes even when nobody can name them.
<!-- TEMPLATE: say whether the product is dense (tables, tools: the smaller end of each level) or airy (marketing,
reading: the larger end), and any place that breaks the scale on purpose, with the reason. -->

## What we avoid
- Dark patterns: pre-ticked consent, a "No thanks, I don't want to save money" style decline, hidden costs or steps,
  and a destructive choice styled to look like the safe one.
- Dashboards that show everything at once; each screen has one job (see "What can wait?").
- Inconsistent controls: the same action looks and behaves the same everywhere, through the shared UI primitives in
  Section 9.4.
<!-- TEMPLATE: add the project's own. -->

## What the mockups showed that comes later
<!-- TEMPLATE: features in the mockups that a later phase builds, with the phase and the Section 9.4 item. -->
