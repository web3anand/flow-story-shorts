# Flow Story Shorts

**Turn a script or a story idea into a 50–70 second vertical Short made with Google Flow, with narrator and character voices from ElevenLabs, lip-timed dialogue and captions that line up with the picture exactly.**

Flow Story Shorts is a [Claude](https://claude.ai) skill plus a small set of Python tools. You give it a script (or just an idea); it gives you reference images for consistent characters and sets, copy-paste-ready Flow prompts, one ElevenLabs paste per voice, an editor timeline and captions. After you generate the clips, it reviews them for physics and continuity mistakes and assembles the final video.

---

## Features

| | |
|---|---|
| **Keyframe mode (default)** | Nano Banana Pro start and end frames for every 8 s clip, then Flow Frames to Video: seams are the same image on both sides, faces and props are fixed before any video is made |
| **Extend mode** | Four 8 s clips per Flow video (0–8, 8–16, 16–24, 24–32 s), then a new video for the next 32 s |
| **Consistent from first clip to last** | A reference pack (character turnaround sheets, empty location plates) attached to every Flow video, plus character locks copied word for word into every prompt |
| **Exact voice sync** | Every line has an exact second; one ElevenLabs paste per voice is cut back into lines and placed automatically; every clip is cut to exactly 8.00 s |
| **Narrator and character voices** | `NAME: line` in the script becomes dialogue in that character's own voice, on a shot of that character with the mouth moving at the same seconds |
| **Synced captions** | Captions timed from the real audio, three words at a time, coloured per speaker |
| **Cinematic look** | Rough hand-inked caricature style, motivated lighting (key, rim, practicals, bloom), varied camera with whips, snap zooms and orbits |
| **Identity guards** | Every character has a sex, age, build, hair and colour profile; near-copies are refused; every prompt names who is on screen, every shot tags their sex and age, and every extension names who is in the cut frame |
| **Strict prompts** | Nothing appears that the prompt does not name: no extra hands, signs, props, effects or on-screen text |
| **Physics and logic checks** | A prompt linter before generating and a clip reviewer after, with a continuity ledger for props, light and weather |
| **Finishing tools** | Assembly with subtitles, post camera effects (punch-in, whip, roll, shake) and style measurement against a reference video |

## How it works

```
script or idea
   │  split_script.py      narrator and dialogue lines packed into 8 s clips, grouped into Flow videos
   ▼
story.json                 look, voices, characters, scenes, light plans, shots per clip
   │  build_prompts.py     → refs.md · prompts.md · voice.md · lines.json · timeline.csv · subs.srt
   │  lint_prompts.py      structure, camera, light, strict rules, physics, logic
   ▼
image tool   ──►  character sheets, lineup, props, location plates (refs.md)
Nano Banana Pro ──►  K00, K01 … keyframes (keyframes.md)
Google Flow  ──►  clip01.mp4 … clipNN.mp4 (Frames to Video: K(n-1) → K(n))
ElevenLabs   ──►  narrator.mp3, one file per character … (one paste per voice)
   │  fit_voice.py         every line at its exact second → voice_synced.wav · subs_synced.srt
   │  review_clips.py      contact sheets, seam jumps, frozen frames, checklist
   │  assemble.py          → final.mp4 (1080×1920, 24 fps, subtitles)
   │  fx.py                → punch-ins, whips, rolls, shakes
   ▼
final Short
```

## Quick start

### As a Claude skill
Add this folder as a skill in Claude, then ask, for example:

> Make a Short from this script: …
> Make a 60 second mystery Short about a lighthouse keeper.

Claude follows `SKILL.md`: writes or splits the script, asks you to approve it in a popup, builds and checks everything, and replies with the full shotlist: image + clip, image + clip …, then the voices.

### With the tools directly
Requirements: Python 3.9+, [ffmpeg](https://ffmpeg.org) built with libass, and:

```bash
pip install -r requirements.txt
```

```bash
# 1. Pack the script's narrator and dialogue lines into 8 s clips
python3 scripts/split_script.py examples/script.txt -o clips.json

# 2. Build reference prompts, Flow prompts, voice text, timeline and captions from the story file
python3 scripts/build_prompts.py examples/story.json -o out
python3 scripts/lint_prompts.py out/prompts.md --locks examples/story.json
# keyframe mode (default): build examples/keyframes/story.json the same way to get keyframes.md too

# 3. Make the references, generate the clips in Flow and the voices in ElevenLabs, then
python3 scripts/fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav
python3 scripts/review_clips.py clips/ -o review
python3 scripts/assemble.py clips/ --voice voice_synced.wav --subs subs_synced.srt -o final.mp4
python3 scripts/fx.py final.mp4 -o final_fx.mp4 --punch 19:0.2:1.2 --whip 32:right
```

**Editing in your own editor instead?** Place `voice_synced.wav` at 0:00 under `clip01.mp4`, `clip02.mp4` … and import `subs_synced.srt`. `timeline.csv` lists every clip and voice line with its start and end time.

## Outputs

| File | Use |
|---|---|
| `shotlist.md` | Everything to paste, in order: references, then image + clip, image + clip …, then voices |
| `refs.md` | Image prompts for a turnaround sheet per character, a cast lineup, a sheet per prop and an empty plate per location |
| `keyframes.md` | Keyframe mode: one Nano Banana Pro prompt per start/end frame (K00, K01 …) with the images to attach |
| `prompts.md` | One Flow prompt per clip, grouped by Flow video, with the references to attach and the lines spoken in it |
| `voice.md` | One ElevenLabs paste per voice (narrator and characters), plus a line-by-line list |
| `lines.json` | Who says what, at which second; used by `fit_voice.py` |
| `timeline.csv` | Every clip and voice line with start and end times |
| `subs.srt` | Estimated captions; `fit_voice.py` writes `subs_synced.srt` from the real audio |

## Repository layout

```
SKILL.md              workflow Claude follows
references/           craft guides: looks, script, characters, voice and dialogue, lighting, camera, Flow workflow, physics and logic
scripts/              split_script, build_prompts, lint_prompts, fit_voice, review_clips, assemble, fx, compare_style, selftest
presets/looks.json    every tested look with notes (rough ink is the default)
examples/             keyframes/ (keyframe-mode sample "The Key"), the extend-mode sample "The Keeper's Log" with script and voices, and test scenes
```

## Tested

- `python3 scripts/selftest.py` breaks the sample on purpose (same-face characters, missing profiles, wrong pronouns, entrances at clip ends, misplaced dialogue, over-long lines, measurements) and checks every guard catches it.

- Developed against real Google Flow generations; each rule in the guides comes from an observed failure (photoreal drift, invented hands and signs, measurements drawn on screen, soft faces, scale drift, duplicate props).
- Prompts up to about 850 words played in full in Flow; generated prompts now average about 660 words and stay under about 780.
- End to end on 8 real Flow clips: every cut lands on the 8 s grid within one frame. With one-paste voice files (pauses inside sentences included), all 11 narrator and dialogue lines of the sample landed within 0.05 s of their target second. A 64 s film assembles in about 80 s and post effects take about 40 s on a 2-core machine.

## Limitations

- Flow's 8 s clip length and 32 s extension limit are product limits that may change; the tools accept `--clip-len` and `--clips-per-video`.
- Caption words are timed by their length inside each real line, not by speech recognition; very uneven delivery can drift by a word.
- In the default dialogue mode the mouth moves at the right seconds but does not shape the exact words; for a long close-up line use a lip-sync tool on that clip or the `flow` dialogue mode.
- One-paste voice files need an ElevenLabs model that honours break tags; otherwise use the line-by-line files.
- Generated video still varies run to run; the reviewer flags problems, and some clips will need a regeneration.

## License

[MIT](LICENSE) © 2026 web3anand
