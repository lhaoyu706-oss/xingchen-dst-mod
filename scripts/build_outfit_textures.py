#!/usr/bin/env python3
"""Extract the first-version idle costume drawings and compile a Klei TEX/XML atlas."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "starry_divine_armor": "design/animation/xingqiong-divine-armor.svg",
    "pink_sakura_princess": "design/animation/pink-sakura-princess.svg",
    "ice_blue_dream": "design/animation/blue-starsea-dream.svg",
    "star_maiden": "design/animation/star-maid.svg",
    "star_nun": "design/animation/holy-night-nun.svg",
    "ocean_swimsuit": "design/animation/starsea-swim.svg",
}
OUT = ROOT / ".tmp" / "xingchen_outfits"
OUT.mkdir(parents=True, exist_ok=True)
NS = "{http://www.w3.org/2000/svg}"

for name, relpath in SOURCES.items():
    source = ROOT / relpath
    tree = ET.parse(source)
    root = tree.getroot()
    outer = next((n for n in root if n.tag == NS + "g" and n.attrib.get("transform") == "translate(0 66)"), None)
    if outer is None:
        raise RuntimeError(f"Missing animation panel in {source}")
    panel = next((n for n in outer if n.tag == NS + "g" and n.attrib.get("transform") == "translate(24 0)"), None)
    if panel is None:
        raise RuntimeError(f"Missing idle panel in {source}")
    pose = next((n for n in panel if n.tag == NS + "g" and n.attrib.get("transform", "").startswith("translate(89 139)")), None)
    if pose is None:
        raise RuntimeError(f"Missing idle pose in {source}")
    svg = ET.Element(NS + "svg", {"width":"356", "height":"504", "viewBox":"0 0 178 252"})
    ET.SubElement(svg, NS + "g", {"transform":"translate(89 139)"}).extend(list(pose))
    # Preserve the first-version vector shapes and render with transparent background.
    svg_path = OUT / f"{name}.svg"
    ET.ElementTree(svg).write(svg_path, encoding="utf-8", xml_declaration=True)
    png_path = OUT / f"{name}.png"
    subprocess.run(["rsvg-convert", "-w", "356", "-h", "504", "-o", str(png_path), str(svg_path)], check=True)
    print(f"Rendered {png_path.relative_to(ROOT)}")

atlas_dir = ROOT / "images" / "outfits"
atlas_dir.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "python3", str(ROOT / "scripts" / "tex_atlas_tool.py"), "pack",
    str(OUT), "xingchen_outfits", "--output", str(atlas_dir),
    "--single-mip", "--format", "argb", "--pure-python",
], check=True)
print("Compiled images/outfits/xingchen_outfits.tex and .xml")
