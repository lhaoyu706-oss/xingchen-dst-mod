#!/usr/bin/env python3
"""Export provisionally labeled semantic sprite layers from the six outfit SVGs."""
from pathlib import Path
import json
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "design/animation/outfit-shape-map.json"
MAP = json.loads(MAP_PATH.read_text())
OUTFITS = {
    "starry_divine_armor": "design/animation/xingqiong-divine-armor.svg",
    "pink_sakura_princess": "design/animation/pink-sakura-princess.svg",
    "ice_blue_dream": "design/animation/blue-starsea-dream.svg",
    "star_maiden": "design/animation/star-maid.svg",
    "star_nun": "design/animation/holy-night-nun.svg",
    "ocean_swimsuit": "design/animation/starsea-swim.svg",
}
ACTIONS = ("idle", "walk", "run", "attack", "hit", "death")
NS = "{http://www.w3.org/2000/svg}"
SHAPES = {NS + n for n in ("path", "circle", "ellipse", "rect", "polygon", "polyline", "line")}
OUT = ROOT / "exported/xingchen/outfits/layers"
MANIFEST = OUT / "layer-export-manifest.json"

def find_pose(root, action_index):
    outer = next(n for n in root if n.tag == NS + "g" and n.get("transform") == "translate(0 66)")
    panels = [n for n in outer if n.tag == NS + "g" and n.get("transform", "").startswith("translate(")]
    panel = panels[action_index]
    return next(n for n in panel if n.tag == NS + "g" and n.get("transform", "").startswith("translate(89 139)"))

records = []
for outfit, relative in OUTFITS.items():
    source_root = ET.parse(ROOT / relative).getroot()
    assignments = MAP["outfits"][outfit]
    for action_index, action in enumerate(ACTIONS):
        pose = find_pose(source_root, action_index)
        shapes = [child for child in pose if child.tag in SHAPES]
        if len(shapes) != len(assignments):
            raise SystemExit(f"{outfit}/{action}: {len(shapes)} source shapes != {len(assignments)} map entries")
        grouped = {}
        for index, shape in enumerate(shapes):
            grouped.setdefault(assignments[index], []).append(shape)
        transform = pose.get("transform")
        for layer, members in grouped.items():
            target = OUT / outfit / action / f"{layer}.svg"
            target.parent.mkdir(parents=True, exist_ok=True)
            svg = ET.Element(NS + "svg", {"width":"356","height":"504","viewBox":"0 0 178 252"})
            group = ET.SubElement(svg, NS + "g", {"transform": transform})
            for member in members:
                group.append(ET.fromstring(ET.tostring(member, encoding="unicode")))
            ET.ElementTree(svg).write(target, encoding="utf-8", xml_declaration=True)
            png = target.with_suffix(".png")
            subprocess.run(["rsvg-convert","-w","356","-h","504","-o",str(png),str(target)],check=True)
            records.append({"outfit":outfit,"action":action,"layer":layer,"source_primitive_indices":[i for i,v in enumerate(assignments) if v==layer],"svg":str(target.relative_to(ROOT)),"png":str(png.relative_to(ROOT)),"primitive_count":len(members)})
MANIFEST.parent.mkdir(parents=True,exist_ok=True)
MANIFEST.write_text(json.dumps({"schema_version":1,"status":"provisional_review_required","canvas":[356,504],"outfits":list(OUTFITS),"actions":list(ACTIONS),"layer_count":len({r["layer"] for r in records}),"exports":records},indent=2,ensure_ascii=False)+"\n")
print(f"Exported {len(records)} transparent semantic layer PNG/SVG pairs across {len(OUTFITS)} outfits and {len(ACTIONS)} actions.")
