"""Build two-row synthesis route diagrams."""

from html import escape
from functools import lru_cache
from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D as rd

H = 332
TEAL = "#087862"


@lru_cache(None)
def molecule(sm, small):
    m = Chem.MolFromSmiles(sm)
    if not m:
        raise ValueError(sm)
    if small:
        # Condense ethyl esters only, leaving both reacting alpha carbons visible.
        for match in m.GetSubstructMatches(Chem.MolFromSmarts("[C](=O)O[CH2][CH3]")):
            m.GetAtomWithIdx(match[3]).SetProp("atomLabel", "Et")
        rw = Chem.RWMol(m)
        for n in sorted(
            [
                match[4]
                for match in m.GetSubstructMatches(
                    Chem.MolFromSmarts("[C](=O)O[CH2][CH3]")
                )
            ],
            reverse=True,
        ):
            rw.RemoveAtom(n)
        m = rw.GetMol()
        Chem.SanitizeMol(m)
    drawer = rd.MolDraw2DSVG(-1, -1)
    o = drawer.drawOptions()
    o.useBWAtomPalette()
    o.clearBackground = False
    o.scalingFactor = 15 if small else 20
    o.bondLineWidth = 1.4
    o.padding = 0.045
    o.fixedFontSize = 14 if small else 16
    if sm == "CCBr":
        o.explicitMethyl = True
    if sm == "O=Cc1ccccc1":
        m = Chem.AddHs(m, onlyOnAtoms=[1])
    drawer.DrawMolecule(m)
    drawer.FinishDrawing()
    return (
        drawer.Width(),
        drawer.Height(),
        drawer.GetDrawingText().split("<!-- END OF HEADER -->")[1].split("</svg>")[0],
    )


def label(x, y, t, size=13, color=TEAL, bold=500, anchor="middle"):
    return f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-family="Arial, sans-serif" font-weight="{bold}" font-size="{size}" fill="{color}">{escape(t)}</text>'


def row(sm, notes, retro, W):
    if len(sm) != len(notes) + 1 or not notes:
        raise ValueError("One annotation per arrow required")
    y = 86 if retro else 224
    many = len(sm) > 3
    mols = [molecule(s, many) for s in sm]
    maxw = W - 36 - len(notes) * (71 if many else 120)
    scale = min(1, maxw / sum(m[0] for m in mols), 91 / max(m[1] for m in mols))
    free = W - 36 - sum(m[0] for m in mols) * scale
    gap = free / len(notes)
    x = 18 + (free - gap * len(notes)) / 2
    markup = label(
        18,
        y - 62,
        "Retrosynthesis" if retro else "Forward synthesis",
        16,
        "#111",
        600,
        "start",
    )
    for j, (w, h, body) in enumerate(mols):
        markup += f'<g transform="translate({x:.2f},{y-h*scale/2:.2f}) scale({scale:.5f})">{body}</g>'
        x += w * scale
        if j >= len(notes):
            break
        a = x + 10
        b = x + gap - 10
        c = (a + b) / 2
        if retro:
            markup += f'<path d="M {a},{y-2.6} H {b-12} v -4.8 L {b},{y} l -12,7.4 v -4.8 H {a}" stroke="black" fill="white" stroke-width="1.35"/>'
            markup += label(c, y + 26, notes[j], 13)
        else:
            markup += f'<line x1="{a}" x2="{b-8}" y1="{y}" y2="{y}" stroke="black" stroke-width="1.4"/><path d="M {b-11},{y-3.8} L {b},{y} l -11,3.8 Z" fill="black"/>'
            lines = notes[j].splitlines()
            markup += label(c, y - 12, lines[0], 12.5 if many else 14)
            if len(lines) > 1:
                markup += label(c, y + 21, lines[1], 13)
            markup += label(c, 286, f"Step {j+1}", 12, "#333")
        x += gap
    if x > W - 17.98:
        raise ValueError("Route exceeds canvas")
    return markup


def render(title, structures, conditions, retro, hints):
    """Indices in retro run from the target back to the starting material."""
    if (
        not retro
        or retro[0] != len(structures) - 1
        or retro[-1] != 0
        or any(k < 0 or k >= len(structures) for k in retro)
    ):
        raise ValueError("Check retrosynthesis indices")

    def width(mols, notes):
        if not notes or any(
            not note.strip() or len(note.splitlines()) > 2 for note in notes
        ):
            raise ValueError("Use one or two short lines per arrow")
        length = max(
            sum(1 if ord(c) < 128 else 1.6 for c in line)
            for note in notes
            for line in note.splitlines()
        )
        return (
            sum(min(145, molecule(sm, len(mols) > 3)[0]) for sm in mols)
            + len(notes) * max(92, 36 + length * 8)
            + 40
        )

    backward = [structures[k] for k in retro]
    W = max(
        770, width(structures, conditions), width(backward, hints), len(title) * 10 + 36
    )
    if any("\n" in h for h in hints):
        raise ValueError("One line per disconnection")
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="white"/>'
    svg += (
        label(18, 23, title, 15, "#111", 400, "start")
        + '<g transform="translate(0,31)">'
    )
    return (
        svg
        + row(backward, hints, True, W)
        + row(structures, conditions, False, W)
        + "</g></svg>"
    )
