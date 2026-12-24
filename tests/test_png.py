import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/organic-chem-review/scripts")
)
from mechanism_tools import make_png


class PngTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "lesson.svg"
        self.dest = self.src.with_suffix(".png")
        self.src.write_text(
            """<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%"
            viewBox="0 0 140 60"><rect width="140" height="60" fill="white"/>
            <svg x="10" y="10" width="30" height="20" overflow="hidden">
              <rect width="90" height="20" fill="red"/>
            </svg>
            <text x="5" y="53" font-family="Arial,Microsoft YaHei,sans-serif">质子转移</text>
            </svg>""",
            encoding="utf8",
        )

    def test_blank_or_incorrect_preview_falls_through(self):
        for size in [(280, 120), (4, 4)]:
            buf = io.BytesIO()
            image = Image.new("RGBA", size, "white")
            image.putpixel((0, 0), (0, 0, 0, 0 if size == (280, 120) else 255))
            image.save(buf, "PNG")
            engine = Mock()
            engine.svg_to_bytes.return_value = buf.getvalue()
            with patch.dict(sys.modules, {"resvg_py": engine, "cairosvg": None}), patch(
                "mechanism_tools.shutil.which", return_value=None
            ), patch.dict("os.environ", {}, clear=True):
                self.assertIn("unavailable", make_png(self.src, self.dest))
                self.assertFalse(self.dest.exists())
                engine.svg_to_bytes.assert_called_once()

    def test_local_nested_svg(self):
        try:
            import resvg_py
        except ImportError:
            self.skipTest("optional resvg-py is not installed")
        with patch.dict(sys.modules, {"cairosvg": None}), patch(
            "mechanism_tools.subprocess.run",
            side_effect=AssertionError("browser started"),
        ):
            self.assertIsNone(make_png(self.src, self.dest))
        with Image.open(self.dest) as output:
            self.assertEqual(output.size, (280, 120))
            self.assertEqual(output.getpixel((40, 40))[:3], (255, 0, 0))
            self.assertEqual(output.getpixel((100, 40))[:3], (255, 255, 255))
            # The Windows test host has a Chinese system font. Linux builders
            # may intentionally have no fonts at all.
            if Path("C:/Windows/Fonts/msyh.ttc").is_file():
                self.assertLess(
                    output.convert("L").crop((0, 70, 275, 118)).getextrema()[0], 80
                )
