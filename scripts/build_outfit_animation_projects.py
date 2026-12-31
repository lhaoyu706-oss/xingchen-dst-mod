#!/usr/bin/env python3
"""Generate one native SCML animation project per first-version outfit.

Each action is currently represented by its authored key pose. These archives
are standalone preview/build assets; they are not yet wired into player
swap_body overrides because the source drawings are full-body compositions.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FRAME_ROOT = ROOT / "exported" / "xingchen" / "outfits" / "frames"
BUILD_ROOT = ROOT / "exported" / "xingchen" / "outfits" / "builds"
OUTFITS = (
    "starry_divine_armor", "pink_sakura_princess", "ice_blue_dream",
    "star_maiden", "star_nun", "ocean_swimsuit",
)
ACTIONS = ("idle", "walk", "run", "attack", "hit", "death")
ANIMATION_NAMES = {
    "idle": "idle_loop",
    "walk": "walk_loop",
    "run": "run_loop",
    "attack": "attack",
    "hit": "hit",
    "death": "death",
}
NS = "http://www.w3.org/2001/XMLSchema-instance"


def make_project(outfit: str) -> None:
    root = ET.Element("spriter_data", {
        "scml_version": "1.0",
        "generator": "XingchenOutfitPosePipeline",
        "generator_version": "1.0",
    })
    folder = ET.SubElement(root, "folder", {"id": "0", "name": "outfit_pose"})
    for index, action in enumerate(ACTIONS):
        path = f"../frames/{outfit}/{action}.png"
        if not (BUILD_ROOT / path).resolve().is_file():
            raise FileNotFoundError(path)
        ET.SubElement(folder, "file", {
            "id": str(index), "name": path,
            "width": "356", "height": "504",
            "pivot_x": "0.5", "pivot_y": "0.08",
        })
    entity = ET.SubElement(root, "entity", {"id": "0", "name": outfit})
    for index, action in enumerate(ACTIONS):
        looping = "true" if action in ("idle", "walk", "run") else "false"
        animation = ET.SubElement(entity, "animation", {
            "id": str(index), "name": ANIMATION_NAMES[action],
            "length": "1000", "interval": "100", "looping": looping,
        })
        mainline = ET.SubElement(animation, "mainline")
        key = ET.SubElement(mainline, "key", {"id": "0", "time": "0"})
        ET.SubElement(key, "object_ref", {
            "id": "0", "timeline": "0", "key": "0", "z_index": "0",
        })
        timeline = ET.SubElement(animation, "timeline", {
            "id": "0", "name": "outfit_pose", "object_type": "sprite",
        })
        tkey = ET.SubElement(timeline, "key", {
            "id": "0", "time": "0", "spin": "0",
        })
        ET.SubElement(tkey, "object", {
            "folder": "0", "file": str(index),
            "x": "0", "y": "0", "angle": "0",
            "scale_x": "1", "scale_y": "1",
        })
    destination = BUILD_ROOT / f"{outfit}.scml"
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)
    print(f"Generated {destination.relative_to(ROOT)}")


for outfit_name in OUTFITS:
    make_project(outfit_name)
