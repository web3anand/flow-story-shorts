# Voice for ElevenLabs: The Keeper's Log (sample, original fiction)

ONE PASTE PER VOICE. For each voice below: choose the voice, set the settings, paste the whole block, and download one file named as shown (narrator.mp3, keeper.mp3 ...). The pauses between lines let fit_voice.py cut the file back into lines and place every line at its exact second.
Use an ElevenLabs model that supports break tags. If a model reads them aloud or ignores them, use the line-by-line files at the end instead.

## NARRATOR  ->  narrator.mp3   (9 lines)
Voice: calm, slightly rough male storyteller, low and unhurried. Settings: stability about 50, similarity about 75, style low, speed 1.0.
```
Every lighthouse keeper keeps a log. Tomas Hale kept his for nineteen winters.
<break time="1.5s" />
On the night of the great storm, he climbed the stairs to light the lamp. The log was already open.
<break time="1.5s" />
His handwriting. His ink, still wet. Tonight's entry read: the light will fail at midnight.
<break time="1.5s" />
Do not go outside. He checked the clock. Eleven forty. He laughed. Then lightning struck the tower.
<break time="1.5s" />
For one white second he saw the sea below, and a small boat with no one aboard. Its lantern was lit.
<break time="1.5s" />
Then the lamp died. In the dark, he heard knocking from the stairs below.
<break time="1.5s" />
He remembered the line he had skipped. If you hear knocking, it is not me.
<break time="1.5s" />
At dawn, the room was empty.
<break time="1.5s" />
One new line: thank you for opening the door.
```

## KEEPER  ->  keeper.mp3   (1 line)
Voice: tired, frightened man in his late fifties, low rough whisper. Settings: stability about 40, similarity about 75, style medium, speed 1.0.
```
Who's there?
```

## CAPTAIN  ->  captain.mp3   (1 line)
Voice: firm, calm woman in her forties calling out across a room. Settings: stability about 55, similarity about 75, style low, speed 1.0.
```
Hale?
```

## Line by line (alternative)
One file per line, named exactly as shown.

- `L001_narrator.mp3`   clip 01, at 0.15 s   NARRATOR: Every lighthouse keeper keeps a log. Tomas Hale kept his for nineteen winters.
- `L002_narrator.mp3`   clip 02, at 8.15 s   NARRATOR: On the night of the great storm, he climbed the stairs to light the lamp. The log was already open.
- `L003_narrator.mp3`   clip 03, at 16.15 s   NARRATOR: His handwriting. His ink, still wet. Tonight's entry read: the light will fail at midnight.
- `L004_narrator.mp3`   clip 04, at 24.15 s   NARRATOR: Do not go outside. He checked the clock. Eleven forty. He laughed. Then lightning struck the tower.
- `L005_narrator.mp3`   clip 05, at 32.15 s   NARRATOR: For one white second he saw the sea below, and a small boat with no one aboard. Its lantern was lit.
- `L006_narrator.mp3`   clip 06, at 40.15 s   NARRATOR: Then the lamp died. In the dark, he heard knocking from the stairs below.
- `L007_keeper.mp3`   clip 06, at 45.60 s   KEEPER: Who's there?
- `L008_narrator.mp3`   clip 07, at 48.15 s   NARRATOR: He remembered the line he had skipped. If you hear knocking, it is not me.
- `L009_narrator.mp3`   clip 08, at 56.15 s   NARRATOR: At dawn, the room was empty.
- `L010_captain.mp3`   clip 08, at 59.40 s   CAPTAIN: Hale?
- `L011_narrator.mp3`   clip 08, at 60.10 s   NARRATOR: One new line: thank you for opening the door.

Then run: `python3 scripts/fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav`
