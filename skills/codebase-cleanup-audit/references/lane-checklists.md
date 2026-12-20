# Audit Lane Failure-Mode Checklists

> **Progressive Disclosure Rule:** Read **only** the sections matching the
> stacks detected in Stage 0. In **Quick Mode**, focus on P0/P1 traps and skip
> deep structural refactors unless glaring.

---

## Section A — Backend, Persistence, APIs & Concurrency

- **Route & middleware ordering:** Auth/param guards hijacking valid IDs or
  health endpoints; error-handling middleware mounted before static assets or
  SPA fallbacks; catch-all routes shadowing API 404s.
- **Input & payload safety:** Unhandled `null`, missing fields, non-array or
  malformed JSON payloads triggering `500` instead of `400`/`422`; validation
  drift across create (`POST`) vs. update (`PUT`/`PATCH`) endpoints.
- **Transactions & race conditions:** TOCTOU read-then-write checks outside a
  transaction or lock; concurrent updates overwriting counters/stock/balances;
  unguarded `ROLLBACK` inside `catch` masking original errors or throwing on
  closed connections.
- **Data integrity & persistence:** Cross-dialect SQL divergences (e.g. SQLite
  vs. Postgres booleans, `RETURNING`, `UPSERT`, `LIKE` case sensitivity,
  foreign-key enforcement); dangling foreign or logical references across
  `PUT` vs. `DELETE`; unbounded tables/logs missing retention or pagination;
  heap-scanning queries missing composite indexes.
- **Error handling & security:** Error masking (`ENOSPC`, `EACCES`, `ECONNREFUSED`,
  or DB lock errors flattened into `400` or generic success); synchronous
  crypto/hashing/compression blocking an async event loop; missing authz
  checks on secondary/export/download endpoints; unclosed DB/file/HTTP
  connections under error paths; non-idempotent retries on state transitions.

---

## Section B — Frontend Core, State, Public UI & Shared Primitives

- **Async races & data fetching:** Missing `AbortController` or monotonic
  request-sequence guards causing stale responses to overwrite newer state;
  unintentional refetches on unrelated context/language/theme changes.
- **Domain-rule drift:** Client-side validators, clamps, formatting, or regex
  flags diverging from server contracts (e.g. multi-variant stock/quantity
  clamping, `maxLength`, decimal rounding, timezone/date boundary shifts).
- **Modals, dialogs & focus traps:** Mutation `pending`/submitting state not
  forwarded to dialog actions/close handlers; focus restored to an unmounted
  element or closed `<dialog>`; Escape/backdrop close discarding unsaved input
  or leaving stuck scroll locks.
- **Loading skeletons & a11y semantics:** `role="status"` nested inside
  `aria-busy="true"` or inert containers; missing `inert` on interactive
  skeleton placeholders; layout shift (CLS) between skeleton and hydrated UI;
  stacked entry animations breaking contrast or delaying LCP.
- **Client state & resilience:** Unvalidated `localStorage`/`sessionStorage`/
  URL-param reads crashing on schema changes or private-mode `SecurityError`;
  stale notification/cart/count badges after navigation; missing route-level
  `ErrorBoundary` allowing a single view crash to blank the whole app.

---

## Section C — Stateful Workflows, Dashboards & Background Flows

- **Stale-snapshot overwrites:** Full-object `PUT` forms or inline toggle
  controls sending stale cached fields (e.g. counters, stock, status, roles)
  that silently revert concurrent edits from other tabs or users.
- **Auto-refresh clobbering:** Polling intervals or window-focus refetches
  resetting dirty form inputs, selections, or open drawers without guarding
  against unsaved state.
- **Top-layer & modal UX traps:** Toast/banner validation errors rendered
  behind native top-layer `<dialog>` backdrops; nested modal z-index or focus
  conflicts; double-submit on Enter/click during pending saves.
- **List, filter & upload leaks:** Missing debounce or `AbortController` on
  search/filter inputs; leaked `setInterval`/`setTimeout`, `AudioContext`,
  WebSocket, `EventSource`, or `URL.createObjectURL` handles on unmount;
  `<input type="file">.value` not cleared after upload (preventing re-upload
  of the same file) and naive MIME-type checks.
- **Sessions & exports:** Expired-session (`401`/`403`) responses trapping
  sub-pages in infinite spinners or silent failures instead of clean re-auth;
  paginated CSV/JSON/PDF exports mislabeled as full exports or vulnerable to
  CSV formula injection.

---

## Section D — Styling, Accessibility, RTL, Print & Build Assets

- **CSS cascade & layer collisions:** `@layer utilities` defeating
  `@layer components` overrides for print, modal, or `<dialog>` rules;
  specificity mismatches shadowing `@media (forced-colors: active)` or dialog
  sizing rules.
