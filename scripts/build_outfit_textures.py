#!/usr/bin/env python3
"""Extract all six first-version action poses for each outfit and compile the idle icon atlas."""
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
ACTION_NAMES = ("idle", "walk", "run", "attack", "hit", "death")
OUT = ROOT / ".tmp" / "xingchen_outfits"
FRAME_ROOT = ROOT / "exported" / "xingchen" / "outfits" / "frames"
OUT.mkdir(parents=True, exist_ok=True)
NS = "{http://www.w3.org/2000/svg}"


def render_pose(pose, destination):
    svg = ET.Element(NS + "svg", {
        "width": "356", "height": "504", "viewBox": "0 0 178 252"
    })
    ET.SubElement(svg, NS + "g", {"transform": "translate(89 139)"}).extend(
        [ET.fromstring(ET.tostring(child, encoding="unicode")) for child in pose]
    )
    svg_path = destination.with_suffix(".svg")
    ET.ElementTree(svg).write(svg_path, encoding="utf-8", xml_declaration=True)
    subprocess.run(
        ["rsvg-convert", "-w", "356", "-h", "504", "-o", str(destination), str(svg_path)],
        check=True,
    )


for name, relpath in SOURCES.items():
    source = ROOT / relpath
    root = ET.parse(source).getroot()
    outer = next(
        (node for node in root if node.tag == NS + "g"
         and node.attrib.get("transform") == "translate(0 66)"),
        None,
    )
    if outer is None:
        raise RuntimeError(f"Missing action row in {source}")

    panels = [
        node for node in outer
        if node.tag == NS + "g" and node.attrib.get("transform", "").startswith("translate(")
    ]
    if len(panels) != len(ACTION_NAMES):
        raise RuntimeError(
            f"Expected {len(ACTION_NAMES)} action panels in {source}, found {len(panels)}"
        )

    idle_pose = None
    for action, panel in zip(ACTION_NAMES, panels):
        pose = next(
            (node for node in panel if node.tag == NS + "g"
             and node.attrib.get("transform", "").startswith("translate(89 139)")),
            None,
        )
        if pose is None:
            raise RuntimeError(f"Missing {action} pose in {source}")

        frame_dir = FRAME_ROOT / name
        frame_dir.mkdir(parents=True, exist_ok=True)
        render_pose(pose, frame_dir / f"{action}.png")
        if action == "idle":
            idle_pose = pose
        print(f"Rendered {name}/{action}.png")

    # Preserve the first-version idle drawing as the inventory atlas icon.
    render_pose(idle_pose, OUT / f"{name}.png")

atlas_dir = ROOT / "images" / "outfits"
atlas_dir.mkdir(parents=True, exist_ok=True)
subprocess.run([
    "python3", str(ROOT / "scripts" / "tex_atlas_tool.py"), "pack",
    str(OUT), "xingchen_outfits", "--output", str(atlas_dir),
    "--single-mip", "--format", "argb", "--pure-python",
], check=True)
print("Compiled images/outfits/xingchen_outfits.tex and .xml")
print("Rendered six standalone action frames for each of the six outfits.")
