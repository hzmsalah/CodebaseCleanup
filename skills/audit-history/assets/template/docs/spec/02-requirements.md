> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 2. Section numbers are global; the index maps each one to its file.

## 2. Requirements & Traceability

Every requirement from the brief maps to a specification section and to at least one automated test. The build is complete only when every row is satisfied and green.

| Requirement (brief) | Specified In | Proven By |
|---|---|---|
| <!-- TEMPLATE: one row per brief requirement --> | | |

Sections 2.1–2.4 cover what is built and the next planned phase, marked **Planned**. Later phases add their rows when their detailed spec lands (Section 0). IDs are stable: a retired requirement keeps its ID and is marked *Retired*, and new requirements take the next free number.

### 2.1 Functional Requirements
<!-- TEMPLATE: what the system does. One line per requirement, grouped by area, each pointing to the section that defines it. -->

| ID | Requirement | Defined in | Phase |
|---|---|---|---|
| **Area** | | | |
| FR-01 | | | |

### 2.2 Non-Functional Requirements
The starter rows below fit most web projects; keep, adjust or remove them, then add the project's own.

| ID | Area | Requirement | Defined in | Phase |
|---|---|---|---|---|
| NFR-01 | Security | Routes are deny-by-default; public routes opt out explicitly. Secrets come from environment variables only and are compared in constant time. | 6 | |
| NFR-02 | Security | Mutation routes have rate limits, request-body limits and structured audit logs; failed authentication is throttled per client. | 6 | |
| NFR-03 | Security | The frontend sends a Content-Security-Policy and the standard security headers. | 5 | |
| NFR-04 | Privacy | Personal data is collected only when needed, kept only as long as needed, and never written to logs. | 7 | |
| NFR-05 | Performance | Core Web Vitals on a mid-range phone over 4G: LCP ≤ 2.5 s, CLS ≤ 0.1, INP ≤ 200 ms. | 9 | |
| NFR-06 | Availability | One failing dependency never takes the whole system down; startup never depends on the network. | 3, 5 | |
| NFR-07 | Integrity | Money and measurements use exact decimal types; rounding happens only at the API boundary. | 7 | |
| NFR-08 | Accessibility | Text meets WCAG AA contrast in every theme; controls are labelled; every page has one `main` landmark. | 9 | |
| NFR-09 | Localization | Every string exists in every supported language; layouts use logical (RTL-safe) properties; times use the configured time zone. | 9 | |
| NFR-10 | Portability | One command starts the whole stack; the frontend builds with no API running. | 5, 9 | |
| NFR-11 | Testability | Every rule, endpoint and component has automated tests; tests never call external services; the gate passes in CI. | 8, 10, 11.1 | |
| NFR-12 | Maintainability | Only allowlisted dependencies at the verified versions are used. | 4 | |
| NFR-13 | Observability | A health endpoint exists; important events write structured logs. | 5 | |
| NFR-14 | Readability | Code follows the readability rules. | 11.5 | |
| NFR-15 | Self-documentation | Public types and core functions have doc comments; each top-level folder has a README; the data flow is documented. | 3.1, 11.5 | |

### 2.3 Use Cases
**Actors:** <!-- TEMPLATE: every kind of person or system that uses the product. -->

| ID | Actor | Goal | Main flow | Alternatives & failures | Covers |
|---|---|---|---|---|---|
| UC-01 | | | | | |

### 2.4 UI/UX Design Requirements
The starter rows below fit most web products; keep, adjust or remove them, then add the project's own.

| ID | Requirement | Defined in | Checked by |
|---|---|---|---|
| UX-01 | <!-- TEMPLATE: the design direction in one line; the reasons are in docs/design/direction.md --> | 9 | Design review |
| UX-02 | Every colour, radius and font comes from a named semantic token; raw primitive values appear only in the token file, and dark mode swaps token values only. | 9.1 | Style-rules test |
| UX-03 | Text meets WCAG AA contrast in every theme. | 9 | Contrast test |
| UX-04 | Status is never shown by colour alone: every badge, banner and alert has text or an icon. | 9 | Component tests |
| UX-05 | The layout is designed for the smallest screen first and adapts at fixed breakpoints. | 9 | Component tests, review |
| UX-06 | Touch targets are at least 2.75 rem (44 px) on phones and 2.5 rem (40 px) on desktop, and nothing is below 1.5 rem (24 px). | 9.1 | Review, Lighthouse |
| UX-07 | Navigation works without JavaScript, and the current page is marked with `aria-current`. | 9 | Component tests |
| UX-08 | Forms validate before submitting, show errors beside the field in the active language, and keep the user's input after an error. | 9 | Component tests |
| UX-09 | Keyboard and screen-reader users can do everything: disclosures report `aria-expanded`, icon buttons are labelled, focus is visible, Escape closes menus. | 9 | Component tests |
| UX-10 | Loading, empty and error states each have a clear message and a next step; a refetch keeps the current content on screen. Every action responds at once, and longer waits follow the thresholds in Section 9.4. | 9.4 | Component tests |
| UX-11 | Motion is minimal and disabled under `prefers-reduced-motion`. | 9 | Component tests |
| UX-12 | Nothing shifts as the page loads: images, ads and loading states reserve their final size. | 9 | Lighthouse (CLS) |
| UX-13 | Dark mode is the same design with switched tokens, with no light flash on load. UI changes are reviewed in every theme. | 9 | Contrast test, review |
| UX-14 | A destructive action can be undone, or is confirmed in a dialog that names the object, focuses the safe choice and labels the button with the verb. | 9.4 | Component tests |
| UX-15 | The UI stays usable with forced colours (high-contrast themes): controls keep visible edges and focus rings. | 9.1 | Review |
| UX-16 | Every page meets the performance budget. | 9.6 | Lighthouse in the smoke test |
| UX-17 | At 200% text size or zoom, and with WCAG's larger text spacing, nothing overlaps, clips or covers anything else, and the page never scrolls sideways: a table that doesn't fit stacks its rows. Every length is in `rem`, `em` or a dynamic viewport unit, and boxes grow with their text. | 9.1 | Style-rules test, end-to-end job |
| UX-18 | Spacing comes from one scale, and its size says how closely things belong: inside a control, between related items, between groups, between sections. The same kind of element is spaced the same everywhere, and components carry no outer margin. | 9.1 | Style-rules test, review |
| UX-19 | A focused control is never hidden behind a sticky header, sheet, banner or ad; a sheet or modal takes focus when it opens and returns it to its opener when it closes. | 9.1 | Component tests, end-to-end job |
| UX-20 | Moving between the product's own pages changes only the content and shows a pending bar while the next page loads; a fast request never flashes a loading indicator. | 9.4 | Component tests |
