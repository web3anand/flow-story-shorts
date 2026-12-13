# Voice for ElevenLabs: The Key (keyframe-mode sample, original fiction)

ONE PASTE PER VOICE. For each voice below: choose the voice, set the settings, paste the whole block, and download one file named as shown (narrator.mp3, hero.mp3 ...). The pauses between lines let fit_voice.py cut the file back into lines and place every line at its exact second.
Use an ElevenLabs model that supports break tags. If a model reads them aloud or ignores them, use the line-by-line files at the end instead.

## NARRATOR  ->  narrator.mp3   (2 lines)
Voice: calm, low male storyteller. Settings: stability about 50, similarity about 75, style low, speed 1.0.
```
The last gas station before the desert. He only stopped for water.
<break time="1.5s" />
He took it anyway. He never asked which door it opened.
```

## ATTENDANT  ->  attendant.mp3   (1 line)
Voice: dry, slow old woman. Settings: stability about 60, similarity about 75, style low, speed 0.95.
```
Nobody comes back for that key.
```

## Line by line (alternative)
One file per line, named exactly as shown.

- `L001_narrator.mp3`   clip 01, at 0.15 s   NARRATOR: The last gas station before the desert. He only stopped for water.
- `L002_attendant.mp3`   clip 02, at 11.00 s   ATTENDANT: Nobody comes back for that key.
- `L003_narrator.mp3`   clip 03, at 16.15 s   NARRATOR: He took it anyway. He never asked which door it opened.

Then run: `python3 scripts/fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav`
