# Cinematic lighting

Flat, even light is the second biggest cause of "AI look" (after generic faces). Every location gets a
LIGHT PLAN; every shot says what the light does. Light must be motivated: the viewer should be able to point
at where it comes from (a window, a lamp, the moon, a flame, lightning).

## The light plan (one per location, in story.json `scenes.*.light`)
Write these slots, in this order, in about 40 to 60 words:
- **KEY**: the main light. Source, direction relative to camera, colour, hardness. ("warm amber 2700K desk lamp, camera-left, low and small")
- **FILL**: how much shadow detail survives. "almost none" gives deep, dramatic shadows (about 6:1 or more). "soft bounce" gives gentler 3:1.
- **RIM / BACK**: an edge light that separates the subject from the background. Nearly always cold against a warm key. Without it characters look pasted on.
- **PRACTICAL**: lights visible in frame (lamp, lantern, match, lens, screen) and how they behave (steady, flickering, swaying).
- **ATMOS**: haze, dust, mist, steam, smoke. It makes beams visible and adds depth.
- **ACCENT** (optional): lightning, headlights, sunrise band, a single colour pop.

## Colour
- Warm vs cold is the story's emotional switch. Pick a dominant pair per film (amber and steel blue; orange and teal; sodium yellow and black).
- Write colour temperature as words in prompts (candle-warm, tungsten amber, cold moonlight). Numbers like 2700K can be drawn on screen; the linter rejects them.
- Approximate temperatures (for your own reference, not for prompts): candle 1800K, match 1700K, tungsten bulb 2700K, sodium street lamp 2000K, overcast and storm 6500K and up, moon (film convention) cold blue.
- A warm practical against a cold ambient gives instant depth. Keep skin lit by the motivated key, not by a random fill.
- Muted palette: let one colour carry meaning (the lantern, the yellow oilskin, the red tie).

## Contrast and exposure
- Underexposed is a choice: say "underexposed with deep shadows", "crushed blacks", "highlights roll off with halation".
- Negative space in shadow is fine and cinematic. Do not ask for "well lit" on a dark film.
- Faces: at least one eye or the cheek must catch some light, or the face becomes a black hole that the generator fills with noise.

## Bright cinematic light (v4)
Bright is not flat. Keep one strong motivated key, let it bloom softly around the source, put a glowing rim on every silhouette, and let practicals throw long warm shapes across floors and snow. Light rays are allowed only from a named source through named haze, snow, dust or steam, and must be written in the LIGHT PLAN (the STRICT line allows effects the light plan names). Shadows stay coloured (blue, purple, teal), never black.

## Feature-film painted light (default look)
What separates a polished Short from a flat one, measured on a strong reference: high-key images (few pixels near black), saturated colour, and light you can see.
- One strong warm key (low sun, window, fire, lamp) and cool blue or violet shadows. Skin turns warm in the light and cool in the shade.
- A glowing rim on every character facing away from the key, so figures separate from the background.
- Visible light: shafts through trees, windows or dust, sunbeams with floating dust, gentle bloom on bright sky and practicals. Name them in the LIGHT PLAN, with the source.
- Depth: haze that grows with distance, a soft out-of-focus foreground element (grass, branch, door frame), shallow depth of field on faces.
- Time of day carries mood: golden hour for warmth and loss, blue hour for dread, hard noon only for heat and exposure, firelight for danger.
A full light plan in this look: "KEY: low warm golden sun from camera-left. FILL: cool blue sky bounce, shadows violet. RIM: glowing gold rim on hair and shoulders. ATMOS: soft haze in the distance, light shafts through the trees, dust floating in the sunbeams, gentle bloom on the bright sky."

## Recipes
| Situation | Recipe |
|---|---|
| Storm night interior | warm practical key low and small, cold blue window rim from behind, deep shadows, rain streaks on glass casting moving shadows |
| Lightning | see below |
| Match or candle held low | tiny warm key BELOW the chin, shadows thrown UP the face and wall, flame trembles, smoke rises straight up |
| Flashlight | hard narrow beam, bright cone in haze, subject outside the beam in silhouette, spill on wet surfaces |
| Window noir | hard directional light through blinds or panes, bars of light and shadow across face and floor, dust in the beam |
| Moonlit exterior | cold blue key from high behind, rim on edges and foam, practical warm point lights for scale |
| Dawn | soft cold grey key from low side, thin warm band on the horizon, mist lifting, no hard shadows, dew on surfaces |
| Dark interior reveal | light stops at the edge of an opening, the opening is the darkest point in frame |
| Silhouette | bright background (window, flash, fire) with the subject unlit, shape readable from the silhouette feature in the character sheet |

## Lightning
Treat lightning as a light event, not a sticker.
1. **Pre-flicker** (optional, 0.1 to 0.2 s): a dim stutter at the horizon or windows.
2. **Flash** (0.1 to 0.3 s, sometimes a double flash): hard white-blue light from one direction, long sharp shadows, wet surfaces and rain streaks light up, subjects turn to silhouettes if they stand between the camera and the flash. Everything else goes black.
3. **Afterglow** (0.3 to 0.6 s): the image falls back to the dim base light.
4. **Thunder**: sound arrives after the light. About 3 seconds per kilometre (1 second per 340 m). Distant strike: 2 to 5 s then a long roll. Near: under 1 s, a sharp crack. Direct hit on the building: nearly simultaneous crack, then rolling echo. Never write simultaneous thunder for a far strike.
5. **Aftermath**: ringing silence, rattling glass, a beat before the next sound. Lamps may flicker or fail only if the story says the power is hit.
Write it in the shot: `LIGHT: hard white flash from camera-right, silhouettes, long shadows` and `SFX: thunder rolls 2 s after the flash`.
Keep the flash direction constant within a scene. Do not use more than 2 to 3 flashes per clip: it reads as a strobe and the generator may flicker the whole clip.
Wet surfaces: rain, sea spray and glass all catch the flash as bright streaks and specular highlights.

## Per-shot light cue
Every SHOT line has `LIGHT:` saying what the light does in THAT shot, not repeating the plan. Examples:
- "amber lamp lights one half of his face, the other half falls into shadow"
- "beam sweeps left to right across the rain"
- "flame trembles and the shadows on the wall breathe"
- "light stops at the edge of the hatch"

## Continuity of light
- Key direction (camera-left / camera-right) is fixed per location. Record it in STATE as `key_light`.
- When the light source changes (lamp dies, match struck, dawn arrives) write it in CHANGE and in the next clip's CONTINUE line.
- Shadows must fall away from the key in every shot of a sequence. See `physics-logic.md`.
- Time of day and weather never change without a CHANGE note.