- **RTL, typography & icons:** Positive `letter-spacing` breaking cursive
  ligatures in Arabic/RTL scripts; physical `left`/`right` margins/padding
  breaking mirrored RTL layouts; direct-child icon selectors (`> svg`)
  defeated by wrapper `<span>` elements.
- **Layout & skeleton collapse:** Skeleton placeholders collapsing to `0px`
  inside flex/grid containers without `min-width`/`min-height` or explicit
  aspect ratios; clipped headings/controls at narrow mobile widths or 200%
  zoom; missing `:focus-visible` contrast.
- **Assets, fonts & unused CSS:** Unused CSS selectors, custom properties,
  or dead stylesheets; unconditional `<link rel="preload">` tags for below-the-
  fold or route-specific assets; unused self-hosted font weights/subsets
  inflating initial page load.

---

## Section E — Python, Go, Rust & Mobile/Native Specifics

- **Python:** Mutable default arguments (`def f(x=[])`); unclosed files, DB
  cursors, or HTTP clients missing `with`/`async with`; blocking sync I/O
  inside `async def` handlers; broad `except Exception` swallowing
  cancellation or real bugs; circular import side effects; unused imports or
  stale pins in `pyproject.toml`/`requirements*.txt`.
- **Go:** Goroutine leaks (unbuffered channel sends without `ctx.Done()`,
  unstopped `time.Ticker`); `defer` inside hot loops delaying resource release;
  unclosed `http.Response.Body`; shadowed `err` variables silently dropping
  errors; missing `rows.Err()` checks after `sql.Rows` iteration; shared map
  writes without synchronization.
- **Rust:** `.unwrap()` / `.expect()` on untrusted input or network/IO paths
  causing panics in services; blocking filesystem/CPU work inside async
  executors (`tokio`); holding `Mutex`/`RwLock` guards across `.await`;
  unnecessary `.clone()` in hot loops; ignored `Result` values.
- **Mobile / React Native / Native:** Uncleaned event listeners, deep-link
  handlers, or hardware subscriptions on unmount; large synchronous bridge
  payloads blocking UI threads; unoptimized/oversized bundled assets;
  transparent RGBA iOS app icons (App Store rejects alpha channels).

---

## Section F — Tooling, Build Configs, CI & Ops Scripts

- **Lint & typecheck blind spots:** Tracked source, test, script, or config
  globs silently excluded from linter/formatter/typecheck configs; stale
  tsconfig path aliases or duplicate build configs.
- **Shell & Node ops scripts:** Shell scripts missing `set -euo pipefail` or
  `INT`/`TERM`/`EXIT` traps to clean up lockfiles and temp directories; Node
  scripts hanging indefinitely on un-aborted timers/sockets (`unref()` /
  `AbortController`) or reading multi-GB files into memory without size
  guards; hardcoded POSIX/Windows path separators breaking cross-platform runs.
- **Dependencies & CI hygiene:** Unused runtime/dev dependencies or phantom
  imports; GitHub Actions workflows with overly broad default `permissions`,
  missing `timeout-minutes`, or unpinned mutable third-party action tags;
  dead helper scripts no longer referenced by `package.json`, `Makefile`, or CI.

---

## Mandatory Dead-Code False-Positive Check (Stage 2)

Before classifying **any** file, export, route, dependency, or CSS rule as dead
or unused, verify it is **not** consumed via:

1. **Framework conventions:** File-based routes (`pages/`, `app/`, `routes/`),
   layout/error/middleware conventions, Django/Rails autoloading, NestJS/Spring
   DI decorators, or plugin entry hooks.
2. **Dynamic references:** Dynamic `import()`, `require()`, `import.meta.glob`,
   string-concatenated or template-literal CSS classes, Tailwind `@source` /
   safelists, or runtime reflection/serialization tags.
3. **Public package surface:** `package.json` (`main`, `module`, `exports`,
   `bin`), Python `__all__` / `console_scripts`, Go exported library symbols,
   Rust `pub` crate exports, or CLI subcommands.
4. **Tooling & non-code consumers:** HTML templates, server-rendered views,
   email/print templates, CI workflows, Dockerfiles, `Makefile`, docs scripts,
   or test fixtures/helpers.

## API and server performance

Use [the performance lane](./api-server-performance.md) for API latency, server
pressure or release comparisons. Recheck hot handlers, database round trips,
retry behavior, background work and client call patterns against telemetry.
Separate measured symptoms, verified causes and outstanding hypotheses.

## Documentation, Android and web checks

Include [ProjectDocs](./project-spec.md) for source scopes. Match guides to
observed workflows, preserve ownership and identify documentation changes.
Use [W3Schools checks](./web-guidance.md) for lanes A–D when web or SQL
applies. Include [Android vitals](./android-vitals.md) in lane E when reviewing
Android or cross-platform mobile. Preserve the same falsification rules.
