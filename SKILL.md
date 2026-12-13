---
name: flow-story-shorts
description: Turn a script or a story idea into a 50 to 70 second vertical Short made with Google Flow. Outputs Flow prompts (four 8 second clips per 32 second Flow video, then a new video) and matching ElevenLabs voice lines, one per clip, that line up exactly with the picture. Rough hand-inked caricature look, cinematic lighting, varied camera with whips and orbits, strict anti-invention rules, physics and logic checks, assembly and post camera effects. Use when the user gives a script, a story idea or a topic for a Short, or asks for Flow prompts, voice lines, a clip review or final assembly.
---

# Flow Story Shorts

Script or idea in -> Flow prompts + ElevenLabs lines, in sync -> clip review -> final video.

Chat stays short. Show deliverables, not reasoning or tool output.

## How sync works (the core idea)
One Flow clip = 8 seconds = one voice line. Flow makes videos of four clips (0-8, 8-16, 16-24, 24-32 s); a longer Short starts a new Flow video for the next 32 s. Every clip gets its own narration line of at most 21 words. The user generates one ElevenLabs file per line (v01.mp3, v02.mp3 ...), and `fit_voice.py` places each line at the start of its own 8 s slot. `assemble.py` cuts every Flow clip to exactly 8.00 s. Picture and voice therefore line up within one frame, with no manual timing.

## Files
Read these when you start a job, not before.

| File | Use |
|---|---|
| `references/looks.md` | The look presets; E (rough ink, v4) is the default. All locks are also in `presets/looks.json` |
| `references/script-craft.md` | Hook, structure, word budget, ending, self check |
| `references/character-detail.md` | 12-point character sheet, heights in words, faces, hands, anti-slop rules |
| `references/lighting.md` | Light plans, bright cinematic light, lightning and thunder timing |
| `references/camera.md` | Size, angle, lens, moves, motion bursts, cinematic orbit, screen direction |
| `references/flow-workflow.md` | The 4 x 8 s rule, extending, new-video seams, style anchor, lessons from tests |
| `references/physics-logic.md` | State ledger, failure catalogue, fix wording, story logic pass |
| `examples/` | Complete sample: script.txt -> clips.json -> story.json -> out/ (prompts, voice, timeline, subtitles), plus test scenes in tests/ |

Scripts (Python 3, ffmpeg with libass, opencv, numpy; all have `--help`):
| Script | Does |
|---|---|
| `split_script.py` | script -> one narration line per 8 s clip, grouped into Flow videos |
| `build_prompts.py` | story.json -> `prompts.md`, `voice.md`, `timeline.csv`, `subs.srt` |
| `lint_prompts.py` | checks prompts: structure, camera, light, strict rules, physics, logic, numbers, voice length |
| `fit_voice.py` | ElevenLabs files -> one voice track exactly on the 8 s grid |
| `review_clips.py` | generated clips -> contact sheets, seam jumps, frozen frames, flashes, checklist |
| `assemble.py` | clips + synced voice (+ subtitles, music) -> final 1080x1920 24 fps mp4 |
| `fx.py` | post camera energy: punch-ins, whip transitions, 360 roll, shakes |
| `compare_style.py` | reference video vs ours: colour, brightness, shading, ink, hatching, cut rhythm, camera bursts |

## Workflow

### 1. Intake
- **User gives a finished script:** use it as is. Only fix lines that break the word budget or story logic, and say what changed.
- **User gives an idea, notice or topic:** write the script with `references/script-craft.md` (verify true stories; label fiction). Show it once in a code block with word count and estimated length; continue when approved.
Defaults unless the user says otherwise: look E (v4 rough ink), about 60 s, narrator only.

### 2. Split
`python3 scripts/split_script.py script.txt -o clips.json`
Every line is one 8 s clip, at most 21 words, cut at sentence or clause ends. If the last Flow video has a single clip, or the total is outside 50 to 70 s, adjust the script and split again. Tell the user in one line: clips, Flow videos, length.

