---
name: accessibility
description: Accessibility checklist for components and pages (WCAG 2.2 AA). Use when building or reviewing interactive UI (buttons, toggles, modals, forms, tables, live updates), or before opening a frontend PR. Add the project's own components below the general rules.
---

# Accessibility (WCAG 2.2 AA)

The requirements are in `SPEC.md` Sections 2.4 and 9. Accessible markup is also what search engines read, so this work serves both goals.

## Semantics
- One `<main>` per page and one `<h1>`, with headings in order and no levels skipped for styling.
- Navigation sits in `<nav>` with a localized `aria-label`. Repeated landmarks each get a unique name: two `<aside>` elements both labelled "Advertisement" fail.
- Data grids are real `<table>`s with a `<caption>` (it can be visually hidden) and `<th scope>`.
- Use buttons for actions and links for navigation.

## Keyboard and focus
- Everything works with the keyboard alone: Tab, Shift+Tab, Enter or Space, and Esc for modals and menus.
- Every interactive element has a visible focus ring. Never remove the outline without a replacement.
- Modals trap focus, start on the first field, close on Esc, and return focus to the button that opened them. A confirmation for a destructive action starts on the safe choice (Section 9.4).
- An animated close keeps the trap until the animation ends, and the closing copy never sits over the returned focus.
- A focused control is never hidden behind a sticky header, sheet, banner or ad (WCAG 2.4.11).
- A sheet or modal closes with a named × as well as a backdrop tap or a swipe; the page behind doesn't scroll while it's open (Section 9.4, D-21).
- Every drag, pinch or wheel gesture has a single-tap or single-click alternative, such as zoom and pan buttons (WCAG 2.5.1, 2.5.7). A chart's keyboard path is one `role="slider"` with words in `aria-valuetext` (Section 9.4, "Charts").
- A whole card that is a button has an accessible name with what the card shows (its title and key values), not only its title.
- Focus rings use `outline`, not `box-shadow` alone, which forced-colours mode removes.
- Add a skip link as the first focusable element.

## Controls and forms
- Every input has a `<label>`, and errors are linked with `aria-describedby` and announced.
- Icon-only buttons have an `aria-label` that names the item and the action. Only universally known icons stand alone; others show a text label too (Section 9.4, D-27).
- A visible label stays on every field; a placeholder is an example, never the label.
- Nothing is only on hover: a tooltip also opens on tap and focus, stays while hovered and closes with Escape (WCAG 1.4.13).
- The current navigation item has `aria-current="page"` and a cue besides colour.
- Hit targets are at least 2.75 rem (44 px) on phones and 2.5 rem (40 px) on desktop (Section 9.1). WCAG 2.2's 1.5 rem (24 px) is the floor, never the target.

## Text size, zoom and reflow
- Every length is in `rem`, `em` or `dvh`/`dvw`; only 1–2 px borders and outlines stay in `px` (Section 9.1, D-15). A `px` width looks right at 100% and overlaps at 150% text.
- Text boxes use `min-height`, never `height` or a fixed `line-height`, so they grow with their text.
- At 200% text size, at 200% zoom, and with WCAG 1.4.12's text spacing, nothing overlaps or clips and the page never scrolls sideways. Tables that don't fit stack their rows and keep their table markup.
- Never set the root `font-size`; it overrides the visitor's own setting.
- A busy region carries `aria-busy="true"` while it loads, and its result is announced once with `role="status"`.

## Live updates
- Background refreshes never move focus or announce every change.
- Messages use `role="status"`. Use `role="alert"` only for failures that block the user.

## Contrast and colour
- Text needs 4.5:1 (3:1 for large bold text), and borders and icons need 3:1, in **every** theme.
- Status is never shown by colour alone.
- With forced colours on, every control still has a visible edge: give buttons that rely on a background fill a transparent border, and make meaningful icons `currentColor` (Section 9.1).

## Images and language
- Informative images have an `alt`; decorative icons get `aria-hidden="true"`.
- The page's `lang` and `dir` come from the layout. Give missing values a spoken label instead of a bare "—".

## Testing
- Query by role and name in component tests. If an element can't be found that way, it isn't accessible.
- Use one shared axe-core helper (for example `frontend/src/test/axe.ts`). jsdom can't measure colour, so the helper turns off `color-contrast`; a separate contrast test covers it.
- Call the helper on a finished state of every component suite, in every language.
- **Also check each assembled page**, with every mode and privileged dialog open. A check on one form section misses clashes between sections, such as duplicate landmark names.
- jsdom has no layout, so a target-size test reads each control's declared size from its classes or styles (for example `frontend/src/test/targetSize.test.tsx`); the end-to-end job measures real sizes, overlap and forced colours.
- jsdom doesn't apply responsive CSS, so hide desktop-only elements in the test when both layouts are in the markup. Otherwise axe reports duplicates a real visitor never sees.
- Lighthouse accessibility on each page should be 100. A lower score names the failing audit: fix it, then add the check that would have caught it.
- Before a PR, tab through the main pages once with the keyboard only.
