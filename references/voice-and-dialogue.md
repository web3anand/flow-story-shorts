# Voice, dialogue and captions

The film has one narrator and, when the story needs it, short lines spoken by the characters.
Every line belongs to one 8 s clip and has an exact start second, so voice, picture, lips and
captions all line up.

## Writing lines
- Script format: plain text is the narrator; `NAME: text` on its own line is dialogue by that character.
- Dialogue is short: 1 to 8 words. A line the viewer must hear clearly gets its own beat, not a race against narration.
- Narration says what we cannot see; dialogue is what the character would actually say aloud. Never both saying the same thing.
- At most two or three dialogue lines in a 60 s Short. More turns it into a scene, which Flow cannot keep consistent across clips.
- The speaker must be on screen in a medium or close shot (MS, MCU, CU or OTS) while speaking. The builder checks this.
- Timing: `split_script.py` estimates speaking time from words (3 per second) plus pauses at punctuation (0.3 s at a full stop, 0.15 s at a comma), and keeps every clip under about 7.6 s of speech. Use `"at": seconds` on a line in story.json to place it exactly (for example on the shot where the character turns).

## Voices
Give every speaker an entry in story.json `voices`:
```json
"KEEPER": {"description": "tired, frightened man in his late fifties, low rough whisper",
           "settings": "stability about 40, similarity about 75, style medium, speed 1.0",
           "caption": "#FFFFFF"}
```
- Use the same ElevenLabs voice and settings for a character in every line, every film.
- Narrator: calm and steady. Characters: more stability variation is fine, but keep speed at 1.0; fit_voice.py handles timing.

## ElevenLabs: one paste per voice
`voice.md` has one block per voice with all of that voice's lines, separated by `<break time="1.5s" />`.
Paste the block, generate once, download as `narrator.mp3`, `keeper.mp3` ... (the name shown in voice.md).
`fit_voice.py` finds the long pauses, cuts the file back into its lines in order, and places every line at its second.
- Use a model that supports break tags. If a model ignores them or reads them aloud, generate the lines one by one instead (`L001_narrator.mp3` ..., listed at the end of voice.md). Both styles can be mixed per voice.
- If fit_voice.py warns that the pauses between lines are not clearly longer than pauses inside lines, listen to the report order or switch that voice to line-by-line files.
- If it says a line is too long for its place, cut words from that line in story.json and rebuild. Do not raise the ElevenLabs speed.

## Lip sync
Two modes, set with `"dialogue_mode"` in story.json:

| Mode | What happens | Use when |
|---|---|---|
| `elevenlabs` (default) | The speaking shot gets "NAME's mouth moves as if speaking from a to b s of this shot, no sound". The ElevenLabs line plays at exactly that time | You want the same character voice in every film, and the narrator and characters mixed by you |
| `flow` | The speaking shot gets `NAME says, in a <voice> voice: "line"` and the AUDIO rule lets Flow speak only those lines | You want Flow's own lip-synced speech for a short line and accept that the voice may differ between clips |

In `elevenlabs` mode the mouth opens and closes at the right time but does not shape the exact words. For short lines in a stylized look that reads as sync. For a close-up on a long line, run that one clip through a lip-sync tool with the ElevenLabs file, or switch that film to `flow` mode.

## Captions
- `subs.srt` (from build_prompts.py) is estimated; `subs_synced.srt` (from fit_voice.py) uses the real length of every line and is the one to burn in.
- Three words per caption, each word timed by its length inside its line, so captions follow the speech.
- One colour per speaker: narrator yellow, then white, light blue and others (set `caption` per voice to change).
- Captions sit low in the frame, clear of faces. Burn them in with `assemble.py --subs`, or import the .srt in your editor.
