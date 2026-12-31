#!/usr/bin/env python3
"""Generate the standard DST character-select and save-slot portrait atlases."""
from pathlib import Path
from PIL import Image, ImageOps
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "exported/xingchen/portrait.png"
if not SOURCE.is_file():
    raise SystemExit(f"Missing rasterized portrait source: {SOURCE}")

portrait = Image.open(SOURCE).convert("RGBA")
portrait = ImageOps.fit(portrait, (256, 256), method=Image.Resampling.LANCZOS)

def write_atlas(folder: str, atlas_name: str, sprite_name: str, image: Image.Image):
    source_dir = ROOT / ".tmp" / "character_portraits" / atlas_name
    source_dir.mkdir(parents=True, exist_ok=True)
    image.save(source_dir / f"{sprite_name}.png")
    subprocess.run([
        "python3", str(ROOT / "scripts/tex_atlas_tool.py"), "pack",
        str(source_dir), atlas_name, "--output", str(ROOT / folder),
        "--single-mip", "--format", "argb", "--pure-python",
    ], check=True)

write_atlas("images/selectscreen_portraits", "xingchen", "xingchen", portrait)
alpha = portrait.getchannel("A")
silhouette = Image.new("RGBA", portrait.size, (20, 16, 34, 255))
silhouette.putalpha(alpha)
write_atlas("images/selectscreen_portraits", "xingchen_silho", "xingchen_silho", silhouette)
write_atlas("images/saveslot_portraits", "xingchen", "xingchen", portrait.resize((128, 128), Image.Resampling.LANCZOS))
print("Generated xingchen select-screen, silhouette, and save-slot portrait atlases.")
