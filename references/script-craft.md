# Script craft for 50 to 70 second Shorts

Budget: every 8 s clip holds at most about 7.6 s of speech (narration plus any dialogue). Speaking time is
estimated from words (3 per second) plus pauses at punctuation, so choppy lines with many full stops cost more.
A 64 s Short (8 clips, two Flow videos) usually holds 130 to 150 words. Never under 50 s or over 72 s.
Run `scripts/split_script.py` on every draft: it shows the clip count and every line in each clip.

Format: plain text is the narrator; a line starting `NAME:` is dialogue (see voice-and-dialogue.md).

## Structure (60 s)
| Beat | Clips (8 s each) | Job |
|---|---|---|
| Hook | 1 | A contradiction or an impossible fact. A picture, not a topic |
| Setup | 2 | Who, where, the ordinary world, one concrete detail |
| Escalation | 3 to 5 | Three beats, each stranger or costlier than the last |
| Turn | 6 to 7 | The thing that changes the meaning of what we saw |
| Landing | 8 | One line that stays in the head. No moral lecture |

## Setting
Pick the place, era and culture that make the story's hook work best, and change it between films. A user's own location or nationality is not a default. Names, clothes, food and architecture follow from the chosen setting and stay consistent within the film.

## Rules
- One sentence, one picture. If a sentence cannot be drawn, rewrite it or cut it.
- Concrete nouns and verbs. Cut "very", "suddenly", "little did he know", all filler openers.
- Short sentences. Vary length once or twice for rhythm. Read it aloud: if you run out of breath, split it.
- Numbers and names only when they add dread or clarity. Spell numbers as words.
- Never explain the twist. Show the consequence and stop.
- Each sentence ends where a visual cut can land (the planner uses punctuation as cut points).
- Real stories: verify names, dates, places, outcome with a source, mark legend as legend ("legend says"), never invent quotes as real. Original fiction: say it is fiction.
- Story logic first: run section 5 of `physics-logic.md` before the user sees the script.

## Self check (silently, rewrite until all pass)
1. Does the first sentence create a question the viewer needs answered?
2. Can every sentence be shown as one clear image?
3. Does it escalate in at least three distinct steps?
4. Is there a turn that recolours earlier lines?
5. Does the last line land without explaining itself?
6. Does split_script.py give 6 to 9 clips, with no Flow video holding a single clip?
7. Does any sentence need text on screen to make sense? (Remove it.)

## Voice-over note for the user
Use voice.md: one paste per voice (narrator.mp3, hero.mp3 ...), same voice and settings every time. If fit_voice.py says a line is too long, cut words from that line; do not raise the speed setting.
