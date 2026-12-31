#!/usr/bin/env python3
"""Inventory SVG primitives in the six first-version outfit pose drawings.

This is an audit/export step, not an automatic clothing splitter: the source
artwork has no semantic IDs, so guessing part names would be unsafe.
"""
from pathlib import Path
import json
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
ACTIONS = ("idle", "walk", "run", "attack", "hit", "death")
NS = "{http://www.w3.org/2000/svg}"
SHAPES = {NS + name for name in ("path", "circle", "ellipse", "rect", "polygon", "polyline", "line")}
output = {"format_version": 1, "purpose": "source primitive inventory; indices are not semantic part IDs", "outfits": {}}

for outfit, relative in SOURCES.items():
    root = ET.parse(ROOT / relative).getroot()
    outer = next((node for node in root if node.tag == NS + "g" and node.get("transform") == "translate(0 66)"), None)
    if outer is None:
        raise RuntimeError(f"Missing action row in {relative}")
    panels = [node for node in outer if node.tag == NS + "g" and node.get("transform", "").startswith("translate(")]
    if len(panels) != len(ACTIONS):
        raise RuntimeError(f"{relative}: expected six panels, got {len(panels)}")
    entries = []
    for action, panel in zip(ACTIONS, panels):
        pose = next((node for node in panel if node.tag == NS + "g" and node.get("transform", "").startswith("translate(89 139)")), None)
        if pose is None:
            raise RuntimeError(f"{relative}: missing {action} pose")
        shapes = []
        for index, element in enumerate(child for child in pose if child.tag in SHAPES):
            shapes.append({
                "primitive_index": index,
                "element": element.tag.removeprefix(NS),
                "attributes": dict(sorted(element.attrib.items())),
            })
        if len(shapes) not in (14, 15):
            raise RuntimeError(f"{relative}/{action}: unexpected primitive count {len(shapes)}")
        entries.append({"action": action, "pose_transform": pose.get("transform", ""), "primitive_count": len(shapes), "primitives": shapes})
    output["outfits"][outfit] = {"source": relative, "poses": entries}

destination = ROOT / "exported" / "xingchen" / "outfits" / "source-primitive-inventory.json"
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {destination.relative_to(ROOT)}: six outfits, 36 poses")
