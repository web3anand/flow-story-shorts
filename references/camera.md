# Camera: size, angle, lens, move

Every shot line is tagged `[size | angle | lens]` and has a `MOVE:`. The linter reads the tag.

## Shot sizes
EWS extreme wide (place and scale) · WS wide (whole figure and surroundings) · MS medium (waist up) ·
MCU medium close (chest up) · CU close (face) · ECU extreme close (eye, hand detail, small object) ·
OTS over the shoulder (relationship, who watches what) · insert (an object that carries the story).
Mix at least three sizes in every clip. Wide to establish, close to feel, insert to prove.

## Angles and what they say
| Angle | Effect |
|---|---|
| eye level | neutral, honest, intimate |
| low angle | power, threat, awe, architecture looming |
| high angle | vulnerability, smallness, surveillance |
| top down | fate, a map, objects laid out, helplessness |
| ground level / worm's eye | unease, scale, feet and thresholds |
| dutch angle | something is wrong (use rarely, one shot per clip at most) |
| three-quarter / profile | character study, a face thinking |
| POV | the viewer is the character; use for discoveries |
| over the shoulder | connection, threat from behind, looking into the dark |
Use at least three different angles in every clip. Never two consecutive shots with the same size AND angle.

## Lenses
| Lens | Use |
|---|---|
| 20 to 24 mm | scale, distortion, tension, tight spaces feel huge, big exteriors |
| 28 to 35 mm | natural storytelling, walking and talking, most mid shots |
| 50 mm | neutral, portraits without distortion |
| 85 to 100 mm | intimacy, compression, shallow focus, eyes and small objects |
State the focal length in mm and the depth of field word (shallow, deep) in the look lock.

## The camera never stops (default look)
In the measured reference, only about 4% of frames have no camera motion, push-ins are strong, and shots last about 3 s. Every shot gets a move: a slow push in, a drift, a crane, a pan or a parallax slide past a foreground element. Use `static` only for a deliberate held beat (a shock, a final image), at most once per clip. The linter warns on more.

## Motion energy: calm drift plus bursts
Measured on a strong reference Short: most frames drift slowly (under 1 px per frame), but the fastest 10% of pans and zooms are 3 to 10 times faster than our first clips. The punch comes from contrast: calm, then a burst, then calm.
Bursts in the PROMPT (Flow), only at the start of a shot and never on a face mid-expression:
- whip pan with heavy motion blur onto the new subject, then settle into a slow move
- fast snap zoom into eyes or an object, then hold
- foreground wipe: a bench, cape, door or pillar sweeps across the lens to reveal the subject
- fast push in that stops hard
- Cinematic orbit (camera circles the subject): only Flow can make it, post cannot (the footage is flat). Give it its own shot of 4 to 5 s, slow and smooth ("like a camera on a circular track, always pointed at her"), subject perfectly still and centred, background named in the order it passes. A 2.4 s "fast" orbit is too short to read. One per film, for the big reveal. Do not confuse it with `fx.py --spin`, which is a roll transition (the picture rotates), not an orbit.
Bursts in POST (`scripts/fx.py`), on the final timeline, timed to the voice: punch-ins on emotion beats, whip-blur transitions on cuts, 360 roll transitions (`--spin`) on a big reveal, shakes on impacts. Post bursts are exact and never damage faces, so prefer them for faces.
Budget: 1 or 2 bursts per 8 s clip. Measure with `scripts/compare_style.py reference.mp4 final.mp4`: a raw Flow clip reached 0.36x the reference's bursts and 0.12x its pan speed; the same clip after fx.py reached 0.70x and 0.72x. Every shot still ends in a calm move.

## Moves (one per shot; do not stack a zoom and an orbit)
slow push in (tension, decision) · slow pull back (reveal, isolation) · slow pan (follow, scan) ·
tilt up (power, reveal height) · tilt down (defeat, discovery) · tracking / lateral track (movement, rhythm) ·
crane up or down (scale, god's eye) · handheld drift (unease, immediacy) · whip pan (surprise, link two things, once per clip) ·
rack focus (shift attention foreground to background; great for reveals) · static (dread, weight; use for the held final image) · slow creep toward a dark opening (suspense).
Slow moves look cinematic and generate cleanly. Fast moves smear faces: reserve them for 0.5 to 1.0 s shots on objects.

## Rhythm in an 8 s clip
- 4 to 6 shots, hard cuts. Lengths vary between 0.5 and 3.2 s, average 1.3 to 2.0 s.
- A long shot (2.5 to 3.5 s) is a breath, a short shot (0.5 to 1.0 s) is a hit. Alternate.
- Cut where the voice changes idea or speaker. A dialogue line plays over a medium or close shot of its speaker (MS, MCU, CU or OTS); a one-word line needs a shot of at least a second around it.
- Last clip of the film: finish on a held wide or static image (3 to 4 s) that can be trimmed.

## Coverage patterns
| Beat | Pattern |
|---|---|
| Reveal | wide establishes, medium on the character, insert of the object, reaction close-up |
| Discovery | character close-up looks off-screen, POV or insert of what they see, close-up reaction |
| Threat | low angle on the threat, high angle on the victim, over the shoulder toward the dark |
| Time passing | insert of a clock or light moving across the floor, wide of the changed room |
| Transition between scenes | match shape or colour (round lens -> round moon), or a lightning flash that lights the next place |
| Ending | slow pull back from the key object, then hold |

## Screen direction (180 degree rule)
Movement keeps its screen direction across cuts: a boat that crosses right to left stays right to left until it turns. Say the direction in the prompt ("crossing right to left"). Two characters facing each other keep their left/right sides. The linter warns on movement with no direction.

## Wording that works in Flow-style generators
Write the camera as plain film language: "low angle, 24mm, slow push in". Avoid brand camera names, avoid stacking five effects per shot, avoid "cinematic masterpiece" filler. One action per shot.
