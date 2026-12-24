from pathlib import Path
import re, base64, json, html
import argparse, sys, textwrap
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from mechanism_tools import prepare_view, study_colors, make_png
from synthesis_svg import render

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
from codex_organic_chem.mechanism_canvas import (
    validate_mechanism_spec,
    render_mechanism_canvas,
)


def checked(spec):
    result = validate_mechanism_spec(spec)
    if result["blocking_issues"] or result["semantic_checks"]["status"] != "valid":
        raise ValueError(result["blocking_issues"] or "Unverified mechanism")
    return result


def panels(spec):
    checked(spec)
    for j in range(1, len(spec["panels"]) + 1):
        single = prepare_view(spec, panel=j)
        checked(single)
        result = render_mechanism_canvas(single)
        if result["publication_checks"]["blocking_issues"]:
            raise ValueError(result["publication_checks"]["blocking_issues"])
        yield study_colors(result["svg"], single)


def txt(x, y, s, size=14, b=400, c="#181818", align="start"):
    return f'<text x="{x}" y="{y}" font-family="Arial,Microsoft YaHei,sans-serif" font-weight="{b}" font-size="{size}" fill="{c}" text-anchor="{align}">{html.escape(s)}</text>'


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(w)}" height="{round(h)}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>{body}</svg>'


def mech(title, steps, drawings, join=True):
    if not steps or len(steps) != len(drawings):
        raise ValueError("One caption per panel required")
    width = max(
        590,
        50 + len(title) * 10,
        *(float(re.search("viewBox='0 0 (.*?) ", d)[1]) + 40 for d in drawings),
    )
    y = 48
    rows = txt(24, 25, title, 15, 600)
    panels = []
    for j, (name, note, cond, reagent) in enumerate(steps, 1):
        if (
            not isinstance(reagent, int)
            or reagent < 0
            or (reagent and f"id='p1:m{reagent}'" not in drawings[j - 1])
        ):
            raise ValueError("Invalid molecule highlight index")
        if len(cond) > 6:
            note, cond = cond + " · " + note, (
                cond.split(",")[0] if len(cond.split(",")[0]) <= 6 else ""
            )
        s = drawings[j - 1].split("<metadata")[0].strip() + "</svg>"
        s = s.replace("stroke-width:1.35", "stroke-width:0.92").replace(
            "stroke-width:1.6px", "stroke-width:1.35px"
        )
        if reagent:
            s = re.sub(
                f"(<g id='p1:m{reagent}'.*?</g></g>)",
                lambda m: m[0].replace("#000000", "#08766d"),
                s,
                flags=re.S,
            )
        w, h = map(float, re.search("viewBox='0 0 (.*?)'", s)[1].split())
        dx, dy = map(
            float,
            re.search("panel-1' transform='translate[(](.*?)[)]", s)[1].split(","),
        )
        a = float(re.search("reaction-arrow' d='M .*? H ([0-9.]+)", s)[1]) + dx
        s = s[:-6] + txt(a - 21, dy - 7, cond, 10, 400, "#08766d", "middle") + "</svg>"
        panels.append((s, w, a + 6 if join else w, dy, h))
        rows += (
            txt(24, y + 18, f"{j}. {name}", 14, 600)
            + f'<g transform="translate({(width-w)/2},{y+32})">{s}</g>'
        )
        for line in textwrap.wrap(note, int((width - 50) / 13)):
            rows += txt(24, y + 54 + h, line, 13)
            y += 18
        y += h + 62
        if j < len(steps):
            rows += f'<path d="M24 {y-6}h{width-48}" stroke="#dee2e7"/>'
    # Break only between steps. The last frame of each line must keep its product.
    lines = []
    current = []
    for panel in panels:
        if current and sum(z[2] for z in current) + panel[1] > 1000:
            lines.append(current)
            current = []
        current.append(panel)
    lines.append(current)
    full_width = max(
        len(title) * 10 + 32,
        *(24 + sum(z[2] for z in line[:-1]) + line[-1][1] for line in lines),
    )
    body = txt(15, 23, title, 14)
    top = 38
    first = 1
    for line in lines:
        if len(lines) > 1:
            end = first + len(line) - 1
            body += txt(
                15,
                top + 12,
                str(first) if first == end else f"{first}–{end}",
                13,
                600,
                "#08766d",
            )
            first = end + 1
            top += 25
        mid = top + max(z[3] for z in line)
        x = 12
        for k, (s, w, cut, dy, h) in enumerate(line):
            visible = w if k == len(line) - 1 else cut
            body += f'<svg x="{x}" y="{mid-dy}" width="{visible}" height="{h+1}" overflow="hidden">{s}</svg>'
            x += visible
        top = mid + max(z[4] - z[3] for z in line) + 16
    return [svg(full_width, top, body), svg(width, y, rows)]


