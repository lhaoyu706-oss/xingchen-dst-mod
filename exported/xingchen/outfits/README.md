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

## Source-shape audit (2026-12-31)

A structural audit of the six source SVGs confirmed that all six contain six pose groups, but their artwork is authored as ordered individual SVG primitives rather than named, reusable clothing-part groups. The first pose has 14 primitives in Pink Sakura Princess, Ice Blue Dream, Star Maiden, and Ocean Swimsuit; Starry Divine Armor and Star Nun have 15 because they include an additional cape/back-drape shape. The extra primitive shifts subsequent indices, so a single hard-coded primitive-index map would mislabel parts across outfits. The artwork also does not expose stable semantic IDs for garment, sleeve, skirt, stocking, veil, or hair pieces.

This audit deliberately does not auto-split or publish guessed layers. The next safe step is to author explicit semantic groups and stable IDs in the source SVGs, preserving the six approved outfit silhouettes and pose alignment, then export those groups as independent transparent sprites. Only after those layers exist should the SCML timelines and prefab symbol overrides be wired to them.

## Important integration status

These are six static action key poses per outfit, extracted from the first-version six-panel SVG design sheets. Each outfit now has a standalone SCML project and compiled Klei archive, but each action currently contains one authored pose rather than continuous frame-by-frame animation. The source poses are full-body compositions, so the archives are not yet safe to use as `swap_body` symbols: doing so could duplicate the character's head, arms, and legs. The current outfit equipment prefabs therefore still use the vanilla `armor_wood` body override. The existing `xingchen.scml` remains the shared base-character animation project.

Next implementation work: separate outfit sprite layers (body garment, sleeves, skirt/cape, legwear, headwear), replace the one-pose timelines with continuous frames, connect equip/unequip to compatible character symbols, and test on a DST client and dedicated server. A successful CI compile is not a substitute for in-game visual and multiplayer testing.

## Primitive inspection atlas

The build also creates `primitive-atlas.png`, a six-row contact sheet showing each first-pose SVG primitive in isolation with its source index and shape type. This is an inspection aid, not a semantic layer map: indices are local to each outfit and must not be treated as universal garment-part identifiers. The atlas is used to review source geometry before assigning stable IDs to garment, sleeve, skirt/cape, legwear, headwear, hair, and accessory layers. The generated `source-primitive-inventory.json` records the corresponding primitive attributes and action/pose context.
## Semantic sprite-layer contract

`design/animation/outfit-layer-contract.json` now defines stable layer IDs, back-to-front draw order, required exports, six action names, and the integration gate for all six outfits. This is an authoring contract only: the current SVG artwork is still composed of unnamed primitives, so no independent garment layers are claimed yet. The next art pass must assign every source shape to a semantic group while preserving each approved silhouette and pose alignment. Prefab `swap_body` overrides remain on the safe vanilla placeholder until the exported layers and symbol map pass the integration gate.
