"""Inline teaching figures without RDKit. Reference copies require only Python."""

import argparse
import json
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "assets" / "figures"


def catalog():
    return json.loads((LIB / "index.json").read_text(encoding="utf8"))


def reference(key, output):
    entries = catalog()
    if key not in entries:
        raise ValueError("Unknown example. Use --list to check substrates.")
    files = []
    for suffix in ("", "-steps"):
        source = LIB / (key + suffix + ".png")
        if suffix and not source.exists():
            continue
        data = source.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Invalid PNG")
        dest = output / source.name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data)
        files.append(str(dest.resolve()))
    return dict(kind="reference", example=entries[key], images=files)


def scheme(rows, output):
    """Render supplied condensed formulas, without claiming structural validation."""
    from PIL import Image, ImageDraw, ImageFont

    if not isinstance(rows, list) or not rows or len(rows) > 12:
        raise ValueError("Expected 1–12 rows of [left, condition, right]")
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != 3
            or not all(
                isinstance(x, str) and x.isascii() and x.isprintable() and len(x) <= 60
                for x in row
            )
            or not row[0].strip()
            or not row[2].strip()
        ):
            raise ValueError("Use short ASCII formulas and conditions, e.g. CH3COOH")

    def font(size):
        for family in ("DejaVuSans.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(family, size)
            except OSError:
                pass
        return ImageFont.load_default(size)

    large, small = font(34), font(24)
    left = max(large.getlength(r[0]) for r in rows)
    right = max(large.getlength(r[2]) for r in rows)
    span = max(145, max(small.getlength(r[1]) for r in rows) + 46)
    width = int(left + right + span + 160)
    im = Image.new("RGB", (width, 142 * len(rows) + 16), "white")
    draw = ImageDraw.Draw(im)
    a, b = left + 78, left + 78 + span
    for i, (start, condition, end) in enumerate(rows):
        y = 84 + 142 * i
        draw.text((a - 32, y), start, font=large, fill="#151719", anchor="rm")
        draw.text((b + 32, y), end, font=large, fill="#151719", anchor="lm")
        draw.text(
            ((a + b) / 2, y - 28), condition, font=small, fill="#08766d", anchor="mm"
        )
        draw.line((a, y, b - 13, y), fill="#151719", width=3)
        draw.polygon([(b - 18, y - 7), (b, y), (b - 18, y + 7)], fill="#151719")
    output.mkdir(exist_ok=True, parents=True)
    path = output / "scheme.png"
    im.save(path)
    return dict(
        kind="condensed formulas, no electron arrows or chemistry validation",
        images=[str(path.resolve())],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--list", action="store_true")
    choice.add_argument("--example", choices=catalog())
    choice.add_argument("--scheme", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.list:
        report = catalog()
    elif not args.output:
        parser.error("Supply --output directory")
    elif args.example:
        report = reference(args.example, args.output)
    else:
        report = scheme(
            json.loads(args.scheme.read_text(encoding="utf-8-sig")), args.output
        )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
