# Changelog

## 1.8.0 (2026-12-14)

- **No image generation by default.** Default mode is now extend: text-only Flow prompts, new video then extend, extend, extend. Every clip carries the full descriptions. `continue` and `seed` are optional: they come from the previous clip's `ends_on`. Keyframe mode stays available with `"mode": "keyframes"`.
- Linter: 3 to 6 shots per extend clip. selftest: 28 cases.

## 1.7.0 (2026-12-14)

- **No reference sheets by default.** The shotlist is just image + clip, image + clip, then voices. Every keyframe and clip prompt carries the full description of each person, prop and place; each keyframe after the first attaches only the previous keyframe. Sheets remain available with `"reference_sheets": true`.
- selftest: 27 cases.

## 1.6.0 (2026-12-14)

- **v5 painted cinematic look (default)**: clean thin ink lines, rounded characters with soft painted volume and expressive eyes, richly painted deep environments, feature-film light. Built from measurements of a strong reference Short (low ink density, high-key colour, camera moving in about 96% of frames, about 3 s shots).
- **Feature-film light recipe** in lighting.md; **the camera always moves** (camera.md), with a lint warning for more than one static shot per clip.
- **shotlist.md**: everything to paste in order (references, then image + clip, image + clip, then voices); the skill replies with it in one message and nothing else.

## 1.5.0 (2026-12-14)

- **Keyframe mode, now the default**: every clip is a Flow Frames to Video generation between two Nano Banana Pro keyframes. `keyframes.md` has one prompt per keyframe with the reference images to attach (sheets, lineup, plate, props, previous keyframe). Seams are the same image on both sides.
- Builder checks for keyframe mode: required `opens_on`/`ends_on`, people changing between a clip's two frames, first shot framed differently from the start frame, 1 to 4 shots per clip. Shorter prompts (identity comes from the frames).
- `review_clips.py --keyframes`: compares each clip's first and last frames with its keyframes.
- Extend mode kept (`"mode": "extend"`). New sample `examples/keyframes/`. selftest: 23 cases.

## 1.4.0 (2026-12-13)

- Skill text is story-neutral: guides, messages and help use placeholders (HERO, GUARD) instead of sample characters.
- Setting rule: the place, era and culture come from the user or from what serves the story, varied between films, never defaulting to the user's own country; added to the intake popup.

- **Shorter prompts, same rules**: STRICT and NEGATIVE no longer overlap, identity tags are written inline ("MEENA (young woman)"), shorter CAST, PROPORTIONS, AUDIO and speaking notes, palette only in clip 1 of each Flow video. Across the two sample films the average prompt fell from 741 to 662 words and the longest from 850 to 775.
- A shot that shows a body part with only a pronoun ("his boot") is refused: the person must be named, so the cut-frame cast in the next clip is correct.
- selftest.py: 17 cases.

## 1.3.0 (2026-12-13)

Fixes for failures seen in Flow generations: characters swapping at clip ends, several characters sharing one face, sex changing mid-scene, props breaking.
- **Identity profiles**: sex, age, build, hair, main colour and a tag per character; near-copies, shared colours, locks without a sex word and age/wording mismatches are refused.
- **CAST line** in every prompt, a sex-and-age tag on every shot, and "on screen in that frame" in every extension.
- **Seam checks**: warnings for a character entering in a short last shot and for last shots under 1.2 s.
- **Pronoun check**: refuses pronouns that do not fit the only person named in a shot.
- **Prop locks**: printed in every clip that uses the prop, plus prop sheets; object-integrity rule in STRICT and NEGATIVE.
- **Cast lineup** reference image; **short scene** text for extensions to keep prompts in length.
- **selftest.py**: 16 deliberate failures, all caught.

## 1.2.0 (2026-12-13)

- Identical light plans and scale notes are printed once when a clip uses two locations (shorter prompts).
- **Approval popups**: the skill asks for approvals (settings, script, regenerations, voice fixes) with a popup and a recommended option, with a plain-text fallback.

## 1.1.0 (2026-12-13)

- **Character dialogue**: `NAME: line` in the script becomes a line in that character's own voice. The builder checks the speaker is on screen in a medium or close shot and writes the mouth movement into that shot at the same seconds. Two modes: ElevenLabs voices (default) or Flow-spoken lines.
- **One paste per voice**: voice.md has one ElevenLabs block per voice with break tags; `fit_voice.py` cuts each file back into its lines and places every line at its exact second. Line-by-line files still work and can be mixed.
- **Synced captions**: `subs_synced.srt` timed from the real audio, three words at a time, coloured per speaker.
- **Reference pack**: `refs.md` with a turnaround sheet per character and an empty plate per location, attached to clip 1 of every Flow video for consistency from start to end.
- **Better timing estimates**: punctuation pauses are counted, so choppy lines no longer overflow their clip.
- Guides brought in line with each other; new `references/voice-and-dialogue.md`.

## 1.0.0 (2026-12-13)

First public release.

- Script or idea to Flow prompts and ElevenLabs voice lines, one line per 8 s clip, in exact sync
- Flow video grouping: four 8 s clips per video, then a new video
- Prompt builder with character locks, word-only proportions, light plans, STRICT and NEGATIVE lines
- Prompt linter for structure, camera variety, lighting, strict rules, physics, logic, numbers and voice length
- Voice fitting, clip review, assembly with subtitles, post camera effects and style comparison tools

### Look development (kept in `presets/looks.json`)
Each look was generated in Flow and measured against a reference Short.
- **v1 painterly 3D**: Flow rendered near-photoreal CGI; character scale drifted.
- **v2 hand-drawn ink**: drawn, but faces soft and airbrushed.
- **v3 flat hard-edge**: shading as flat as the reference, but clean lines read soft.
- **v4 rough ink with cinematic light** (default): scratchy outlines, hatching, bright motivated light.
