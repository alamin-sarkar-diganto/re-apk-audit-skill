"""Tests for scripts/diff_score.py.  Skipped gracefully without Pillow."""
import binascii
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image
    HAVE_PILLOW = True
except ImportError:
    HAVE_PILLOW = False

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "diff_score.py"
spec = importlib.util.spec_from_file_location("diff_score", SCRIPT)
diff_score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diff_score)


@unittest.skipUnless(HAVE_PILLOW, "Pillow not installed")
class DiffScoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.ref = self.dir / "ref.png"
        self.new = self.dir / "new.png"

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, path, size=(100, 100), color=(255, 255, 255)):
        Image.new("RGB", size, color).save(path)
        return path

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.ref), str(self.new),
             *args], capture_output=True, text=True, timeout=60)

    def test_identical_scores_100_with_regions(self):
        self.save(self.ref)
        self.save(self.new)
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(r["similarity_score"], 100.0)
        self.assertEqual(r["changed_pixels_pct"], 0.0)
        self.assertEqual(len(r["regions"]), 16)  # 4x4 grid
        self.assertEqual(r["worst_region"]["similarity_score"], 100.0)
        self.assertFalse(r["aspect_mismatch"])

    def test_worst_region_is_the_broken_corner(self):
        self.save(self.ref)
        img = Image.new("RGB", (100, 100), (255, 255, 255))
        img.paste(Image.new("RGB", (25, 25), (0, 0, 0)), (0, 0))
        img.save(self.new)
        r = json.loads(self.run_cli("--json").stdout)
        self.assertEqual((r["worst_region"]["row"], r["worst_region"]["col"]),
                         (0, 0))
        self.assertEqual(r["worst_region"]["similarity_score"], 0.0)
        self.assertEqual(r["worst_region"]["changed_pixels_pct"], 100.0)
        self.assertGreater(r["similarity_score"], 90)  # average hides it

    def test_threshold_and_min_score_validation(self):
        self.save(self.ref)
        self.save(self.new)
        for args in (("--threshold=256",), ("--threshold=-1",),
                     ("--threshold=abc",), ("--min-score=101",),
                     ("--min-score=-1",), ("--max-pixels=0",),
                     ("--grid=0",), ("--grid=99",)):
            proc = self.run_cli(*args)
            self.assertEqual(proc.returncode, 2, args)
            self.assertNotIn("Traceback", proc.stderr)
        # boundary values are accepted
        self.assertEqual(self.run_cli("--threshold=0",
                                      "--min-score=100").returncode, 0)
        self.assertEqual(self.run_cli("--threshold=255").returncode, 0)

    def test_min_score_failure_exit1(self):
        self.save(self.ref, color=(255, 255, 255))
        self.save(self.new, color=(0, 0, 0))
        proc = self.run_cli("--min-score", "95")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stderr)

    def test_aspect_mismatch_fails_unless_allow_resize(self):
        self.save(self.ref, size=(100, 100))
        self.save(self.new, size=(100, 50))
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("aspect ratio mismatch", proc.stderr)
        proc = self.run_cli("--json", "--allow-resize")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertTrue(r["aspect_mismatch"])
        self.assertTrue(r["size_mismatch_resized"])

    def test_same_aspect_different_size_resizes(self):
        self.save(self.ref, size=(100, 100))
        self.save(self.new, size=(50, 50))
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertFalse(r["aspect_mismatch"])
        self.assertTrue(r["size_mismatch_resized"])
        self.assertEqual(r["similarity_score"], 100.0)

    def test_huge_image_rejected_from_header(self):
        # Patch a tiny PNG's IHDR to claim 10000x5000 = 50 MP (> 40 MP cap)
        # without allocating it; rejection must happen before decoding.
        self.save(self.ref, size=(10, 10))
        self.save(self.new, size=(10, 10))
        data = bytearray(self.ref.read_bytes())
        struct.pack_into(">II", data, 16, 10000, 5000)
        ihdr_data = bytes(data[16:29])
        struct.pack_into(">I", data, 29,
                         binascii.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF)
        self.ref.write_bytes(bytes(data))
        self.assertEqual(diff_score.DEFAULT_MAX_PIXELS, 40_000_000)
        proc = self.run_cli("--json")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("exceeds cap", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_max_pixels_configurable(self):
        self.save(self.ref, size=(100, 100))
        self.save(self.new, size=(100, 100))
        proc = self.run_cli("--max-pixels", "9999")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("exceeds cap", proc.stderr)

    def test_changed_pct_uses_threshold(self):
        self.save(self.ref, color=(100, 100, 100))
        self.save(self.new, color=(110, 100, 100))  # delta 10
        r = json.loads(self.run_cli("--json", "--threshold", "24").stdout)
        self.assertEqual(r["changed_pixels_pct"], 0.0)
        r = json.loads(self.run_cli("--json", "--threshold", "5").stdout)
        self.assertEqual(r["changed_pixels_pct"], 100.0)

    def test_diff_out_heatmap(self):
        self.save(self.ref)
        self.save(self.new, color=(0, 0, 0))
        out = self.dir / "diff.png"
        proc = self.run_cli("--diff-out", str(out))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with Image.open(out) as img:
            self.assertEqual(img.size, (100, 100))
            self.assertEqual(img.convert("RGB").getpixel((0, 0)), (255, 40, 40))

    def test_missing_file_exit2(self):
        self.save(self.new)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.dir / "nope.png"),
             str(self.new)], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
