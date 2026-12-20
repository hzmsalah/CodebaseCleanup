---
name: android-vitals
description: >-
  Review offline Android CLI DEX optimization JSON reports (AAB/APK), R8
  optimization/shrinking/obfuscation ratios, Play Console 25% thresholds, known
  R8 statistics overflow versions, and keep-rule hygiene without building,
  signing, or modifying Gradle. Use when asked to audit Android vitals, R8/DEX
  code optimization, ProGuard keep rules, or compare Android releases. راجع
  تحسين كود أندرويد وملفات DEX وR8 وقارن إصدارين.
license: MIT
compatibility: >-
  Requires Python 3.10+ (standard library only). Works completely offline on
  saved Android CLI analysis JSON exports; never builds or opens APK/AAB files.
metadata:
  author: "Hazem Salah (@hzmsalah) & Ammar Shihattah (@ammar-shihatah)"
  version: "2.0.0"
---

# Android Vitals & DEX / R8 Optimization Review

Analyze saved offline Android CLI optimization JSON reports, separate matched
R8 statistics from heuristic estimates, flag known R8 overflow versions,
inspect ProGuard/R8 keep rules, and deliver safe, testable optimization plans.

Follow [references/android-vitals.md](./references/android-vitals.md) for full
threshold rules, R8 overflow version floors, and safety requirements.

## Hard Boundaries

- **Strictly read-only and offline.** Never build, sign, upload, modify Gradle
  files, install tools, fetch dependencies, or open APK/AAB binaries directly
  inside this review.
- **Never fabricate ratios.** Keep optimization, shrinking, and obfuscation
  independent; never infer percentages from Gradle config, archive size, or
  static analysis. Keep heuristic/mapping estimates visibly distinct from
  matched R8 statistics.
- **Never pass signing material or raw artifacts** to the JSON importer.

---

## Workflow

1. **Parse and compare saved JSON evidence:** From this skill's directory, run
   [scripts/android_vitals.py](./scripts/android_vitals.py) with `--lang en`
   (default) or `--lang ar` to match the user's language:
   ```bash
   python3 -B scripts/android_vitals.py current.json --lang en
   python3 -B scripts/android_vitals.py current.json --before previous.json --target 80 --lang ar
   ```
   Use `--kind game` for games (50 MB DEX floor vs. 10 MB for apps) and
   `--format json` for machine-readable handoff. Set `--target` (whole percent
   `0–99`) only when the project has an explicit stricter goal.
2. **Verify R8 eligibility & thresholds:**
   - Confirm exact R8 version (flagging unpatched overflow releases: `8.10.x <
     8.10.33`, `8.11.x < 8.11.23`, `8.12.x < 8.12.19`, `8.13.x < 8.13.4`,
     `9.0.0`).
   - Evaluate the 25% Android vitals floor using unrounded ratios and note
     MB/MiB boundary cases for Play Console verification.
   - Compare uncompressed DEX bytes separately from ratios and never compare
     incompatible artifact types or categories.
3. **Audit release config & keep rules (read-only):** Inspect release
   minification, full mode, merged consumer rules, and overly broad
   package-wide keep rules, tracing constraints to actual libraries and entry
   points (protecting reflection, JNI, serialization, RN/Expo bridges, auth,
   biometrics, deep links, and checkout).
4. **Report decision-ready findings:** Reply in the user's language with
   measured values, source classification, verified keep-rule findings,
   release-test requirements, mapping-file retention notes, and rollback plan.
   Stop at the report unless edits are explicitly authorized.
