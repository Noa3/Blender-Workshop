"""Tests for the out-of-tree native Godot runner (Python standard library)."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parent.parent / "check_godot.py"


class RunnerTests(unittest.TestCase):
    def run_check(self, *args):
        return subprocess.run(
            [sys.executable, str(RUNNER), *map(str, args)],
            capture_output=True, text=True, timeout=120,
        )

    def test_missing_glb_is_rejected_before_creating_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "take"
            result = self.run_check("--glb", Path(tmp) / "missing.glb", "--out", out)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("input GLB not found", result.stderr)
            self.assertFalse(out.exists())

    @unittest.skipUnless(os.getenv("GODOT4") and os.getenv("COURIER_GLB"),
                         "set GODOT4 and COURIER_GLB for native integration")
    def test_rejects_unimported_action_instead_of_playing_first_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_check("--glb", os.environ["COURIER_GLB"],
                                    "--godot", os.environ["GODOT4"],
                                    "--out", Path(tmp) / "take", "--action", "NotTheCourierAction")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing action 'NotTheCourierAction'", result.stderr)
            self.assertIn("HeadTurn", result.stderr)

    @unittest.skipUnless(os.getenv("GODOT4") and os.getenv("COURIER_GLB"),
                         "set GODOT4 and COURIER_GLB for native integration")
    def test_game_captures_locked_far_pair_from_the_exact_asset(self):
        import hashlib
        import json
        glb = Path(os.environ["COURIER_GLB"])
        with tempfile.TemporaryDirectory() as tmp:
            # Scene/output folders are not constrained by Wayland's UNIX socket length.
            out = Path(tmp) / ("nested-output-" * 7) / "take"
            result = self.run_check("--glb", glb, "--godot", os.environ["GODOT4"], "--out", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = out / "godot-report.json"
            self.assertTrue(report.is_file(), "No report from a real game renderer")
            data = json.loads(report.read_text())
            self.assertEqual(data["asset"]["sha256"], hashlib.sha256(glb.read_bytes()).hexdigest())
            self.assertNotEqual(data["engine"]["display"].lower(), "headless")
            self.assertGreater(data["animation"]["max_head_turn_deg"], 8)
            self.assertTrue(data["checks"] and all(data["checks"].values()), data["checks"])
            shots = data["shots"]
            self.assertEqual(shots["far_thin"]["state"], shots["far_wide"]["state"])
            self.assertNotEqual(shots["near_thin"]["state"]["camera_m"], shots["far_thin"]["state"]["camera_m"])
            for key in ("near_thin", "far_thin", "far_wide"):
                shot = shots[key]
                self.assertEqual(shot["state"]["viewport_px"], [640, 360])
                self.assertTrue(shot["state"]["active"])
                self.assertEqual((out / shot["image"]).read_bytes()[8:12], b"WEBP")
            pixels = data["pixels"]
            self.assertGreaterEqual(pixels["far_wide_vs_none"]["pixels_64"],
                                    2 * pixels["far_thin_vs_none"]["pixels_64"])
            self.assertGreater(pixels["near_material_vs_import"]["pixels_24"], 0)
            boundary = data.get("relight")
            self.assertIsNotNone(boundary, "No native light-only control for the Blender face-property boundary")
            self.assertTrue(boundary["same_rgb8"])
            self.assertFalse(boundary["head_has_EdgeSoftness_property"])
            self.assertGreater(boundary["key_energy"], 0)
            budget = data["example_budget"]
            self.assertEqual(budget["near_base_triangles"], data["asset"]["base_triangles_both_variants"]
                             - data["asset"]["mark_triangles"]["FaceContourFar"])


if __name__ == "__main__":
    unittest.main()
