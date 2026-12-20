> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 9. Section numbers are global; the index maps each one to its file.

## 9. Frontend Standards

### 9.0 Rendering Model **[DECISION]**
<!-- TEMPLATE: server vs client rendering, caching and freshness, what happens when the API is down, and the rule that the build never needs a running API. -->

### 9.1 Design Tokens: Colour, Type & Spacing **[DECISION]**
<!-- TEMPLATE: the design direction in one line (and a link to docs/design/direction.md), then every token in one CSS block with light and dark values. -->
- **Two tiers of tokens (D-11):** *primitive* tokens hold raw values and are named for what they are (`--ref-blue-600`, `--ref-neutral-50`). *Semantic* tokens are named for their job (`--color-surface`, `--color-text-muted`, `--color-action`, `--color-border-error`) and point at a primitive. Primitives share the `--ref-` prefix and appear only in the token file; components, utilities and pages use semantic tokens only, and the style-rules test fails any `--ref-` use elsewhere.
- All tokens are declared once in `globals.css`. For Tailwind v4, primitives are plain custom properties in `:root`, and `@theme` holds only the semantic tokens, starting with `--color-*: initial;` so no utility class for a raw palette colour exists. Dark mode redefines the semantic tokens under `[data-theme="dark"]`, so components never hardcode colours.
- **Accessibility standard:** WCAG 2.2 Level AA. The rules in this section and Section 9.4 are how the product meets it, and the `accessibility` skill is the checklist.
- **Contrast:** every text and background pair meets WCAG AA in every theme (4.5:1, or 3:1 at 24 px and larger), checked by an automated contrast test.
- **Typography:** <!-- TEMPLATE: font roles, loaded weights, size scale. --> Every number in a table or price uses tabular figures.
  - **One type scale:** text sizes are tokens on one modular scale, each step the one below times a ratio (1.25 by default: 1, 1.25, 1.563, 1.953, 2.441 rem), rounded to three decimals. A heading differs from body text by size and weight together.
  - **Muted text is a colour token, never `opacity`:** secondary text uses a semantic token such as `--color-text-muted`, with its own light and dark values in the contrast test. Opacity blends with whatever sits behind it, so its contrast changes from surface to surface and the test can't vouch for it.
