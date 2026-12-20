import json
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/organic-chem-review"
sys.path.insert(0, str(SKILL / "scripts"))
import reaction_book as book


class ReactionBookTests(unittest.TestCase):
    def test_offline_examples(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "lesson.html"
            book.build(SKILL / "assets/reaction-book.json", output)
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
