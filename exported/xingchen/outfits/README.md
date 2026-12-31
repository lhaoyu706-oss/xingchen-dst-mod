# Xingchen six outfit action-pose exports

The six first-version outfit concepts each provide six separately exported, transparent PNG key poses and matching editable SVG crops.

| Outfit | Export folder | Key poses |
|---|---|---|
| Starry Divine Armor | `frames/starry_divine_armor/` | idle, walk, run, attack, hit, death |
| Pink Sakura Princess | `frames/pink_sakura_princess/` | idle, walk, run, attack, hit, death |
| Ice Blue Dream | `frames/ice_blue_dream/` | idle, walk, run, attack, hit, death |
| Star Maiden | `frames/star_maiden/` | idle, walk, run, attack, hit, death |
| Star Nun | `frames/star_nun/` | idle, walk, run, attack, hit, death |
| Ocean Swimsuit | `frames/ocean_swimsuit/` | idle, walk, run, attack, hit, death |

## Build outputs

- 36 PNG key-pose exports (six outfits × six actions).
- 36 SVG crops retained for editing.
- Six idle-pose inventory icons packed into `images/outfits/xingchen_outfits.tex` and `.xml`.
- Six generated SCML projects in `builds/`, each mapping the six authored poses to idle, walk, run, attack, hit, and death animation names.
- CI compiles those projects into six standalone Klei animation archives under `anim/` and checks each archive contains `anim.bin` and `build.bin`.

The GitHub Actions packaging workflow publishes the generated frame files and includes them in the downloadable mod archive.

## Important integration status

These are six static action key poses per outfit, extracted from the first-version six-panel SVG design sheets. Each outfit now has a standalone SCML project and compiled Klei archive, but each action currently contains one authored pose rather than continuous frame-by-frame animation. The source poses are full-body compositions, so the archives are not yet safe to use as `swap_body` symbols: doing so could duplicate the character's head, arms, and legs. The current outfit equipment prefabs therefore still use the vanilla `armor_wood` body override. The existing `xingchen.scml` remains the shared base-character animation project.

Next implementation work: separate outfit sprite layers (body garment, sleeves, skirt/cape, legwear, headwear), replace the one-pose timelines with continuous frames, connect equip/unequip to compatible character symbols, and test on a DST client and dedicated server. A successful CI compile is not a substitute for in-game visual and multiplayer testing.