### 3. Story bible (story.json)
Copy the narration lines into story.json (shape: `examples/story.json`). For the whole film:
- `look`: from `presets/looks.json` (full and short lock)
- `characters`: 12-point sheet as `full` and `short` locks, and a `height` IN WORDS relative to the set
- `scenes`: place, palette, light plan (KEY, FILL, RIM, PRACTICAL, ATMOS), `scale` anchor in words
- `voice`: ElevenLabs voice description and settings
For each clip: `narration`, `scene`, `characters`, `state` (only keys that change), `change` note when a state key changes, `continue` (extend clips) or `seed` (first clip of videos 2+), `ends_on`, and 4 to 6 shots that illustrate exactly that clip's narration.

Shot rules:
- Every shot: size, angle, lens, one action, one MOVE, a LIGHT cue, an SFX.
- Name every visible thing; the STRICT line forbids everything unnamed.
- Emotions as eyes, brows and mouth shape, never words like "smile" or "scared".
- Writing surfaces are "blank" or "illegible scrawl". No signs.
- No numbers with units anywhere (cm, %, K): Flow draws them on screen. Sizes and colours in words.
- When one hand works, say where the other hand is. One prop exists once, in a stated hand.
- Describe what is there, not what is absent ("the snow is smooth and unbroken", not "no footprints").
- Comparisons only to things in the same clip (naming an absent character can summon them).
- One or two motion bursts per clip (whip pan, snap zoom, foreground wipe, fast push in) at the start of a shot; faces land in a calm move. A cinematic orbit gets its own 4 to 5 s shot.
- Effects (bloom, rays, glow) only when the light plan or the shot names them, with a source on screen.
- Lightning: flash first, thunder after (seconds per distance), at most two or three flashes per clip.
- Track where every character is after each shot (who is in the boat, who left the room).

### 4. Build and check
```
python3 scripts/build_prompts.py story.json -o out
python3 scripts/lint_prompts.py out/prompts.md --locks story.json
```
Fix every ERROR and read every WARN. Repeat until clean. Never hand a prompt with an error to the user.

### 5. Deliver (copy-paste ready)
Send `out/prompts.md` and `out/voice.md` (and show the first Flow video's prompts in chat, each in its own code block). One line of instructions:
1. In Flow, generate each video's clip 1 as a new video, then extend clips 2 to 4 in order. Save them as clip01.mp4, clip02.mp4 ... in story order.
2. In ElevenLabs, generate each line of voice.md as its own file, named v01.mp3, v02.mp3 ...
3. Either send everything back for assembly, or in their own editor: run `fit_voice.py` and place `voice_synced.wav` at 0:00 under the clips; `timeline.csv` lists every clip and line with its start and end time, and `subs.srt` gives estimated captions.

### 6. Review clips
`python3 scripts/review_clips.py clips/ -o review`. Look at every contact sheet. List invented elements first (anything the prompt did not name), then the checklist in review.md. At most six lines: per clip KEEP, TRIM or REGENERATE, with a fix prompt for each REGENERATE (pattern in physics-logic.md). If the user has a reference video, run `compare_style.py reference.mp4 clips/*.mp4` and name the two biggest gaps with their fix.

### 7. Assemble and deliver
```
python3 scripts/fit_voice.py voice/ -o voice_synced.wav
python3 scripts/assemble.py clips/ --voice voice_synced.wav --subs out/subs.srt -o final.mp4
python3 scripts/fx.py final.mp4 -o final_fx.mp4 --punch T:0.2:1.2 --whip T:right --shake T:0.3
```
Place post effects on emotion words, cuts and impacts (camera.md, Motion energy), one or two per clip. Look at three stills including one with subtitles. Send the file with a title, a short description and 3 to 5 tags.

## Rules
- At most 32 s per Flow video, 4 to 6 shots per clip, at most 21 words per voice line.
- Locks are copied word for word by the builder. Edit story.json and rebuild; never hand-edit prompts.md.
- Every prompt carries STRICT, AUDIO (no speech, no music) and NEGATIVE lines. Voice, music and subtitles are added after.
- Violence is implied, never shown. Real people are not named or drawn as a likeness. Never name a studio, film, show or artist in a prompt.
- If you override a lint warning, say which and why in one line.
