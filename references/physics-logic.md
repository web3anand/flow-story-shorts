# Physics and logic audit

AI video fails in predictable ways. The audit runs three times: on the script, on the prompts (before
spending credits) and on the generated clips (before assembling).

## 1. The state ledger
Every clip ends in a STATE: a list of facts that must stay true until a CHANGE says otherwise.
Required keys: `time`, `weather`, `key_light`. Add the keys the story needs: `lamp`, `door`, `<name>_holds`,
`log`, `injury`, `vehicle_position`, `supernatural`. The builder carries the state forward, the linter errors
when a key changes with no CHANGE note that names it. This catches vanishing props, flipping weather and
light that jumps sides.

Mark deliberate impossibilities with `supernatural=yes` in STATE and make the cause visible in the story.

## 2. Failure catalogue: what to check, how to prevent it, how to fix it
| Area | Typical failure | Prevent in the prompt | Fix wording for regeneration |
|---|---|---|---|
| Gravity and weight | objects hover, liquids climb, heavy things move too lightly | name what supports each object ("rests on", "hangs from"), slow heavy motion | "the crate is heavy: it drags and settles, dust drops, nothing floats" |
| Light direction | shadows fall toward the key, change side between cuts | fixed `key_light` in every shot LIGHT line | "key light from camera-left only, every shadow falls to the right" |
| Light source logic | glow with no source, lantern lights the far horizon | give each bright thing a source and radius | "the lantern lights only the boat and nearby water, the horizon stays black" |
| Lightning and thunder | thunder with the flash, flash with no effect, constant strobing | delay in SFX, max 2-3 flashes a clip, hard shadows in LIGHT | "one flash from camera-right, then black; thunder rolls 2 s later" |
| Weather and surfaces | dry ground in rain, wet floor after sunny cut | wet surfaces, dripping, streaked glass in LIGHT/action | "all surfaces wet, water beads on the glass, drips from the eaves" |
| Fire and smoke | smoke sinks, flame ignores wind | smoke rises, flame leans with the draft, warm moving light | "smoke rises straight up in still air; the flame trembles" |
| Fluids | liquid pours sideways, splash with no source | one simple liquid action, state direction | "ink sits still on the page; only the bead at the nib hangs and drops" |
| Scale | tiny boat, giant person, props growing | anchor to fixed objects (doorframe, rail) | "the boat is small against huge swells; the man's head reaches the top of the door" |
| Anatomy | extra fingers, a third hand, merged limbs | simple hand jobs; when one hand works, say where the other hand stays; 'only these two hands in frame' | "hands stay at his sides, five fingers each, no extra limbs" |
| Face drift | different face after a cut or extension | full lock in clip 1 of a video, short lock after | "same man: crooked broken nose, grey stubble, navy peacoat missing a button" |
| Costume and prop continuity | button reappears, bandage swaps hands | put the item in STATE, mention it in every shot it is seen | "bandaged LEFT thumb, never the right" |
| Screen direction | boat flips direction after a cut | write left-to-right once, keep it | "the boat still crosses right to left" |
| Cause and effect | door opens before the knock | order the shots in time, describe cause then effect | "the knock lands first, then the dust jumps" |
| Reflections and glass | impossible reflections, camera visible | avoid mirrors, frame glass at an angle | "no mirrors; glass shows only rain streaks" |
| Text and symbols | garbled letters on signs, logs, clocks | forbid text, show textures instead of words | "illegible dark scrawl, no readable characters, no numerals" |
| Crowds | melted faces | 1 to 3 readable figures, crowds as far silhouettes | "only three figures, rest are distant silhouettes" |
| Sound logic | thunder with flash, music in the clip | SFX per shot with timing, "no music" | "sound effects only, no music, no voices" |
| Invented elements | extra hands, bolts, borders, flares, particles, a different window shape | STRICT line, name every visible thing, no vague words | "only the named objects; no hands in frame; tall rectangular windows, not round" |
| Character swap at a seam | a different person (or a mix of two) in the first frames of an extension | end on a steady shot; no entrance in the last shot; CONTINUE names who is on screen | "On screen in that frame: GUARD (old man)" (the builder writes this) |
| Face merging | two characters with the same face, hair or body | identity profiles that differ in 3+ ways, different main colours, CAST line, lineup reference | "CAST: exactly 2 different people: HERO (young woman), AUNT (middle-aged woman); never swap, merge or copy their faces" |
| Sex swap | a man becomes a woman (or the reverse) mid-scene | sex word in every lock and shot, no pronouns for absent people | "GUARD (old man) looks up toward the window" (not "looks up at her" when she is not in the shot) |
| Prop breaking | a bicycle grows a wheel, a letter folds into something else, a bell doubles | `props` locks printed in every clip that uses them, prop sheets, object-integrity rule | "the bicycle has exactly two thin spoked wheels and one round bell in every frame" |
| Lip timing | mouth moves when nobody speaks, or a speaker's mouth stays shut | dialogue lines with an `at` second; the builder adds the mouth movement to the right shot | "HERO speaks silently from 1.0 to 1.8 s of this shot, lips and jaw moving; everyone else's mouth stays closed" |
| Seams | extension changes place, light or pose | CONTINUE line states carry-over | "continue the same room, same light, same pose, same prop in the right hand" |

## 3. Before generating: prompt audit
Run `lint_prompts.py`. Then read the prompts once as a director:
- Does every shot have a visible cause for what happens (lamp dies because of the power cut shown earlier)?
- Can each shot be drawn with a single subject and a single action?
- Is the light direction the same in every shot of a location?
- Does every sound have a source on screen or an implied one?

## 4. After generating: clip audit
`review_clips.py` writes a contact sheet per clip (8 frames), the last frame, seam jump numbers, frozen-frame spans and flash events. Then:
1. Open every sheet. Walk the checklist in `review.md` frame by frame, not once overall.
2. Compare seam frames: last frame of clip N against first frame of clip N+1 (extensions should match, new-video seams are intended cuts).
3. Match flash events to the lightning shots in the prompt.
4. Verdict per clip: KEEP, TRIM (which seconds), REGENERATE (what failed).
5. Write a fix prompt: take the original prompt, keep everything, and add one line from the "Fix wording" column in front of the failing shot. Change only what failed: a rewritten prompt gives a different clip.

Severity: A face change, wrong prop or flipped light direction in the middle of an action is a REGENERATE. A tiny background oddity for under half a second is usually KEEP.

The automatic thresholds are starting points (seam jump above 38 on a 0-255 scale for extensions, brightness spike above 1.6 times the median, nothing moving for 0.75 s). Tune them after the first real clips.

## 5. Story logic pass (on the script, before any prompt)
- **Who knows what, when**: no character acts on information they have not seen yet.
- **Cause before effect**: every consequence follows its trigger in time.
- **Timeline**: clocks, dates and "at dawn" are consistent with the night before.
- **Where everyone ends up**: after each shot, list where every character is. A Flow test left one character on the dock because the prompt never put them in the boat.
- **Physical possibility**: a hand-held lantern does not light a mile of sea; a one-man job does not need ten people; a boat does not travel upwind with no sail or engine unless the story says why.
- **Rules of the strange**: if something supernatural happens, it follows one stated rule for the whole film.
- **Visual coverage**: every fact in the narration can be shown, including the facts that carry the twist.
- **Who speaks, and can we see them**: a character who speaks is on screen in a medium or close shot at that second, and is physically able to speak (not gone, not across the sea). The builder errors if the speaking shot does not show them.
- **Ending**: the last line is earned by something planted earlier.
Write the fixes into the script, not into the prompts.
