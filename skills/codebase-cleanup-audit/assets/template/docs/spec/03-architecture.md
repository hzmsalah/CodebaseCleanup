> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 3. Section numbers are global; the index maps each one to its file.

## 3. Repository Layout

<!-- TEMPLATE: the planned tree first; once code exists, replace it with the real tree (`git ls-files`) and keep it current. -->
This tree lists every tracked file, except generated files and lockfiles inside project folders. Keep it current: a pull request that adds, removes or renames a file updates this tree (Section 11.5, CQ-12).

```text
{{project-root}}/
├── SPEC.md                         # Specification index: Section 0, the file list and the reading map
├── AGENTS.md                       # Short agent entry point: read SPEC.md, commands, gate (Section 11.3)
├── README.md                       # Setup, where to start reading
├── .editorconfig                   # Indentation, line endings and final newlines (Section 11.5)
├── .github/workflows/ci.yml        # The gate in CI (Section 11.3)
├── docs/
│   ├── spec/                       # The specification, one file per section
│   ├── brief.md                    # The original brief (background, not normative)
│   └── phase-N.md                  # What each phase built, its decisions and its gate results
├── scripts/
│   ├── verify-spec-refs.mjs        # Gate step 0: the spec index, section references and links
│   └── check-line-length.mjs       # Gate step 0b: no tracked source line over 120 characters
├── .agents/skills/                 # How-to guides for agents (Section 11.4)
└── …
```

### 3.1 Request & Data Flow
How a request travels from the user to storage and back. Read this first when you are new to the code; the tree above shows where each file lives. If the code moves, update this section in the same pull request.

**Who does what**
<!-- TEMPLATE: one row per layer. The "Never does" column is what keeps the architecture clean. -->

| Layer | Lives in | Does | Never does |
|---|---|---|---|
| | | | |

**The one rule to remember:** <!-- TEMPLATE: the single idea that explains the data flow, e.g. "reads compute, writes persist". -->

**1. Read: <!-- TEMPLATE: the main read path -->**
<!-- TEMPLATE: a Mermaid sequenceDiagram, then numbered steps naming the real files, middleware order, queries and mapping. -->

**2. Write: <!-- TEMPLATE: the main write path -->**
<!-- TEMPLATE: numbered steps, including validation, transactions, side effects, and how an error travels back to the user. -->

**3. Background work**
<!-- TEMPLATE: scheduled jobs, queues, retention. -->
