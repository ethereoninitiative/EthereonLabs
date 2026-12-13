"""Focused Temporal Orientation Navigator R1 sea trials."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from temporal_orientation_navigator_r1 import INPUT_SCHEMA, build_orientation


def point(stamp, ref="fixture://explicit-time", kind="caller_declared", scope="trial"):
    return {"scope_id": scope, "timestamp": stamp, "source_ref": ref, "source_kind": kind}


def fixture():
    return {"schema_version": INPUT_SCHEMA, "scope_id": "trial",
            "present": point("2026-12-12T19:33:00-07:00"),
            "previous_encounter": point("2026-12-12T07:45:00-07:00"),
            "saved_return": point("2026-12-10T12:00:00Z"),
            "saved_return_review_after_seconds": 86400}


class NavigatorTrial(unittest.TestCase):
    def test_separate_intervals(self):
        r = build_orientation(fixture())
        self.assertEqual(r["encounter_interval"]["elapsed_microseconds"], 42480000000)
        self.assertEqual(r["saved_return_age"]["elapsed_microseconds"], 225180000000)
        self.assertTrue(r["review_policy"]["threshold_exceeded"])

    def test_absence_is_not_first_encounter_or_activity(self):
        p = fixture()
        p["previous_encounter"] = None
        r = build_orientation(p)
        self.assertEqual(r["encounter_interval"]["status"], "unavailable")
        self.assertIsNone(r["encounter_interval"]["elapsed_microseconds"])
        self.assertEqual(r["saved_return_age"]["status"], "known")
        self.assertEqual(r["reassessment"]["changes_during_interval"], "unknown")

    def test_missing_present(self):
        p = fixture()
        p["present"] = None
        r = build_orientation(p)
        self.assertEqual(r["encounter_interval"]["status"], "unavailable")
        self.assertEqual(r["saved_return_age"]["status"], "unavailable")
        self.assertIsNone(r["review_policy"]["threshold_exceeded"])

    def test_offset_equivalence_and_zero(self):
        p = fixture()
        p["previous_encounter"] = point("2026-12-13T02:33:00Z")
        r = build_orientation(p)
        self.assertEqual(r["encounter_interval"], {"status": "known", "elapsed_microseconds": 0})

    def test_fractional_time_and_policy_boundary(self):
        p = fixture()
        p["present"] = point("2026-12-13T00:00:00.000001Z")
        p["saved_return"] = point("2026-12-12T00:00:00Z")
        self.assertTrue(build_orientation(p)["review_policy"]["threshold_exceeded"])
        p["present"] = point("2026-12-13T00:00:00Z")
        self.assertFalse(build_orientation(p)["review_policy"]["threshold_exceeded"])
        p["saved_return_review_after_seconds"] = None
        self.assertIsNone(build_orientation(p)["review_policy"]["threshold_exceeded"])

    def test_clock_order_conflict_never_clamps(self):
        p = fixture()
        p["previous_encounter"] = point("2026-12-13T02:34:00Z")
        p["saved_return"] = point("2026-12-13T02:35:00Z")
        r = build_orientation(p)
        for k in ("encounter_interval", "saved_return_age"):
            self.assertEqual(r[k], {"status": "clock_order_conflict", "elapsed_microseconds": None})
        self.assertIsNone(r["review_policy"]["threshold_exceeded"])

    def test_reject_ambiguous_or_invalid_dates(self):
        for stamp in ("2026-12-12", "2026-12-12T07:45:00", "2026-12-12T07:45:00-00:00",
                      "2026-02-30T07:45:00Z", "2026-12-12T07:45:00+00:60",
                      "2026-12-12T07:45:00.1234567Z", "0001-01-01T00:00:00+01:00"):
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                p = fixture()
                p["previous_encounter"] = point(stamp)
                build_orientation(p)

    def test_reject_mixed_scope_and_authority_injection(self):
        p = fixture()
        p["previous_encounter"]["scope_id"] = "other"
        with self.assertRaises(ValueError):
            build_orientation(p)
        p = fixture()
        p["execution_authorized"] = True
        with self.assertRaises(ValueError):
            build_orientation(p)
        p = fixture()
        p["previous_encounter"]["execution_authorized"] = True
        with self.assertRaises(ValueError):
            build_orientation(p)

    def test_bad_thresholds(self):
        for value in (-1, True, 1.5, 3155760001):
            with self.subTest(value=value), self.assertRaises(ValueError):
                p = fixture()
                p["saved_return_review_after_seconds"] = value
                build_orientation(p)

    def test_deterministic_no_io_or_authority(self):
        p = fixture()
        original = deepcopy(p)
        with patch.object(Path, "open", side_effect=AssertionError("unexpected IO")), \
                patch("subprocess.run", side_effect=AssertionError("unexpected process")):
            r = build_orientation(p)
            self.assertEqual(r, build_orientation(p))
        self.assertEqual(p, original)
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["identity_authenticated"])
        self.assertFalse(r["ongoing_cognition_inferred"])
        self.assertFalse(r["references_authenticated"])
        self.assertFalse(r["reassessment"]["action_selected"])

    def test_cli_rejects_duplicate_keys_and_is_read_only(self):
        script = Path(__file__).with_name("temporal_orientation_navigator_r1.py")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.json"
            path.write_text(json.dumps(fixture()), encoding="utf-8")
            before = path.read_bytes()
            cmd = [sys.executable, "-B", str(script), "--input", str(path)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), build_orientation(fixture()))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(d).iterdir()), [path])
            path.write_text('{"scope_id":"x","scope_id":"y"}', encoding="utf-8")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
