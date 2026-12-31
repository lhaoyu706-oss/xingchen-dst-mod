# Xingchen — Six Outfit Animation Blueprints

Status: production specification / pre-art review. These are not compiled in-game animation assets.
Reference: approved six-outfit concept overview. Keep the same adult Xingchen identity (purple hair, purple eyes, star hair ornament).

## Shared animation contract

Each outfit receives its own visual build, atlas/texture set, and clothing-layer symbols. Base locomotion/action timing stays aligned with the Wilson-compatible skeleton.

Required states for every outfit:
- Idle: 8-frame loop; subtle breathing and cloth settling.
- Walk: 8-frame loop; secondary cloth motion delayed by one frame.
- Run: 8-frame loop; stronger trailing motion, then settle.
- Attack: 6-frame anticipation, strike, and recovery.
- Hit: 4-frame recoil and recovery; one response, no repeated bounce.
- Death: 8-frame fall and settle; no looping after completion.

Shared constraints:
- Chest and torso remain fully covered and opaque in every frame.
- Use restrained, plausible garment inertia; no exaggerated bounce.
- Hair, skirt/hem, ribbons, veil, apron, and cape are separate secondary-motion layers where applicable.
- Keep body proportions consistent between frames; avoid clipping and loop pops.
- Equip/unequip appearance must follow replicated equipment state, not a client-only toggle.

## 1. Starry Sky Divine Armor — black / purple

Target: lightweight black-purple celestial armor, black thigh-high stockings, violet star accents, compact shoulder/waist armor and short back cape. Fully covered armor bodice.
- Idle: cape tip drifts; violet inlays pulse once per loop; plates stay rigid.
- Walk: cape trails hip rotation by one frame; waist tabs swing alternately.
- Run: cape streams backward; shoulder accents remain fixed.
- Attack: torso turns first, cape follows through, then returns.
- Hit: brief armor recoil and one cape-lag response.
- Death: cape drops and settles; star inlays fade.
- Layers: armor torso, shoulder accents, waist tabs, cape, star glow.

## 2. Pink Sakura Star Princess — pink

Target: sakura-pink and white, white thigh-high stockings, bow and cherry-blossom accessories; airy but fully covered.
- Idle: bow tails and skirt hem move softly; optional sparse petal FX.
- Walk: skirt hem alternates with stride; bow tails lag one frame.
- Run: skirt and ribbons stream backward without exposing the body.
- Attack: ribbon arc follows the action; petals are a brief accent only.
- Hit: skirt and bow react once, then settle.
- Death: skirt and ribbons settle; petals fade.
- Layers: bodice, skirt, bow, hair ornament, ribbon tails, petal FX.

## 3. Star Ocean Dream — ice blue

Target: ice-blue and white, white thigh-high stockings, crystalline star ornaments and flowing water-like ribbons. Full torso coverage.
- Idle: blue highlights travel slowly across trim; ribbons make a low-amplitude wave.
- Walk: ribbon wave follows hip motion with one-frame delay.
- Run: ribbons stream behind; crystals stay attached.
- Attack: short crescent ribbon sweep follows the attack, then retracts.
- Hit: ribbons recoil once and damp quickly.
- Death: ribbons lose lift and settle; highlights fade.
- Layers: bodice, skirt/hem, crystal ornaments, ribbons, blue glow FX.

## 4. Xingchen Maid Outfit

Target: dark maid dress, clean white apron, white collar/cuffs, purple star details; preserve purple hair and eyes.
- Idle: apron edge and small bow settle.
- Walk: apron swings opposite the leading leg; skirt follows stride.
- Run: apron and skirt trail backward while staying behind the legs.
- Attack: apron reacts to torso rotation without obscuring hands.
- Hit: apron and skirt make one short recoil.
- Death: apron and skirt settle after the fall.
- Layers: dress, apron, collar/cuffs, headband, waist bow, skirt hem.

## 5. Holy Night Nun Outfit

Target: conservative black-and-white full-length habit, white veil, purple belt and star brooch, purple thigh-high stockings where visible. Modest, fully covered silhouette.
- Idle: veil edge drifts; brooch remains fixed.
- Walk: veil and robe hem trail one frame; robe remains closed.
- Run: veil streams behind; robe hem follows without opening.
- Attack: robe and veil react to the turn; ornament remains stable.
- Hit: veil makes one small delayed recoil and settles.
- Death: veil and robe settle softly without clipping.
- Layers: habit/robe, veil, belt, brooch, sleeve cuffs, hem.

## 6. Star Ocean Summer Swimsuit

Target: tasteful, secure, full-coverage game-friendly swimwear with star accents and matching light accessories; non-explicit and general-audience.
- Idle: hair and small accessory move in a light breeze; garment remains stable.
- Walk: hair and accessory follow stride; no garment displacement.
- Run: hair trails backward; accessories remain attached.
- Attack: hair follows torso turn; no extra body bounce.
- Hit: one brief hair/accessory recoil and settle.
- Death: hair and accessories settle with the pose.
- Layers: swimsuit top, bottoms, star trim, optional light wrap/accessory, hair ornament.

## Asset implementation checklist

For each outfit: create a unique animation build and atlas/texture set; define named clothing-layer symbols; register assets; use the correct build in the prefab; override only required player symbols on equip; restore original symbols on unequip. Validate all six states and required facings, dedicated-server behavior, and client replication.

Do not mark an outfit complete until custom art/build files exist, the animation compiles in CI, and the outfit has been checked in-game. A successful package workflow alone does not prove in-game visual correctness.