def page(lessons, output):
    data = []
    for lesson, images in lessons:
        if not images:
            raise ValueError("No diagrams")
        entry = {
            k: lesson[k]
            for k in ("name", "kind", "q", "intro", "body", "quiz", "labels")
            if k in lesson
        }
        entry["images"] = []
        for s in images:
            ET.fromstring(s)
            entry["images"].append(
                "data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode()
            )
        data.append(entry)
    if not data:
        raise ValueError("No lessons")
    template = (
        Path(__file__).resolve().parents[1] / "assets/reaction-book.html"
    ).read_text(encoding="utf8")
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(
        template.replace(
            "/*DATA*/", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
        ),
        encoding="utf8",
    )


def preview(svg_path):
    target = svg_path.with_suffix(".png")
    try:
        target.unlink(missing_ok=True)
        from PIL import Image

        with TemporaryDirectory(dir=target.parent) as folder:
            candidate = Path(folder) / target.name
            warning = make_png(svg_path, candidate)
            if warning:
                raise ValueError(warning)
            if not candidate.is_file():
                raise ValueError("Converter did not produce a PNG")
            with Image.open(candidate, formats=["PNG"]) as image:
                image.verify()
            candidate.replace(target)
    except Exception as exc:
        return {
            "svg": str(svg_path.resolve()),
            "status": "failed",
            "png": None,
            "reason": str(exc) or type(exc).__name__,
        }
    return {
        "svg": str(svg_path.resolve()),
        "status": "ok",
        "png": str(target.resolve()),
    }


def build(source, output, png=True):
    previews = []
    items = json.loads(source.read_text(encoding="utf-8-sig"))
    lessons = []
    for i, item in enumerate(items, 1):
        if (
            not all(
                isinstance(item.get(k), str) and item[k].strip()
                for k in ("name", "q", "intro", "title")
            )
            or not isinstance(item.get("body"), list)
            or not item["body"]
        ):
            raise ValueError("Supply name, q, intro, title and body paragraphs")
        images = []
        if item["kind"] == "合成":
            images.append(render(item["title"], **item["route"]))
            if "spec" in item:
                item["labels"] = ["合成路线", "关键机理图", "分步机理图"]
        elif item["kind"] != "机理":
            raise ValueError("Expected 机理 or 合成")
        if item["kind"] == "机理" or "spec" in item:
            path = (source.parent / item["spec"]).resolve()
            if not path.is_relative_to(source.parent.resolve()):
                raise ValueError("Spec outside lesson directory")
            spec = json.loads(path.read_text(encoding="utf-8-sig"))
            images += mech(
                item.get("mechanism_title", item["title"]),
                item["steps"],
                list(panels(spec)),
                item.get("join", True),
            )
        output.parent.mkdir(exist_ok=True, parents=True)
        for j, s in enumerate(images):
            dest = output.with_name(
                output.stem
                + f"-{i}-"
                + (
                    "full"
                    if j == 0
                    else "steps" if j == len(images) - 1 else "mechanism"
                )
                + ".svg"
            )
            dest.write_text(s, encoding="utf8")
            if png:
                previews.append(preview(dest))
        lessons.append((item, images))
    page(lessons, output)
    failed = any(item["status"] == "failed" for item in previews)
    return {
        "status": "preview_failed" if failed else "ok",
        "html": str(output.resolve()),
        "png_requested": png,
        "previews": previews,
    }


def main(argv=None):
    cli = argparse.ArgumentParser(
        description="Render checked mechanisms and two-row synthesis plans."
    )
    cli.add_argument("--input", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument(
        "--png",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Generate PNG previews (default: enabled)",
    )
    args = cli.parse_args(argv)
    report = build(args.input, args.output, args.png)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
