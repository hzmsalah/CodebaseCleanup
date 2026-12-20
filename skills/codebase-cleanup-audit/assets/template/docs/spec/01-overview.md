> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 1. Section numbers are global; the index maps each one to its file.

## 1. Project Overview, Goals & Non-Goals

### Overview
<!-- TEMPLATE: fill from brief sections 1–3. Keep each bullet short; details belong in later sections. -->
- **Purpose:** what the product is and the problem it solves.
- **Audience:** who uses it and what each group wants to get done.
- **Core deliverable:** the platforms and the stack in one sentence (details in Section 4).
- **Defaults [DECISION]:** the market, language (and direction), currency, units, time zone and any other default a first-time user sees. Code reads these from configuration (Section 5.1), never hardcoded.
- **Primary requirements [DECISION]:** the one or two qualities everything else bends to (for example SEO, offline use, real-time updates), and why.

### Non-Goals (the agent must NOT build these) **[DECISION]**
<!-- TEMPLATE: from brief section 5, plus what planning ruled out. Say what replaces each, if anything. -->
- …

### Glossary
The words this specification and the code use with one fixed meaning.
<!-- TEMPLATE: add terms as they come up in planning. Group them; point each to the section that defines it. -->

**Domain**

| Term | Meaning | See |
|---|---|---|
| | | |

**System**

| Term | Meaning | See |
|---|---|---|
| Phase / part | A numbered stage of the roadmap, and one agent task within it. | 11.2 |
| Gate | The commands every phase must pass before it is done. | 11.1 |
| `BLOCKED` | A gate step that couldn't run here (for example, no Docker), reported honestly instead of faked. | 11.3 |
