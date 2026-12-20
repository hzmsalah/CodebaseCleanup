# Android vitals and DEX optimization

Use this review lane for Android, native modules in cross-platform apps, R8
and Play Console code optimization. The scope is compiled DEX code. Review
JavaScript bundles, native libraries, iOS, API and web performance separately.

## Evidence and scope

1. Identify app or game, build number, variant, revision, artifact type and
   evidence source. Verify the relationship between the report and the selected
   artifact. Record only non-sensitive identifiers in the review scope.
2. Prefer a saved Play Console observation for the specified release and
   preserve its date. Label a local analysis separately. If available, an
   already-installed Android CLI can inspect a trusted existing bundle offline.
   Use a fresh private output path outside the repository. A saved export is
   sufficient. Never build, sign, upload, change Gradle, install tools, fetch
   dependencies or publish as part of this review.
3. If no artifact measurements are available, record the coverage gap. Inspect
   existing release settings and keep rules. Never infer percentages from
   configuration, archive size, missing indicators, or static analysis.
4. Bind the before and after files to equivalent variants, package and
   category. Compare the three individual values only on compatible evidence.
   Keep a previous estimate visible as an estimate. Compare uncompressed DEX
   bytes independently. Avoid promises about startup speed or runtime safety.

```sh
android analyze --analysis=optimization --format=json "$EXISTING_AAB" > "$NEW_PRIVATE_FILE"
python3 -B scripts/review_history.py start --project ExampleApp \
  --repo Mobile="$MOBILE_ROOT" --android-json "$CURRENT_JSON" --android-before "$PREVIOUS_JSON"
```

The CLI importer reads a single AAB or APK result per JSON. Omit
`--android-before` for a single observation. Use `--android-kind game` for a
game. Do not pass signing material, an APK or an AAB to the JSON importer.
Preserve the aggregate `android` array in the returned template when preparing
`finish`. The tool never follows artifact paths in the export. Use an explicit
prior JSON so unrelated releases do not become the basis for comparison.
Saved reviews can be reprinted without Node, Gradle, Android CLI or artifacts.

## Interpretation

- Report optimization, shrinking and obfuscation independently. Keep
  unavailable values unknown. Use unrounded ratios for threshold decisions.
- To opt in to a stricter project goal, pass `--android-target 80` alongside
  `--android-json` at `start`. Supply a whole percent from 0 to 99. In this
  example, **each** matched R8 ratio must exceed 80% before rounding. Exactly
  80% fails the project goal. An estimate alone leaves it undetermined.
  Preserve `android_target` in the evidence template. Reprints retain this
  setting. Each new review starts with no project goal unless supplied.
- Google documents a 25% minimum per metric
  when the artifact has at least 10 MB of uncompressed DEX for apps or 50 MB
  for games. Recommendations can still appear below those sizes. Near the unit
  boundary, verify classification in Play Console.
- The local importer conservatively uses the three R8 ratios for AABs with
  matching metadata, compatible R8 and a complete valid set. For missing or
  unreliable metadata it labels mapping or DEX obfuscation estimates and
  leaves optimization and shrinking unavailable. For standalone APKs it
  accepts only the DEX heuristic. R8 Configuration Analyzer evaluates keep
  rules earlier in the process. Keep its diagnostics separate from final scores.
- Check for R8 statistics overflow on 8.10.x before 8.10.33, 8.11.x before
  8.11.23, 8.12.x before 8.12.19, 8.13.x before 8.13.4 and 9.0.0. Verify the
  actual R8 version, including overrides. Check current Android documentation
  before proposing a compatible AGP or R8 update.

## Review and proposed fixes

Inspect release minification, the optimized default configuration, full mode,
merged consumer rules and broad package-wide keep rules. Trace the source of
each constraint to its library and actual entry points. Treat resource shrinking
as a separate check. A missing measurement alone cannot establish a defect.

For each confirmed issue, use the standard register ID and include a minimal
proposal, likely impact on users, what could break, a rollback plan and tests.
Where relevant, protect reflection, JNI, serialization, cross-platform bridges,
authentication and biometrics, notifications, camera, deep links, checkout
and offline recovery. Require separate release
testing before recommending rollout. Preserve the release-specific mapping
securely for retracing. A favorable score alone cannot close functional issues.

## Official references

- [Android vitals DEX code optimization](https://developer.android.com/topic/performance/vitals/code-optimization)
  redirects to [the Android vitals page](https://developer.android.com/google/play/vitals/code-optimization).
  This integration follows the guidance dated 2026-12-16 UTC.
- [Android CLI analyze](https://developer.android.com/tools/agents/android-cli/commands/analyze)
- [Enable app optimization](https://developer.android.com/topic/performance/app-optimization/enable-app-optimization)
- [R8 Configuration Analyzer](https://developer.android.com/topic/performance/app-optimization/r8-configuration-analyzer)
