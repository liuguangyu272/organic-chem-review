import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from io import StringIO
from PIL import Image

SKILL = Path(__file__).resolve().parents[1] / "skills/organic-chem-review"
sys.path.insert(0, str(SKILL / "scripts"))
import reaction_book as book


class ReactionBookTests(unittest.TestCase):
    def test_offline_examples(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "lesson.html"

            def convert(svg, png):
                Image.new("RGB", (2, 2), "white").save(png)

            with patch.object(book, "make_png", side_effect=convert) as mock:
                report = book.build(SKILL / "assets/reaction-book.json", output)
            self.assertEqual(mock.call_count, 3)
            self.assertEqual(report["status"], "ok")
            self.assertEqual(len(report["previews"]), 3)
            for item in report["previews"]:
                self.assertTrue(Path(item["png"]).is_file())
            self.assertEqual(
                output.read_text(encoding="utf8").count("data:image/svg+xml;base64,"), 3
            )
            full = (output.parent / "lesson-1-full.svg").read_text(encoding="utf8")
            self.assertEqual(full.count("class='mech-arrow'"), 4)
            steps = (output.parent / "lesson-1-steps.svg").read_text(encoding="utf8")
            self.assertIn("Proton transfer", steps)
            route = (output.parent / "lesson-2-full.svg").read_text(encoding="utf8")
            self.assertIn("Retrosynthesis", route)
            self.assertIn("Forward synthesis", route)

    def test_wrapping_preserves_last_product(self):
        spec = json.loads(
            (SKILL / "assets/mechanisms/sn2.json").read_text(encoding="utf8")
        )
        panel = next(book.panels(spec))
        overview, _ = book.mech(
            "Wrap", [("step", "note", "", 0)] * 8, [panel] * 8, join=False
        )
        self.assertGreater(float(book.ET.fromstring(overview).get("height")), 200)
        self.assertEqual(overview.count("class='reaction-arrow'"), 8)

    def test_invalid_route(self):
        with self.assertRaises(ValueError):
            book.render("bad", ["CC", "CCC"], ["MeI"], [0, 1], ["remove Me"])

    def test_caption_mismatch(self):
        with self.assertRaises(ValueError):
            book.mech("bad", [], ["unvalidated"])

    def test_html_escaping(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "lesson.html"
            book.page(
                [({"name": "</script><script>bad"}, [book.svg(12, 12, "")])], dest
            )
            self.assertNotIn("</script><script>bad", dest.read_text(encoding="utf8"))

    def test_preview_failures_cannot_reuse_old_output(self):
        with tempfile.TemporaryDirectory() as directory:
            svg = Path(directory) / "old.svg"
            png = svg.with_suffix(".png")
            for outcome in ["converter unavailable", None, RuntimeError("crashed")]:
                with self.subTest(outcome=outcome):
                    Image.new("RGB", (2, 2)).save(png)
                    with patch.object(book, "make_png", side_effect=[outcome]):
                        entry = book.preview(svg)
                    self.assertEqual(entry["status"], "failed")
                    self.assertIsNone(entry["png"])
                    self.assertTrue(entry["reason"])
                    self.assertFalse(png.exists())

    def test_cli_preview_options(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "lesson.html"
            source = Path(directory) / "route.json"
            items = json.loads((SKILL / "assets/reaction-book.json").read_text("utf8"))
            source.write_text(json.dumps([items[1]]), "utf8")
            args = ["--input", str(source), "--output", str(output)]
            for flags in [[], ["--png"], ["--no-png"]]:
                enabled = flags != ["--no-png"]
                with self.subTest(flags=flags), patch.object(
                    book, "make_png", return_value="No converter"
                ) as mock, patch("sys.stdout", new_callable=StringIO) as stream:
                    self.assertEqual(book.main(args + flags), int(enabled))
                    report = json.loads(stream.getvalue())
                    self.assertEqual(mock.called, enabled)
                    self.assertEqual(report["png_requested"], enabled)
                    self.assertTrue(output.is_file())
                    if enabled:
                        self.assertEqual(report["status"], "preview_failed")
                        self.assertEqual(
                            report["previews"][0]["reason"], "No converter"
                        )
                    else:
                        self.assertEqual(report["previews"], [])
