> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 7. Section numbers are global; the index maps each one to its file.

## 7. Backend Standards, Domain Model & Business Rules

<!-- TEMPLATE: if the product reads data from other sites or services, write a permission rule before any code: open sources (data in the page's own HTML, no bot protection, terms and robots.txt allow it) need a recorded check and a courtesy email; protected sources (bot protection, private APIs) need written permission, and their parsers may be built only from pages a person saved in a normal browser, kept off until permission is recorded. Give the operator a switch to stop any source at once, and record takedown requests. Record permissions and capture rules in docs/data-sources.md. -->
<!-- TEMPLATE: this is the heart of the project. Rename and reshape 7.1–7.8 to fit it; keep 7.9 for the schema. For each rule: what it does, its inputs and outputs, a settings table, numbered steps, formulas in LaTeX, edge cases, and the tests that prove it. -->

### 7.1 Domain Entities & Value Objects
<!-- TEMPLATE: entities, value objects, invariants, units, and what `null` means. -->

### 7.2 Seed Data & Data Sources
<!-- TEMPLATE: what the system starts with, and where data comes from in each environment (Section 5.2). -->

### 7.3 Input Processing
<!-- TEMPLATE: parsing, normalization and validation of incoming data. -->

### 7.4 Core Rules & Calculations
<!-- TEMPLATE: the main algorithm. Settings table, numbered steps, formulas, worked example. -->

### 7.5 Verification & Manual Controls
<!-- TEMPLATE: sanity checks, holds, approvals and operator overrides. -->

### 7.6 Background Jobs
<!-- TEMPLATE: schedules, overlap rules, failure handling, what tests do instead. -->

### 7.7 External Integrations
<!-- TEMPLATE: third-party services and sites, permissions, fetch rules, takedown handling. -->

### 7.8 Other Rules
<!-- TEMPLATE: anything else, or remove this heading and update the index. -->

### 7.9 Database Schema & ERD
<!-- TEMPLATE: the database, migrations folder, a Mermaid erDiagram, a table of tables (entity, one row per, notes), and keys, indexes and delete rules. Mark planned columns "Planned (Phase N)". A pull request that changes the schema updates this section (CQ-12). -->

```mermaid
erDiagram
    Example ||--o{ Child : "has"
```
