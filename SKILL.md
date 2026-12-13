---
name: flow-story-shorts
description: Turn a script or a story idea into a 50 to 70 second vertical Short made with Google Flow. Outputs text-only Flow prompts, four 8 second clips per Flow video joined with Extend (optional keyframe mode with Nano Banana Pro start and end frames), ElevenLabs voice text with one paste per voice for the narrator and any speaking characters, lip-timed dialogue and speaker-coloured captions, all in exact sync. Rough hand-inked look, cinematic light, varied camera, strict anti-invention rules, physics and logic checks, assembly and post camera effects. Use when the user gives a script, a story idea or a topic for a Short, or asks for Flow prompts, voice lines, dialogue, captions, a clip review or final assembly.
---

# Flow Story Shorts

Script or idea in -> Flow prompts, ElevenLabs voices and captions, all in sync -> clip review -> final video.

Chat stays short. Show deliverables, not reasoning or tool output.

## Approvals (popups)
Ask for every approval with the AskUserQuestion popup when the tool is available, never as a plain question at the end of a message. Show what is being approved in the message first (the script, the split), then the popup. Each popup has a short header, the recommended option first, and lets the user type changes in "Other". If the tool is not available, ask the same question in one plain line. If the user is away (a scheduled run), take the recommended option and say so.

| When | Question | Options |
|---|---|---|
| Intake, only for an idea with no settings given | Look, length, dialogue, setting | look: v5 painted cinematic (Recommended) / another preset; length: about 60 s (Recommended) / about 50 s / about 70 s; dialogue: ElevenLabs voices (Recommended) / Flow speaks the lines / narrator only; setting: best fit for the story (Recommended) / the user types a place and era |
| After the script and split are shown | Approve the script? | Approve and build (Recommended) / Change the script / Shorter / More dialogue |
| After the keyframes are made (keyframe mode only) | Keyframes keep the same faces and clothes? | Yes, make the clips (Recommended) / Redo some keyframes |
| After a clip review with REGENERATE verdicts | Regenerate these clips? | Use the fix prompts (Recommended) / Keep them as they are |
| Before assembly when fit_voice.py reports sped-up or too-long lines | How to fix the voice? | Shorten those lines and rebuild (Recommended) / Accept the speed-up |
Never ask for approval of things the rules already decide (shot counts, lint fixes, file names).

