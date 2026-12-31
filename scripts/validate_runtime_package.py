#!/usr/bin/env python3
"""Static runtime-package checks for the Xingchen DST mod."""
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def require(condition, message):
    if not condition:
        raise SystemExit(f"ERROR: {message}")

modmain = (ROOT / "modmain.lua").read_text(encoding="utf-8")
prefab_source = (ROOT / "scripts/prefabs/xingchen.lua").read_text(encoding="utf-8")
modinfo = (ROOT / "modinfo.lua").read_text(encoding="utf-8")

match = re.search(r"PrefabFiles\s*=\s*\{([^}]+)\}", modmain, re.S)
require(match is not None, "PrefabFiles table missing from modmain.lua")
prefabs = re.findall(r'"([a-zA-Z0-9_]+)"', match.group(1))
for name in prefabs:
    require((ROOT / "scripts" / "prefabs" / f"{name}.lua").is_file(),
            f"PrefabFiles references missing scripts/prefabs/{name}.lua")

lua_sources = [ROOT / "modmain.lua", *ROOT.glob("scripts/**/*.lua")]
for source in lua_sources:
    data = source.read_text(encoding="utf-8")
    for component in re.findall(r'AddComponent\(["\'](xingchen_[a-zA-Z0-9_]+)["\']\)', data):
        require((ROOT / "scripts/components" / f"{component}.lua").is_file(),
                f"Missing custom component {component}")

require('AddModCharacter("xingchen", "FEMALE")' in modmain,
        "Xingchen character registration missing")
require('inst.AnimState:SetBuild("wilson")' in prefab_source,
        "Safe Wilson fallback build is not enabled")
for path in (
    "anim/xingchen.zip",
    "images/avatars/avatar_xingchen.xml",
    "images/avatars/avatar_xingchen.tex",
    "images/selectscreen_portraits/xingchen.xml",
    "images/selectscreen_portraits/xingchen.tex",
    "images/selectscreen_portraits/xingchen_silho.xml",
    "images/selectscreen_portraits/xingchen_silho.tex",
    "images/saveslot_portraits/xingchen.xml",
    "images/saveslot_portraits/xingchen.tex",
    "images/map_icons/xingchen.xml",
    "images/map_icons/xingchen.tex",
    "images/outfits/xingchen_outfits.xml",
    "images/outfits/xingchen_outfits.tex",
):
    require((ROOT / path).is_file(), f"Missing runtime asset: {path}")

with zipfile.ZipFile(ROOT / "anim/xingchen.zip") as archive:
    names = set(archive.namelist())
    require("anim.bin" in names and "build.bin" in names,
            "Character Klei animation archive is incomplete")
    require(any(re.fullmatch(r"atlas-\d+\.tex", name) for name in names),
            "Character Klei animation archive has no atlas texture")

outfit_source = (ROOT / "scripts/prefabs/xingchen_outfits.lua").read_text(encoding="utf-8")
for prefab in (
    "xingchen_pink_outfit", "xingchen_blue_outfit", "xingchen_maid_outfit",
    "xingchen_nun_outfit", "xingchen_swim_outfit",
):
    require(prefab in outfit_source, f"Missing outfit prefab {prefab}")
    require(prefab in modmain, f"Missing recipe/registration reference for {prefab}")

require("api_version = 10" in modinfo, "Unexpected DST mod API version")
print(f"Runtime validation passed: {len(prefabs)} prefabs, 2 custom components, 6 outfit prefabs.")
