"""Render a linear synthesis as an inline PNG. The caller supplies each structure and condition."""

import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D


def structure_image(smiles, index):
    options = Chem.SmilesParserParams()
    options.parseName = False
    if not isinstance(smiles, str) or not smiles.strip():
        raise ValueError(f'Structure {index} needs a SMILES string')
    mol = Chem.MolFromSmiles(smiles, options)
    if mol is None or not mol.GetNumAtoms():
        raise ValueError(f'Invalid SMILES at structure {index}')
    for atom in mol.GetAtoms():
        atom.SetAtomMapNum(0)
    Chem.AssignStereochemistry(mol, cleanIt=True, force=True)
    rdDepictor.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(456, 340)
    style = drawer.drawOptions()
    style.useBWAtomPalette()
    style.bondLineWidth = 3
    style.fixedBondLength = 47
    style.maxFontSize = 34
    style.explicitMethyl = mol.GetNumHeavyAtoms() <= 4
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol)
    drawer.FinishDrawing()
    image = Image.open(BytesIO(drawer.GetDrawingText())).convert('RGB')
    bounds = ImageChops.difference(image, Image.new('RGB', image.size, 'white')).getbbox()
    if not bounds:
        raise ValueError(f'Empty depiction at structure {index}')
    return image.crop(bounds)


def product_image(main, byproducts, step):
    """Append the explicitly requested coproducts for this arrow only."""
    if not isinstance(byproducts, list):
        raise ValueError(f'byproducts at step {step} must be an array of SMILES strings')
    if not byproducts:
        return main
    parts = [main] + [structure_image(s, f'{step} byproduct {i}')
                      for i, s in enumerate(byproducts, 1)]
    gap = 68
    width = sum(part.width for part in parts) + gap * len(byproducts)
    height = max(32, *(part.height for part in parts))
    image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(image)
    x, y = 0, height // 2
    for i, part in enumerate(parts):
        if i:
            cx = x + gap // 2
            draw.line((cx - 10, y, cx + 10, y), fill='black', width=3)
            draw.line((cx, y - 10, cx, y + 10), fill='black', width=3)
            x += gap
        image.paste(part, (x, y - part.height // 2))
        x += part.width
    return image


def condition_fonts(extra_font):
    fonts = [ImageFont.truetype(str(extra_font), 26)] if extra_font else []
    for name in ('segoeui.ttf', 'DejaVuSans.ttf', '/System/Library/Fonts/Helvetica.ttc',
                 'msyh.ttc', '/System/Library/Fonts/PingFang.ttc',
                 '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):
        try:
            fonts.append(ImageFont.truetype(name, 26))
        except OSError:
            continue
    if not fonts:
        raise ValueError('No suitable font found. Supply --font path/to/font.ttf')
    return fonts


def condition_image(condition, fonts):
    if not isinstance(condition, str) or not condition.strip():
        raise ValueError('Each arrow needs a nonempty condition string')
    lines = condition.strip().splitlines()
    if len(lines) > 3 or any(not line.strip() or len(line) > 60 for line in lines):
        raise ValueError('Use one to three short condition lines per arrow')
    # Match fonts per glyph so Chinese text can coexist with chemical subscripts.
    runs = []
    for line in lines:
        row = []
        for char in line.strip():
            for font in fonts:
                if bytes(font.getmask(char)) != bytes(font.getmask('\uffff')):
                    break
            else:
                raise ValueError(f'No glyph for U+{ord(char):04X}. Supply --font or revise the label.')
            if row and row[-1][0] is font:
                row[-1][1] += char
            else:
                row.append([font, char])
        runs.append((row, sum(font.getlength(text) for font, text in row)))
    width = max(148, round(max(length for _, length in runs)) + 28)
    if width > 450:
        raise ValueError('Split long conditions with a newline or move details into the explanation')
    # Align the arrow 46 pixels below the top, between the first and second lines.
    height = 46 + 38 * (len(lines) - 1) + 8
    image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(image)
    for i, (row, length) in enumerate(runs):
        x = (width - length) / 2
        for font, text in row:
            baseline = 29 if i == 0 else 81 + (i - 1) * 38
            draw.text((x, baseline), text, fill='#087862', font=font, anchor='ls')
            x += font.getlength(text)
    return image


def render_route(data, per_row=2, font=None):
    if per_row not in (1, 2):
        raise ValueError('Use one or two steps per row')
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object with structures and conditions')
    structures, conditions = data.get('structures'), data.get('conditions')
    if not isinstance(structures, list) or not 2 <= len(structures) <= 21:
        raise ValueError('Supply 2 to 21 structures in forward order')
    if not isinstance(conditions, list) or len(conditions) != len(structures) - 1:
        raise ValueError('Supply exactly one condition per step')
    byproducts = data.get('byproducts', [[] for _ in conditions])
    if not isinstance(byproducts, list) or len(byproducts) != len(conditions):
        raise ValueError('Supply exactly one byproducts array per step, using [] for none')
    molecules = [structure_image(s, i) for i, s in enumerate(structures, 1)]
    products = [product_image(molecules[i], extra, i)
                for i, extra in enumerate(byproducts, 1)]
    fonts = condition_fonts(font)
    labels = [condition_image(c, fonts) for c in conditions]
    rows = []
    start = 0
    while start < len(labels):
        width = molecules[start].width
        end = start
        while end < min(start + per_row, len(labels)):
            step_width = labels[end].width + 64 + products[end].width
            if end > start and width + step_width > 1480:
                break
            width += step_width
            end += 1
            # Start the next row with only the main product, never a coproduct.
            if byproducts[end - 1]:
                break
        half_height = max(m.height for m in [molecules[start], *products[start:end]]) // 2 + 1
        below = max(half_height, max(label.height - 46 for label in labels[start:end]))
        rows.append((start, end, width, max(half_height, 50), below))
        start = end

    size = (max(row[2] for row in rows) + 64,
            sum(above + below + 60 for _, _, _, above, below in rows))
    image = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(image)
    top = 30
    for start, end, width, above, below in rows:
        x, y = (image.width - width) // 2, top + above
        for index in range(start, end + 1):
            molecule = molecules[index] if index == start else products[index - 1]
            image.paste(molecule, (x, y - molecule.height // 2))
            if index == end:
                break
            x += molecule.width + 32
            label = labels[index]
            image.paste(label, (x, y - 46))
            tip = x + label.width
            draw.line((x, y, tip - 9, y), fill='black', width=3)
            draw.polygon([(tip, y), (tip - 19, y - 7), (tip - 19, y + 7)], fill='black')
            x = tip + 32
        top = y + below + 60
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='PNG filename or prefix')
    parser.add_argument('--per-row', type=int, choices=(1, 2), default=2)
    parser.add_argument('--font', type=Path, help='Optional font file for condition labels')
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding='utf-8-sig'))
        image = render_route(data, args.per_row, args.font)
        output = args.output if args.output.suffix.lower() == '.png' else Path(str(args.output) + '.png')
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({'png': str(output.resolve()), 'steps': len(data['conditions']),
                      'scope': 'Structure depiction only. Check reaction feasibility separately.'}))


if __name__ == '__main__':
    main()