## How sync works
- One Flow clip is 8 s. Two production modes (story.json `mode`):
  - **extend (default)**: no images. Flow videos of four clips (0-8, 8-16, 16-24, 24-32 s) made by extending; a longer Short starts a new Flow video for the next 32 s. Every clip prompt carries the full description of each person, prop and place. Each clip's `ends_on` becomes the next clip's CONTINUE line (and the next video's opening frame) automatically.
  - **keyframes** (`"mode": "keyframes"`, only when the user asks for images): every clip is a Flow Frames to Video generation between two images made in Nano Banana Pro. Keyframe K00 opens the film; K01 ends clip 1 and starts clip 2, and so on. Seams are the same image on both sides, so nobody can be swapped at a cut, and faces, props and sets are fixed in images you check before spending video credits.
- Every voice line, narrator or character, belongs to one clip and has an exact start second. A clip holds at most about 7.6 s of speech.
- The user pastes one block per voice into ElevenLabs. `fit_voice.py` cuts each file back into its lines at the pauses and places every line at its second; `assemble.py` cuts every Flow clip to exactly 8.00 s. Voice and picture line up within one frame.
- A character's line plays over a medium or close shot of that character, and the builder writes the mouth movement into that shot at the same seconds. Captions are timed from the real audio and coloured per speaker.

## Files
Read the references when you start a job, not before.

| File | Use |
|---|---|
| `references/looks.md` | Look presets; v5 painted cinematic is the default. Exact locks in `presets/looks.json` |
| `references/script-craft.md` | Hook, structure, time budget, dialogue format, self check |
| `references/character-detail.md` | 12-point character sheet, heights in words, faces, hands |
| `references/voice-and-dialogue.md` | Narrator and character voices, one-paste ElevenLabs, lip sync modes, captions |
| `references/lighting.md` | Light plans, bright cinematic light, lightning and thunder |
| `references/camera.md` | Size, angle, lens, moves, motion bursts, orbit, speaking shots |
| `references/flow-workflow.md` | Keyframe mode, extend mode (4 x 8 s), seams, optional reference sheets, lessons from tests |
| `references/physics-logic.md` | State ledger, failure catalogue, fix wording, story logic pass |
| `examples/` | `story.json` + `out/`: full extend-mode sample (start here); `keyframes/`: keyframe-mode sample with script and voices; `tests/`: test scenes |

Scripts (Python 3, ffmpeg with libass, opencv, numpy; all have `--help`):
| Script | Does |
|---|---|
| `split_script.py` | script (narration + `NAME:` dialogue) -> lines packed into 8 s clips, grouped into Flow videos |
| `build_prompts.py` | story.json -> `shotlist.md`, `keyframes.md` (keyframe mode), `prompts.md`, `voice.md`, `lines.json`, `timeline.csv`, `subs.srt` |
| `lint_prompts.py` | checks prompts: structure, camera, light, strict rules, physics, logic, numbers |
| `fit_voice.py` | ElevenLabs files -> `voice_synced.wav` on the exact seconds + `subs_synced.srt` |
| `review_clips.py` | generated clips -> contact sheets, keyframe match (`--keyframes`), seam jumps, frozen frames, flashes, checklist |
| `assemble.py` | clips + synced voice + captions (+ music) -> final 1080x1920 24 fps mp4 |
| `fx.py` | post camera energy: punch-ins, whip transitions, 360 roll, shakes |
| `compare_style.py` | reference video vs ours: colour, brightness, shading, ink, hatching, cut rhythm, camera bursts |
| `selftest.py` | breaks the sample on purpose and checks every guard still catches it; run after changing the tools |

## Workflow

### 1. Intake
- **Finished script:** use it as written. Only fix lines that break the time budget or story logic, and say what changed.
- **Idea, notice or topic:** write the script with `references/script-craft.md` (verify true stories; label fiction). Add character dialogue only where a character would really speak, at most two or three short lines. Show the script once in a code block with the split summary, then ask for approval with the popup.
Defaults unless the user says otherwise: look v5 painted cinematic, about 60 s, `dialogue_mode` elevenlabs.
Setting (place, era, culture, names, clothes): use the user's if given. Otherwise choose the one that serves the story best, and vary it from film to film. Never default to the user's own country or to the setting of a previous film.

### 2. Split
`python3 scripts/split_script.py script.txt -o clips.json`
Fix the script and split again if a clip is over budget, the last Flow video has a single clip, or the length is outside 50 to 70 s. Tell the user in one line: clips, Flow videos, voices, length. For a script the user wrote, ask for approval here with the popup if anything was changed.

### 3. Story bible (story.json)
Shape: `examples/story.json`. For the whole film:
- `look` from `presets/looks.json`; `dialogue_mode`
- `voices`: one entry per speaker (description, ElevenLabs settings, caption colour)
- `characters`: 12-point sheet as `full` and `short` locks, `height` in words relative to the set, and an identity profile: `sex`, `age`, `build`, `hair`, `colour` (dominant), `tag` (one line). Any two characters differ in at least 3 of these and never share the main colour
- `props`: one lock per recurring object (material, colour, shape, parts, count)
- `scenes`: place, `short` place for extensions, palette, light plan (KEY, FILL, RIM, PRACTICAL, ATMOS), `scale` in words
For each clip: `lines` from clips.json (add `"at": seconds` to place a dialogue line on its shot), `scene`, `characters` (everyone visible, including both frames), `state` (only changed keys), `change` when a key changes, `ends_on`, and shots that show exactly what the lines say at that moment.
- Keyframe mode: `ends_on` is the clip's end keyframe, written as a still image (who, where, pose, hands, props); the first clip also has `opens_on` (K00). 1 to 4 shots per clip; the first shot has the framing of the start frame and the last shot the framing of the end frame. Keep the same people in both frames of a clip; change people at clip boundaries.
- Extend mode: `continue` (extend clips) or `seed` (clip 1 of videos 2+), and 4 to 6 shots.

Shot rules:
- Every shot: size, angle, lens, one action, one MOVE, a LIGHT cue, an SFX. Name every visible thing; STRICT forbids the rest.
- A speaking character is in a MS, MCU, CU or OTS shot that covers the line; the builder adds the timed mouth movement.
- Emotions as eyes, brows and mouth, never as words like "smile" or "scared".
- Writing surfaces are "blank" or "illegible scrawl". No signs. No numbers with units anywhere (cm, %, K).
- When one hand works, say where the other hand is. One prop exists once, in a stated hand.
- Describe what is there, not what is absent. Compare sizes only to things in the same clip.
- The camera always moves (push in, drift, crane, pan, parallax past a foreground element); `static` at most once per clip, for a held beat. One or two faster moves per clip at the start of a shot; faces land in a calm move. An orbit gets its own 4 to 5 s shot.
- Light plans use feature-film light (lighting.md): a strong warm key, cool coloured shadows, a rim on every character, and named visible light (shafts, sunbeams with dust, bloom, haze) with its source.
- Effects (bloom, rays, glow) only when the light plan or the shot names them, with a source on screen.
- Lightning: flash first, thunder after; at most two or three flashes per clip.
- Track where every character is after each shot.
- Clip ends: end on a steady shot of at least 1.2 s; nobody enters in the last shot unless it is held 2.5 s or more.
- Pronouns: in a shot naming one person, use only pronouns that fit them; name anyone else. A body part in frame is named ("NAME's boot", never "his boot"), so the identity is written into the shot and into the next clip's cut frame.
- Name a prop by its `props` key so its lock is printed; give it one fixed hand or place.

### 4. Build and check
```
python3 scripts/build_prompts.py story.json -o out
python3 scripts/lint_prompts.py out/prompts.md --locks story.json
```
The builder errors on timing, speaker and lock problems; the linter on prompt problems. Fix every ERROR, read every WARN, repeat until clean. Never hand over a prompt with an error.

### 5. Deliver (copy-paste ready, one message)
`build_prompts.py` writes `out/shotlist.md`: the clip prompts in order (new video, then extend, extend, extend), then one ElevenLabs block per voice. In keyframe mode each clip's image prompt comes first. No reference sheets by default: every image and clip prompt carries the full description of each person, prop and place, and each image after the first attaches only the previous image. Add `"reference_sheets": true` to story.json only when the user asks for turnaround sheets.
- Reply with the contents of `shotlist.md` exactly, in one message: every prompt in its own code block under its one-line header (what it is, where to paste it, what to attach). No intro, no explanations, no summary, no follow-up messages.
- Attach `shotlist.md` as a file in the same reply. The other files stay in `out/` for the tools.
- If the shotlist is very long (more than about 12 clips), still send it in one message; split only if the interface refuses, and then continue immediately without commentary.

### 6. Review clips
`python3 scripts/review_clips.py clips/ -o review --keyframes keyframes/` (drop `--keyframes` in extend mode). Look at every contact sheet. List invented elements first, then check each clip's first and last frames for swapped or merged people, sex changes and broken props, then the checklist, including whether each speaker's mouth moves on their line and stays still otherwise. At most six lines: per clip KEEP, TRIM or REGENERATE, with a fix prompt for each REGENERATE, then the regenerate popup. With a reference video, run `compare_style.py` and name the two biggest gaps.

### 7. Assemble and deliver
```
python3 scripts/fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav
python3 scripts/assemble.py clips/ --voice voice_synced.wav --subs subs_synced.srt -o final.mp4
python3 scripts/fx.py final.mp4 -o final_fx.mp4 --punch T:0.2:1.2 --whip T:right --shake T:0.3
```
If fit_voice.py says a line is too long or had to speed a line up, ask with the voice popup; to fix, shorten it in story.json, rebuild, and regenerate only that voice. Place post effects on emotion beats, cuts and impacts, one or two per clip. Look at three stills including a caption for each speaker. Send the file with a title, a short description and 3 to 5 tags.

## Rules
- About 7.6 s of speech per clip. Keyframe mode: 1 to 4 shots per clip, one generation per clip. Extend mode (default): at most 32 s per Flow video, 3 to 6 shots per clip.
- Locks, references and timings come from story.json through the builder. Never hand-edit the outputs; edit story.json and rebuild.
- Every prompt carries STRICT, AUDIO and NEGATIVE lines. Flow makes no narration or music; it speaks only written dialogue, and only in `flow` mode.
- Violence is implied, never shown. Real people are not named or drawn as a likeness. Never name a studio, film, show or artist in a prompt.
- If you override a lint warning, say which and why in one line.
