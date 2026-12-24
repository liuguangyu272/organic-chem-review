import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/organic-chem-review"
sys.path.insert(0, str(SKILL / "scripts"))
import inline_figure


class InlineTests(unittest.TestCase):
    def test_offline_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in inline_figure.catalog():
                report = inline_figure.reference(key, Path(tmp))
                for name in report["images"]:
                    with Image.open(name) as im:
                        self.assertGreater(im.width, 200)
                        self.assertTrue(
                            any(a != b for a, b in im.convert("RGB").getextrema())
                        )

    def test_reformatsky_without_site_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run(
                [
                    sys.executable,
                    "-S",
                    str(SKILL / "scripts/inline_figure.py"),
                    "--example",
                    "reformatsky",
                    "--output",
                    tmp,
                ],
                capture_output=True,
                check=True,
                env={**__import__("os").environ, "PYTHONUTF8": "1"},
            )
            self.assertEqual(len(json.loads(run.stdout)["images"]), 2)

    def test_no_partial_match(self):
        with self.assertRaises(ValueError):
            inline_figure.reference("reformatsky-other-substrate", Path.cwd())

    def test_condensed(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = inline_figure.scheme(
                [["CH3COOEt + OH-", "H2O", "CH3COO- + EtOH"]], Path(tmp)
            )
            self.assertIn("no electron arrows", result["kind"])
            self.assertTrue(Path(result["images"][0]).is_file())
