> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 8. Section numbers are global; the index maps each one to its file.

## 8. Backend Testing

### 8.1 Rules
- Tests that need Docker carry an `Integration` category; pure unit suites run with no Docker daemon.
- Integration tests use the real database engine in a container (Testcontainers), never an in-memory substitute.
- Tests never call external services or sites; they use recorded fixtures.
- Time comes from an injected fake clock, never the system clock — including timeout and deadline cancellation timers (linked with the caller's token), so deadline tests run deterministically and distinguish a timeout from an unrelated failure.
- Shared test vectors (expected inputs and outputs for the core rules) live in one folder used by every stack that implements the rule.
- Rules that must hold for every input get property-based tests, and the core logic is mutation-tested (Section 11.3). No test mocks the code it tests, and none only recomputes the production formula.
- Restart safety: a test stops the host in the middle of a multi-step write and proves nothing half-written was committed, then starts it again and proves it recovers (Section 13).
<!-- TEMPLATE: test framework, assertion library, anything prohibited. -->

### 8.2 Required Test Suites
<!-- TEMPLATE: one numbered item per suite, listing the cases it must cover in plain words. Every rule in Section 7 and every route in Section 6 appears here. -->
1. …
