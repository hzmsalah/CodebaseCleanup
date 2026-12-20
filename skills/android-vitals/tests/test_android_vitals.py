"""Only synthetic android analyze records. No Android installation or artifacts."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from android_vitals import describe_vitals, read_vitals, validate_vitals


class AndroidVitals(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "example.json"
        self.stats = dict(optimizationRatio=.82, shrinkingRatio=.83, obfuscationRatio=.84)
        self.meta = dict(version="8.13.4", r8DexChecksumStatus="EXACT_MATCH", stats=self.stats)
        self.analysis = dict(agpVersion="8.13.0", r8Json=self.meta,
                             uncompressedDexSizeBytes="25000000", mappingObfuscationRatio=.73,
                             dexHeuristicObfuscationRatio=.67)
        self.item = dict(artifactPath="private/client/app.aab",
                         optimization=dict(bundleAnalysisResult=self.analysis))

    def read(self, kind="app"):
        self.path.write_text(json.dumps(dict(results=[self.item])), encoding="utf-8")
        return read_vitals(self.path, kind)

    def test_read_only_counts_and_no_paths(self):
        data = self.read()
        self.assertEqual(data["source"], "r8")
        self.assertEqual(data["dex_bytes"], 25000000)
        self.assertNotIn("private", json.dumps(data))
        text = " ".join(describe_vitals(data))
        self.assertNotIn("هدف المشروع", text)
        for token in ("82.00%", "83.00%", "84.00%", "25%", "10 MB", "8.13.4"):
            self.assertIn(token, text)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_thresholds_use_raw_scores(self):
        for ratio, official, goal in ((.25, "عند الحد", "ما اتحققش"),
                                      (.249999, "أقل من الحد", "ما اتحققش"),
                                      (.8, "عند الحد", "ما اتحققش"),
                                      (.800001, "عند الحد", "الهدف اتحقق")):
            with self.subTest(ratio=ratio):
                self.stats["optimizationRatio"] = ratio
                lines = describe_vitals(self.read(), target=80)
                self.assertIn(official, lines[2])
                self.assertIn(goal, lines[3])

    def test_optional_project_target_is_independent_of_google_threshold(self):
        data = self.read()
        for target in (False, -1, 1.5, 100, "80"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                describe_vitals(data, target=target)
        self.assertIn("الهدف اتحقق", describe_vitals(data, target=0)[3])
        self.assertIn("ما اتحققش", describe_vitals(data, target=82)[3])
        self.stats["shrinkingRatio"] = .820001
        self.assertIn("أعلى من 82%", describe_vitals(self.read(), target=82)[1])
        self.assertIn("25%", describe_vitals(self.read(), target=82)[2])

    def test_dex_floor_and_borderline_units(self):
        for kind, size, hint in (("app", 9000000, "استرشادية"), ("game", 25000000, "استرشادية"),
                                 ("app", 10000000, "قريب"), ("game", 50 * 2**20, "عند الحد")):
            with self.subTest(kind=kind, size=size):
                self.analysis["uncompressedDexSizeBytes"] = size
                self.assertIn(hint, describe_vitals(self.read(kind))[2])

    def test_overflow_releases_and_patched_versions(self):
        for major_minor, patch in (("8.10", 33), ("8.11", 23), ("8.12", 19),
                                   ("8.13", 4), ("9.0", 1)):
            with self.subTest(release=major_minor):
                self.meta["version"] = f"{major_minor}.{patch-1}"
                self.assertEqual(self.read()["source"], "mapping")
                self.meta["version"] = f"{major_minor}.{patch}"
                self.assertEqual(self.read()["source"], "r8")

    def test_bad_checksum_or_d8_never_confirms_a_score(self):
        self.meta["r8DexChecksumStatus"] = "MISMATCH"
        fallback = self.read()
        self.assertEqual(fallback["obfuscation"], .73)
        self.assertIsNone(fallback["shrinking"])
        self.assertIn("غير محسوم", describe_vitals(fallback, target=80)[3])
        self.analysis.pop("r8Json")
        self.analysis.pop("mappingObfuscationRatio")
        self.analysis["r8DexMarkerMetadata"] = {"r8Enabled": False}
        self.assertEqual(self.read()["source"], "heuristic")
        self.analysis.pop("dexHeuristicObfuscationRatio")
        self.assertEqual(self.read()["source"], "unknown")

    def test_standalone_apk_uses_only_dex_estimate(self):
        self.item.update(artifactPath="artifacts/test.apk", optimization=dict(apkAnalysisResult=self.analysis))
        data = self.read()
        self.assertEqual((data["source"], data["obfuscation"]), ("heuristic", .67))
        self.assertIsNone(data["optimization"])
        self.assertIn("تقدير", describe_vitals(data)[1])

    def test_invalid_input_and_tampered_snapshot(self):
        data = self.read()
        for change in ({"extra": "file"}, {"dex_bytes": True}, {"r8": "9.0.0"},
                       {"kind": "other"}, {"artifact": "apk"}, {"source": "unknown"},
                       {"agp": "<html>"}, {"shrinking": -1}, {"optimization": float("nan")},
                       {"obfuscation": True}, {"shrinking": 81}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_vitals(dict(data, **change))
        for raw in ("{", '{"results":[]}', '{"results":[1,2]}', '{"results":[{}]}',
                    '{"results":[{}],"results":[]}', '{"results":[{"artifactPath":"wrong.aar"}]}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.path.write_text(raw)
                read_vitals(self.path)
        self.path.unlink()
        with self.assertRaises(ValueError):
            read_vitals(self.path)

    def test_english_description_and_standalone_cli(self):
        import io
        from contextlib import redirect_stdout
        from android_vitals import main as vitals_main

        data = self.read()
        lines_en = describe_vitals(data, target=80, lang="en")
        self.assertIn("Matched R8 statistics", lines_en[1])
        self.assertIn("Project target (> 80% on each ratio): met.", lines_en[3])
        self.assertIn("Project target (> 99% on each ratio): not met.", describe_vitals(data, target=99, lang="en")[3])
        buf = io.StringIO()
        with redirect_stdout(buf):
            vitals_main([str(self.path), "--target", "80", "--lang", "en", "--format", "json"])
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["android_target"], 80)
        self.assertEqual(len(payload["android"]), 1)
        self.assertTrue(any("Matched R8 statistics" in line for line in payload["summary"]))
