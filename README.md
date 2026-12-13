# Flow Story Shorts

**Turn a script or a story idea into a 50–70 second vertical Short made with Google Flow, with an ElevenLabs voice-over that lines up with the picture exactly.**

Flow Story Shorts is a [Claude](https://claude.ai) skill plus a small set of Python tools. You give it a script (or just an idea); it gives you copy-paste-ready Flow prompts, one ElevenLabs voice line per clip, an editor timeline and subtitles. After you generate the clips, it reviews them for physics and continuity mistakes and assembles the final video.

---

## Features

| | |
|---|---|
| **Built for Flow's limits** | Four 8 s clips per Flow video (0–8, 8–16, 16–24, 24–32 s), then a new video for the next 32 s |
| **Exact voice sync** | One voice line per 8 s clip; each line is placed at the start of its own slot, and every clip is cut to exactly 8.00 s |
| **Consistent characters** | 12-point character sheets, locks copied word for word into every prompt, heights described relative to the set |
| **Cinematic look** | Rough hand-inked caricature style, motivated lighting (key, rim, practicals, bloom), varied camera with whips, snap zooms and orbits |
| **Strict prompts** | Nothing appears that the prompt does not name: no extra hands, signs, props, effects or on-screen text |
| **Physics and logic checks** | A prompt linter before generating and a clip reviewer after, with a continuity ledger for props, light and weather |
| **Finishing tools** | Assembly with subtitles, post camera effects (punch-in, whip, roll, shake) and style measurement against a reference video |

## How it works

```
script or idea
   │  split_script.py      one narration line per 8 s clip, grouped into Flow videos
   ▼
story.json                 look, characters, scenes, light plans, shots per clip
   │  build_prompts.py     → prompts.md · voice.md · timeline.csv · subs.srt
   │  lint_prompts.py      structure, camera, light, strict rules, physics, logic
   ▼
Google Flow  ──►  clip01.mp4 … clipNN.mp4
ElevenLabs   ──►  v01.mp3 … vNN.mp3
   │  fit_voice.py         every line onto its 8 s slot → voice_synced.wav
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

Claude follows `SKILL.md`: writes or splits the script, builds and checks the prompts, and hands you `prompts.md` and `voice.md`.

### With the tools directly
Requirements: Python 3.9+, [ffmpeg](https://ffmpeg.org) built with libass, and:

```bash
pip install -r requirements.txt
```

```bash
# 1. Split the script into one line per 8 s clip
python3 scripts/split_script.py examples/script.txt -o clips.json

# 2. Build Flow prompts, voice lines, timeline and subtitles from the story file
python3 scripts/build_prompts.py examples/story.json -o out
python3 scripts/lint_prompts.py out/prompts.md --locks examples/story.json

# 3. Generate the clips in Flow and the lines in ElevenLabs, then
python3 scripts/fit_voice.py voice/ -o voice_synced.wav
python3 scripts/review_clips.py clips/ -o review
python3 scripts/assemble.py clips/ --voice voice_synced.wav --subs out/subs.srt -o final.mp4
python3 scripts/fx.py final.mp4 -o final_fx.mp4 --punch 19:0.2:1.2 --whip 32:right
```

**Editing in your own editor instead?** Place `voice_synced.wav` at 0:00 under `clip01.mp4`, `clip02.mp4` … and import `subs.srt`. `timeline.csv` lists every clip and voice line with its start and end time.

## Outputs

| File | Use |
|---|---|
| `prompts.md` | One Flow prompt per clip, grouped by Flow video, each in its own code block |
| `voice.md` | One ElevenLabs line per clip with file name, target length and voice settings |
| `timeline.csv` | Clip and voice file names with start and end times |
| `subs.srt` | Estimated captions on the same 8 s grid |

## Repository layout

```
SKILL.md              workflow Claude follows
references/           craft guides: looks, script, characters, lighting, camera, Flow workflow, physics and logic
scripts/              split_script, build_prompts, lint_prompts, fit_voice, review_clips, assemble, fx, compare_style
presets/looks.json    every tested look with notes (rough ink is the default)
examples/             complete sample "The Keeper's Log" (original fiction) and two test scenes
```

## Tested

- Developed against real Google Flow generations; each rule in the guides comes from an observed failure (photoreal drift, invented hands and signs, measurements drawn on screen, soft faces, scale drift, duplicate props).
- Prompts up to about 850 words played in full in Flow.
- End to end on 8 real Flow clips: every cut lands on the 8 s grid within one frame, and each voice line starts 0.15 s into its slot. A 64 s film assembles in about 80 s and post effects take about 40 s on a 2-core machine.

## Limitations

- Flow's 8 s clip length and 32 s extension limit are product limits that may change; the tools accept `--clip-len` and `--clips-per-video`.
- `subs.srt` timing is estimated from word count; use your editor's auto-captions for word-exact timing.
- Generated video still varies run to run; the reviewer flags problems, and some clips will need a regeneration.

## License

[MIT](LICENSE) © 2026 web3anand