- **The danger colour keeps its meaning:** the error and danger tokens are used only for errors and for destructive actions. A routine control in red teaches people to ignore red.
- **Scalable units [DECISION] (D-15):** the browser's text-size setting changes only the root font size, so a layout measured in `px` keeps its size while the text inside it grows, and the text overlaps or clips. Every length therefore scales with the text:
  - Sizes, spacing, widths, heights, radii, shadows, offsets in animations, and media and container query breakpoints are in `rem`; Tailwind's spacing scale is already `rem`. `em` is for a length that follows its own element's text (an icon beside a label, a badge's padding, space reserved for a chip), `ch` for a measure of text, `%` and `fr` for shares of a container, and unitless numbers for `line-height`.
  - Lengths tied to the screen use the dynamic units `dvh` and `dvw` (Tailwind `min-h-dvh`, `h-dvh`), never `vh`, `vw`, `h-screen`, `min-h-screen` or `w-screen`: phone toolbars grow and shrink, and `100vh` is taller than the visible page. Full width is `w-full`, never `100dvw`, which includes a desktop scrollbar's width and scrolls the page sideways.
  - No `px` in CSS, class names, inline styles or keyframes, with two exceptions: border and outline widths of 1 or 2 px, which must stay crisp, and fixed raster canvases such as link-preview images. Font sizes are in `rem`, never `em`, which compounds when nested. The root font size is never set (no `html { font-size: 62.5% }` or `16px`), because that overrides the visitor's own setting.
  - Every `px` figure in Section 9 means its `rem` equivalent at the default 16 px root (divide by 16): 44 px is 2.75 rem, 24 px is 1.5 rem, 768 px is 48 rem.
- **Boxes grow with their text (D-15):** nothing that holds text has a fixed `height` or `line-height`; it uses `min-height`, so a row, card, button, badge or chip grows when its text does. Column widths are minimums in `rem`, never fixed.
- **Larger text never breaks the layout (D-15; WCAG 1.4.4, 1.4.10, 1.4.12):** at 200% text size, at 200% browser zoom, and with WCAG's text-spacing overrides (line height 1.5, paragraph spacing 2 em, letter spacing 0.12 em, word spacing 0.16 em), nothing overlaps, clips or covers anything else, and the page never scrolls sideways. A layout that no longer fits changes form instead:
  - A wide table shows as a table only while every column fits its container, decided by a container query in `rem` on the container's own width, not the screen's. Otherwise each row becomes a stacked block: its first cell as a heading, then each other cell as a label and value pair, with the column's header as the label. The markup stays a real table, so screen readers keep its rows and columns. <!-- TEMPLATE: name any table that truly needs two dimensions, e.g. a spreadsheet; only that table may scroll, inside its own labelled region that takes keyboard focus. -->
  - Rows of cards or controls wrap, or become a grid of columns with a minimum width in `rem`; they never shrink their text or scroll.
  - Nothing moves while the same layout shows: space for something that appears beside a value (a chip, a badge, a counter) is reserved, and a switch between layouts happens only when the container crosses its fit width.
- **Spacing [DECISION] (D-16):** one scale in steps of 0.25 rem (4 px): 0.25, 0.5, 0.75, 1, 1.5, 2, 3 and 4 rem, which is Tailwind v4's default `--spacing` of 0.25 rem; no value off the scale. The space between two things says how closely they belong together, in four levels, each clearly larger than the one inside it:
  1. *inside a control* (an icon and its label, a badge's padding): 0.25–0.5 rem, or `em` where it follows the text;
  2. *related items* (a label and its field, the lines of a card, buttons in a group): 0.5–1 rem;
  3. *groups* (cards in a list, fieldsets in a form): 1.5 rem;
  4. *sections* of a page: 2–4 rem.
  <!-- TEMPLATE: keep these values or change them in the design direction. -->
  - The three outer levels are semantic spacing tokens in `@theme` (`--spacing-related`, `--spacing-group`, `--spacing-section`, which give `gap-group`, `py-section` and so on), so a page names the relationship it means, not a number. The numeric steps are for the inside of UI primitives (Section 9.4).
  - **The parent sets the space:** a container spaces its children with `gap` (flex or grid). Reusable components have no outer margin, so a component looks the same wherever it's placed, and two margins never add up to a double gap.
  - **Padding:** a box has the same padding on both inline sides and on both block sides; a control's inline padding is at least its block padding; and each kind of box (card, panel, dialog, table cell) has one padding everywhere, set in its UI primitive. Space inside a box is never larger than the space around it, or the box stops reading as one thing.
  - **Alignment and rhythm:** the items in a column share one start edge, and the same kind of value sits in the same place in every row and card. Body text runs 45–75 characters per line (a `max-width` in `ch`), with a line height of about 1.5, and 1.2–1.3 for headings. A heading sits closer to the text it introduces than to the text above it.
  - **Space before lines:** groups are separated by space first. A divider line goes between groups, never between every item of a list; a dense table's row lines are the exception. Squint at the screen: if the groups only show because of lines, the spacing is wrong.
  - **Choices in a row share one width:** options shown side by side (a segmented control, a row of plan cards, a button group) are equal grid columns (`1fr`), so they grow together to fit the longest label, never a fixed width that clips it.
- **Page frame:** <!-- TEMPLATE: page gutter on phone and desktop, content max width, radius and breakpoints, all in rem; e.g. gutters of 1 rem and 2 rem, a 75 rem max width, a phone breakpoint below 48 rem. -->
  - **Nested corners:** a rounded box inside another, with padding *p* between them, has inner radius = outer radius − *p* (zero when *p* is larger), so the gap between the two curves stays even. The same radius on both makes the corners look pinched.
- **Touch targets:** at least 2.75 × 2.75 rem (44 px) on phones and 2.5 × 2.5 rem (40 px) on desktop. WCAG 2.2's 1.5 rem (24 px) is the floor that nothing may go below, never the target.
- **Focus never hidden (WCAG 2.4.11):** a focused control is never covered by a sticky header, a sheet, a banner or an ad. When a sheet or modal opens, focus moves into it; when it closes, focus returns to the control that opened it, and an animated close keeps its focus trap until the animation ends, so the closing copy never covers the returned focus.
- **Motion:** <!-- TEMPLATE: the few things that animate, and why (feedback, continuity, where something went). -->
  - Durations and easing curves are tokens, like colours. Durations stay between 150 and 400 ms: an ease-out curve for what opens or enters, and an ease-in curve for what closes or leaves.
  - Only `transform` and `opacity` animate, so motion never shifts the layout. One exception: a disclosure the user opens or closes (a row's detail, a `<details>` menu, "show more") may animate its height for 150–300 ms, so the content below slides instead of jumping. A shift caused by the user's own tap doesn't count toward CLS, and nothing opens by itself. A browser without support opens it at once; native keyboard behaviour, `aria-expanded` and focus don't change.
  - **Sheets and modals (D-21):** on phones a bottom sheet rises from fully below the screen (about 300 ms) while its backdrop fades in, and leaves the same way (about 200 ms), the backdrop fading out with it rather than vanishing at the end. A sheet that moves only a few pixels reads as a flicker, not a sheet. On larger screens a centred modal keeps a short fade and rise.
  - Nothing in the first screen animates on page load, so the largest content paints at once (Section 9.6).
  - A value that animates to its new number (a count-up) keeps its final width, and screen readers hear only the final value.
  - Under `prefers-reduced-motion` nothing moves: values change at once; reveals, slides and press effects are off; and disclosures, sheets and modals open and close at once.
- **Forced colours:** under `forced-colors: active` (Windows high-contrast themes) the browser replaces the token colours with the user's own. Controls whose shape comes only from a background also carry a transparent border, which then shows; focus rings use `outline`, because forced colours remove `box-shadow`; and icons that carry meaning use `currentColor`.

#### Dark mode
Dark mode is the same design with different token values. Nothing about layout, hierarchy or behaviour changes.
- **One switch:** every colour comes from a token, and the dark theme redefines the tokens. Components never check the theme or carry a `dark:` variant; if something needs a different colour in dark mode, it needs its own token.
- **No pure black or white:** use a near-black page and warm off-white text; surfaces sit lighter than the page so cards still read as raised.
- **Accent text** usually needs a lighter value in dark mode to keep its contrast; accent fills can often stay the same.
- **Status colours** use lighter text on translucent backgrounds of the same hue, and keep their words and icons.
- **Contrast is tested in every theme**, compositing translucent colours over the surface beneath. A new token needs a dark value and a row in the contrast test.
- **Choosing the theme:** the toggle saves the choice in the browser, and a small script applies it before the first paint, so there is no light flash. <!-- TEMPLATE: decide whether a first visit follows the device's theme (`prefers-color-scheme`). -->
- **Browser chrome follows the site's theme:** native controls take the site's theme, not the device's: CSS sets `color-scheme: light` on `:root` and `dark` under `[data-theme="dark"]`, and no `color-scheme` meta tag is sent. Safari tints its top bar and overscroll from the page's own background, so `html` and `body` use the header's background token and the content sits on its own page-background wrapper, and `theme-color` matches the header for each `prefers-color-scheme`. Otherwise a light strip shows above a dark header, or the reverse.
- **Reviewing UI work:** a pull request that changes UI is checked in every theme, at phone and desktop widths, once with forced colours on (in Chrome DevTools, Rendering, "Emulate CSS media feature forced-colors"), and once at 200% text size (in Chrome, Settings, Appearance, "Customize fonts", font size 32) and at 200% zoom (D-15).

### 9.2 Styling Rules
- No arbitrary values (`bg-[#…]`, `w-[300px]`); use tokens only.
- No `px`, `vh` or `vw` lengths, no fixed height on anything that holds text, no outer margin on a reusable component, and no sideways scroll outside a table that Section 9.1 names (D-15, D-16).
- Logical properties only (`ms-*`, `me-*`, `ps-*`, `pe-*`, `text-start`, `text-end`); physical direction classes (`ml-*`, `mr-*`, `pl-*`, `pr-*`, `left-*`, `right-*`, `text-left`, `text-right`) are banned, so right-to-left layouts mirror correctly.
- Numbers, URLs and timestamps render left-to-right with Western digits when the page is right-to-left.
- `dangerouslySetInnerHTML` is banned, except in named, reviewed files.
- Browser-only APIs are used only in client components, inside effects or event handlers.
- A style-rules test enforces these rules.

### 9.3 Language, URLs & Theme **[DECISION]**
<!-- TEMPLATE: supported languages and the default, the URL scheme per language, no automatic language redirects, where dictionaries live (typed, so a missing key fails the build), date, time and number formatting, theme storage. -->
- **Display rounding never changes a value:** rounding for display (whole units in a dense table, say) is a pure function used only where the value is shown. Comparisons, totals and "best" or "lowest" markers use the exact values, and the same value is rounded the same way on every device and layout.

### 9.4 Layout & Components **[DECISION]**
<!-- TEMPLATE: page order, then one numbered item per component: what it shows, its states, its behaviour on phone and desktop, and operator-only parts. Mockups go in docs/design/. -->

**Component layers [DECISION] (D-12):** each layer imports only from the layers below it, and the boundaries test (Section 10.1) checks the imports. <!-- TEMPLATE: adjust the folder names to the tree in Section 3. -->
1. *UI primitives* (`components/ui/`): buttons, inputs, dialogs, badges, tables. They use semantic tokens, take everything through props, hold no business logic and fetch nothing.
2. *Feature components* (`components/<feature>/`): combine primitives for one feature. They may hold UI state (open, selected, draft) but never call the API themselves.
3. *Pages and routes* (`app/`): fetch data, read the session and pass what each feature needs down.

A new visual pattern is added to layer 1 once, then used everywhere, rather than restyled inside a feature.

**Waiting and feedback [DECISION] (D-13):** every action answers at once, and longer waits say more.
- **At once (within 100 ms):** the control shows it was pressed and goes into a pending state that blocks a second submission.
- **After about 1 s:** a spinner or busy state where the result will appear, with `aria-busy` on that region. A delay timer keeps it from flashing when the answer arrives sooner, and once shown it stays at least 400 ms, so it never blinks on and off.
- **Page changes:** links between the product's own pages use the framework's client-side navigation (for example Next.js `Link`), so only the content changes, and a thin pending bar plus a pending style on the tapped link show that the next page is loading. A change of language or text direction stays a full page load, because it changes the document's `lang` and `dir`. Links to other sites stay plain links.
- **Content of a known shape** (a list, a card, a table) loads behind a skeleton of its final layout, which also reserves its size (UX-12).
- **Over about 10 s:** real progress or a time estimate, a way to cancel, and, where the work allows, it carries on in the background and says so when it's done.

**Destructive actions [DECISION] (D-13):** deleting, cancelling or sending something that can't be taken back is either undoable (an undo button in the confirmation toast for a few seconds, or a trash the user can restore from) or confirmed in a dialog. The dialog names the object and the consequence ("Delete invoice INV-0042? This can't be undone."), focuses the safe choice, and labels the destructive button with the verb, never "OK". Prefer undo for actions people repeat; a confirmation they see all day trains them to click through it.

**Actions and labels [DECISION] (D-27):** people act only when they can tell what will happen.
- **One primary action per view:** it is the only button in the primary style; everything else is secondary or a link. A destructive action is never the most prominent control outside its own confirmation.
- **Labels say what happens:** a button is a verb and its object ("Save address", "Delete workspace" / "Keep workspace"), never "OK", "Yes", "No" or "Submit", in every dialog, not only destructive ones.
- **Say what comes next:** when pressing has a result people can't see coming (it charges, publishes, sends, or can't be reviewed first), a short line beside the action says what happens ("You can listen before it's sent", "You'll review the order before paying").
- **Labels take the user's side:** a value that two parties name differently (buy and sell, in and out, sent and received) is labelled from the user's point of view, in every place it appears. The ambiguous bare words are listed in a dictionary test, so no new label brings them back. <!-- TEMPLATE: list the project's ambiguous words. A price comparison labelled its columns "Buy" and "Sell", which traders use for the opposite sides; "You buy at" and "You sell at" ended the misreading. -->
- **Clickable cards show it:** a card that opens something has a visible cue (an action label or a chevron), not only a hover effect, because touch screens have no hover.
- **Icons have words:** a control with an icon also shows a text label, especially on phones. Only universally known icons (×, search, menu) stand alone, and they still have an accessible name.
- **Nothing only on hover:** a tooltip also opens on tap and on keyboard focus, stays while the pointer is over it, and closes with Escape (WCAG 1.4.13). What people need to finish a task is on the page, not in a tooltip.
- **Where you are:** the current navigation item has `aria-current="page"` and a cue besides colour (weight, an underline or a marker).

**Empty states [DECISION] (D-28):** every list, table, chart and workspace specifies its empty state with its other states: what will appear here, why it's empty (nothing yet, filtered out, no access, couldn't load; each its own message), and the first action to take, or a starter template where a blank start is hard. The empty state fills the content's box, so nothing moves when content arrives.

**Browser permissions:** location, camera, microphone and notifications are asked for only right after the user starts the feature that needs them, with a line on the page saying why first; never on page load. A refusal leaves everything else working and says how to allow it later.

**Date pickers:** a calendar follows the WAI-ARIA date picker dialog pattern.
- The button that opens it is a link to a page that works without script (a month's list, say); after hydration it opens the calendar instead.
- Arrows move by day in the reading direction and Up and Down by week; Page Up and Page Down change the month; Home and End go to the week's ends; Enter or Space picks; Escape closes and returns focus to the button. Only the focused day is in the tab order (roving `tabindex`).
- A day that can't be picked can still be focused and heard: `aria-disabled="true"` and an accessible name that says why ("no data", "not yet"). Colour isn't the only cue: a pickable day also has a mark, today has a ring, and the selected day has `aria-current="date"`.
- The first month comes with the page, so opening needs no request; another month keeps the grid's size while it loads, and a failed load shows a retry while month navigation keeps working.

**Sheets and modals [DECISION] (D-21):** besides the focus rules in Section 9.1:
- **Closing:** the close button is an × at the end of the title row, named "Close" in each language, and Escape closes. A tap or click on the backdrop closes the same way, but only when the press both starts and ends on the backdrop, so a scroll or drag that begins inside the sheet and ends outside doesn't close it. A sheet or modal whose form holds input the user typed and hasn't sent ignores the backdrop; × and Escape still close it.
- **The page behind stays put:** while one is open, the page behind doesn't scroll, neither from a swipe on the backdrop nor from a scroll that reaches the end of the sheet's own content (iOS needs its own guard for this). On close the page is where the user left it, and on desktop it doesn't shift sideways when its scrollbar hides. A modal opened inside another keeps the lock until the last one closes.
- **Swipe down to close** (phones, if the product offers it): a drag starts on the grab bar or the title row, or anywhere when the content is scrolled to the top and the finger moves down first; never on a text field, select, slider or sideways-scrolling area, and a scroll already under way never turns into a drag. The sheet follows the finger with `transform` only. Released past a quarter of its height, or flicked down fast, it closes; otherwise it springs back, and so does a sheet holding unsent input. Only the top sheet moves. Under reduced motion it still follows the finger, then closes or returns at once. × and the backdrop stay, so nothing needs a drag (WCAG 2.5.7).

**Charts:** a chart that people read values from (prices, usage, history) works without a pointer and without its script:
- The server renders a simple SVG of the same data as the first paint, the view without script and the fallback, in a box whose height is in `rem`, so nothing moves when an interactive chart takes over. A heavy chart library loads only after the page's `load` event and once the chart is near the viewport (Section 9.6); if it fails, the SVG stays with a short message.
- **The form fits the data:** a line only where the values are continuous (samples through a day, a price over time); bars for totals per period or category (a month's sales, counts per type). A line between monthly totals draws values in between that don't exist.
- A visible one-line summary (the change over the range, the high and the low) names the chart, and a table holds the same values as text.
- The keyboard reaches the chart once, as a `role="slider"` whose `aria-valuetext` reads the point in words; the arrow keys move between points, Home and End go to the ends, and Escape clears. Time runs left to right in every language.
- Every gesture (pan, pinch, wheel zoom) has a button with an accessible name (WCAG 2.5.1, 2.5.7). The mouse wheel zooms only after the chart is clicked or focused, so scrolling past it is never caught; a vertical swipe on a phone always scrolls the page (`touch-action: pan-y`).
- Colours come from the tokens and follow theme changes; under forced colours the chart uses system colours. Axis text follows the root font size, and a readout of the selected point is HTML text, not drawn on the canvas.

**Forms [DECISION]:** a form isn't specified until it states each field's rules (required, format, limits), checked on both client and server; the error text in every language; and where a submission goes, who receives it, and how long it is kept. <!-- TEMPLATE: one line per form. An inquiry form ships with neither validation nor a destination when the spec names only its fields. -->
- **Labels and placeholders:** every field has a visible label. A placeholder shows an example of the format ("dd/mm/yyyy"), never the label itself, because it disappears as soon as people type.
- **The control fits the data:** `type` and `inputmode` for numbers, email and phone; a country-code select beside a phone number; radio buttons or a select for a short fixed list; a stepper (− and +, each a full touch target) for small quantities that rarely go past a few.

### 9.5 SEO Specification **[DECISION]**
<!-- TEMPLATE: if public pages matter: pages and their search intent, metadata rules, structured data, sitemap and robots, and link previews. Remove if the product isn't public; the performance budget in Section 9.6 applies either way. -->
- **Icons and link previews show no changing state:** browsers and chat apps cache favicons, home-screen icons and link-preview images for days, so they never show a status, a price, a count or a mood; they use the steady brand mark.

### 9.6 Performance Budget **[DECISION]**
Every project has one, public or not (D-14): an internal tool that is slow on a phone is as broken as a slow public page.
- **Core Web Vitals** at the 75th percentile on a mid-range phone: LCP at most 2.5 s, INP at most 200 ms, CLS at most 0.1. Lighthouse on the production build checks them for each page in the smoke test; in the lab, Total Blocking Time stands in for INP. <!-- TEMPLATE: tighten these if the product needs it. -->
- **Images** go through the framework's image component: modern formats (AVIF or WebP), explicit sizes, lazy loading below the fold, and priority for the largest image above it.
- **JavaScript:** <!-- TEMPLATE: a budget per route, e.g. 170 KB compressed for first load. --> Heavy or rarely used parts (charts, editors, maps) load when they're needed. A check in the smoke test reads the production build and fails when a route's first-load JavaScript passes its budget.
- **Piloting a library [DECISION] (D-22):** a library the rules exclude (an animation library, say) may be tried as a pilot in a few named places. Only a light core is in first-load JavaScript and its features load by dynamic `import()`; until they arrive, everything renders and works without them. Before the pilot starts, the spec sets its budget against `main`, measured on a production build with phone emulation, as the median of several runs: the growth in first-load JavaScript per route, the deferred chunk's size, and the change in LCP and INP. The owner decides on the results, and a pilot that misses its budget is removed. A lazy wrapper in the code proves nothing: the bundler may still put the library in first-load chunks, so the numbers come from the production build. One client pilot added about 46 KB of first-load JavaScript per route against a 6 KB budget this way, and was dropped.
- **Fonts** are self-hosted, subset to the languages in Section 9.3, limited to the weights listed in Section 9.1, and use `font-display: swap`.
- **Shared formatters:** reuse a bounded cache of `Intl.NumberFormat` and `Intl.DateTimeFormat` instances per language and option set rather than constructing new ICU formatters inside loops or on every server render, which otherwise drives steady memory growth under load.
