#!/usr/bin/env python3
"""Create a labeled contact sheet of individual idle-pose SVG primitives."""
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "starry_divine_armor": "design/animation/xingqiong-divine-armor.svg",
    "pink_sakura_princess": "design/animation/pink-sakura-princess.svg",
    "ice_blue_dream": "design/animation/blue-starsea-dream.svg",
    "star_maiden": "design/animation/star-maid.svg",
    "star_nun": "design/animation/holy-night-nun.svg",
    "ocean_swimsuit": "design/animation/starsea-swim.svg",
}
NS = "{http://www.w3.org/2000/svg}"
SHAPES = {NS + name for name in ("path", "circle", "ellipse", "rect", "polygon", "polyline", "line")}
CELL_W, CELL_H, LABEL_H = 112, 158, 22
OUT = ROOT / "exported" / "xingchen" / "outfits" / "primitive-atlas.png"
rows = []

with tempfile.TemporaryDirectory() as temporary:
    temp = Path(temporary)
    for outfit, relative in SOURCES.items():
        root = ET.parse(ROOT / relative).getroot()
        outer = next(node for node in root if node.tag == NS + "g" and node.get("transform") == "translate(0 66)")
        panel = next(node for node in outer if node.tag == NS + "g" and node.get("transform", "").startswith("translate("))
        pose = next(node for node in panel if node.tag == NS + "g" and node.get("transform", "").startswith("translate(89 139)"))
        shapes = [child for child in pose if child.tag in SHAPES]
        tiles = []
        for index, shape in enumerate(shapes):
            svg = ET.Element(NS + "svg", {"width": "356", "height": "504", "viewBox": "0 0 178 252"})
            group = ET.SubElement(svg, NS + "g", {"transform": "translate(89 139)"})
            group.append(ET.fromstring(ET.tostring(shape, encoding="unicode")))
            source = temp / f"{outfit}-{index}.svg"
            raster = temp / f"{outfit}-{index}.png"
            ET.ElementTree(svg).write(source, encoding="utf-8", xml_declaration=True)
            subprocess.run(["rsvg-convert", "-w", "100", "-h", "136", "-o", str(raster), str(source)], check=True)
            image = Image.open(raster).convert("RGBA")
            tile = Image.new("RGBA", (CELL_W, CELL_H), (34, 34, 42, 255))
            tile.alpha_composite(image, ((CELL_W - 100) // 2, 0))
            draw = ImageDraw.Draw(tile)
            draw.text((6, 138), f"{index:02d}  {shape.tag.removeprefix(NS)}", fill=(255, 255, 255, 255))
            tiles.append(tile)
        rows.append((outfit, tiles))

columns = max(len(tiles) for _, tiles in rows)
label_w = 190
sheet = Image.new("RGB", (label_w + columns * CELL_W, len(rows) * CELL_H), (24, 24, 30))
draw = ImageDraw.Draw(sheet)
for row_index, (name, tiles) in enumerate(rows):
    y = row_index * CELL_H
    draw.text((8, y + 8), name.replace("_", " "), fill=(255, 255, 255))
    for column, tile in enumerate(tiles):
        sheet.paste(tile.convert("RGB"), (label_w + column * CELL_W, y))
OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT, optimize=True)
print(f"Wrote {OUT.relative_to(ROOT)} ({sheet.width}x{sheet.height})")
