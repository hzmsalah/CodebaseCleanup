# Agent skills and tools: evaluation catalog

Third-party agent skills are instructions, and sometimes scripts, that an agent follows without question. This template's rule (Section 11.3) is to **read them, not install them**: useful ideas are rewritten into the project's own skills in `.agents/skills/`, where they can't conflict with the specification. This file records what was evaluated, the verdict, and where its ideas went. Add a row whenever someone recommends a new skill.

Starter catalog of third-party skills and tools. Rows with a link were looked up from their project pages or search summaries, not audited; the rest use names as the source gave them. **Before adopting anything, read every file in it**, including scripts and anything that writes outside the repository.

**Verdicts:** **Ideas adopted:** rewritten into our own skills or checks. **Template candidate:** optional, worth evaluating for a new project. **Built in:** many coding agents already ship an equivalent. **Covered:** existing rules already do this. **Not used:** irrelevant or too heavy.

## Process, review and quality

| Skill or tool | What it is | Verdict | Where the ideas went |
|---|---|---|---|
| Production-hardening checklist ("PHVS") | Access, concurrency, resilience, performance, operations and testing checklist for agent-built code | **Ideas adopted** | `adversarial-review`, `security-review`, `testing-patterns`; Section 11.3's review rule |
| Adversarial "QA breaker" agent | A fresh agent that tries to break a finished phase | **Ideas adopted** | `adversarial-review` skill and the end-of-phase review (Section 11.3) |
| [pstack](https://github.com/backnotprop/pstack) | MIT, ~3.5k stars; a mirror of Poteto's Cursor plugin. `/poteto-mode` with 23 playbooks, ~24 principle skills, `/how`, `/why`, `/tdd`, and two subagents. `/setup-pstack` writes a global model rule to `~/.claude/rules/`. | **Template candidate** for reading | It brings a whole competing methodology, and its setup changes global configuration. Read its principle skills for ideas; don't install it into a spec-driven repo. |
| [ponytail](https://github.com/DietrichGebert/ponytail) | MIT; an always-on ruleset: a "ladder of laziness" and the least code that works. Its 53%-less-code benchmark is self-reported. | **Ideas adopted**, not installed | CQ-14 (low indirection); the dependency allowlist (Section 4). An always-on "least code" rule competes with a spec's required tests and doc comments |
| [agent-skills](https://github.com/addyosmani/agent-skills) (Addy Osmani) | MIT, ~113k stars; 25 lifecycle skills, 9 commands, 4 personas, hooks and scripts | **Template candidate** for reading, not installing | It duplicates a spec-driven workflow and adds hooks. Read `observability-and-instrumentation`, `shipping-and-launch` and `performance-optimization` before a launch phase |
| [Context7](https://github.com/upstash/context7) (Upstash) | ~64k stars; current library docs for agents. The MCP client is MIT; the backend is private, and docs are community-contributed | **Try**, in planning sessions | Fits "never copy APIs from memory" (Section 0). Queries go to a hosted service, so keep client code and secrets out of them, and treat returned docs as untrusted |
| [Graphify](https://github.com/Graphify-Labs/graphify) | MIT; a local tree-sitter code graph, with optional LLM enrichment for other files. The PyPI package is `graphifyy`, and lookalike repos exist | **Template candidate** | For a large or inherited codebase; a small repo with a maintained Section 3 doesn't need it |
| [Agent Reach](https://github.com/Panniantong/Agent-Reach) | ~20k stars; web, YouTube, Twitter and Reddit access through CLIs it installs; login handling unconfirmed | **Not used** | Installs system packages, adds a route around a project's fetch rules, and existing browser and search tools cover research |
| [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) | MIT; pools free-tier keys from many LLM providers behind one endpoint; scoped to personal, single-user use | **Rejected** for client work | Sends code to many free tiers with differing data terms and is unreliable |
| [OmniRoute](https://github.com/diegosouzapw/OmniRoute) | MIT; a gateway over hundreds of providers, including subscription OAuth accounts | **Rejected** for client work | Concentrates every account's tokens in one place, sends code across many providers, and subscription terms may not allow it (check them) |
| simplify | Second-pass refactor for dead code and single-responsibility functions | **Built in** | Built-in agent simplification workflow, used during reviews |
| thermo-nuclear code quality review | A strict code review | **Built in** | Built-in agent code-review workflow (with high reasoning effort), used during reviews |
| code-review-graph | AST and dependency graph for cross-file regressions | **Not used** | Heavy for small codebases; revisit for a large one |
| obra/superpowers | TDD-first workflow and systematic debugging | **Covered** | Every task prompt says to write tests first; `testing-patterns` covers flaky tests |

## Security

| Skill or tool | What it is | Verdict | Where the ideas went |
|---|---|---|---|
| stepsecurity/agent-skills | Hardening GitHub Actions and agent workflows | **Ideas adopted** | `security-review` (read-only permissions, SHA-pinned actions, no persisted credentials, timeouts, protected deploy environments) |
| OWASP / Semgrep code security | Static scanning for injection, XSS, SSRF, secrets | **Template candidate** | `security-review` covers the checks by hand; add Semgrep or CodeQL as a CI job when a project's size justifies it |
| dependency-guard / osv-scanner | Flags vulnerable packages | **Ideas adopted** | The CI `security` job, using `npm audit` and `dotnet list package --vulnerable` (no new tool) |
| [SkillSpector](https://github.com/NVIDIA/SkillSpector) (NVIDIA) | Apache-2.0; scans a skill before use for prompt injection, data exfiltration and supply-chain risks; 64 patterns, SARIF output, `--no-llm` static mode | **Recommended** | Run it on any third-party skill before reading or adopting it. A clean result isn't proof of safety; a person still reads every file |
| [Strix](https://github.com/usestrix/strix) | Apache-2.0, ~74k stars; AI penetration testing with proofs of concept, in a Docker sandbox, using your LLM key | **Recommended** before launch | Only on systems you own or have written permission to test. Code and traffic go to the chosen LLM provider, so confirm that's allowed. Findings are leads to verify |

## UI, design and accessibility

| Skill or tool | What it is | Verdict | Where the ideas went |
|---|---|---|---|
| Taste Skill (Leonxlnx/taste-skill, Dragoon0x/taste-skills) | Visual hierarchy, type scale, spacing, "no AI slop" | **Template candidate** | For a new project **before** its design direction is fixed by its spec. |
| Impeccable | Design-quality guidance for generated UI | **Template candidate** | As above |
| Hallmark | Automated visual critique of layout and density | **Template candidate** | As above, during a design phase |
| [21st.dev Magic MCP](https://mcp.directory/blog/21st-dev-magic-mcp-complete-guide-2026) | Generates shadcn/Tailwind React components through a hosted API; needs an API key; pricing unconfirmed | **Template candidate** for prototypes only | Adds a component kit and its own styling, which a token-based design system refuses. Prompts go to a hosted service |
| Kitchen-UI | UI generation skill (link not provided) | **Template candidate**, unverified | Evaluate with a link |
| hairline (lucasmarkes/hairline, `/hairline-create <idea>`) | Generates a design from an idea | **Template candidate**, unverified | Evaluate with a link; useful at the very start of a design phase |
| Awesome DESIGN.md | A collection of `DESIGN.md` files describing design systems | **Template candidate** | A good format reference for a project's `docs/design/direction.md` |
| Tailwind / design-system linter | Bans arbitrary values and hardcoded colours | **Covered** | A project's `styleRules.test.ts` enforces this directly |
| RTL & BiDi layout specialist | Logical properties, mirrored icons, mixed-script type | **Covered** | A project's RTL/bilingual skill and style-rules test cover this |
| i18n-extract | Finds hardcoded strings for react-i18next or next-intl | **Not used** | Typed dictionaries make missing strings a type error |
| axe-core / WCAG 2.2 auditor | Automated accessibility checks | **Ideas adopted** | axe-core in component tests (`testing-patterns`, Section 4.3) |
| Playwright skill / Playwright CLI | Headless browser flows | **Template candidate** | A CI-only end-to-end job once a project has a deployable stack |

## Not relevant

| Skill or tool | Why |
|---|---|
| img2threejs | 3D scenes from images; no current project needs it |
