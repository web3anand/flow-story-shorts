# Working with Google Flow: keyframe mode and extend mode

## Keyframe mode (default)
Every clip is one Flow **Frames to Video** generation between two still images made in **Nano Banana Pro**.
1. Make the keyframes (keyframes.md): K00 is the film's first frame; K01 is the end of clip 1 and the start of clip 2; and so on. Each keyframe prompt carries the full description of every person, prop and place in it; each keyframe after K00 attaches only the previous keyframe, which carries the faces forward.
2. Check every keyframe against the previous ones (faces, sexes, ages, clothes, props, light direction) and redo any that drift. This costs image credits, not video credits.
4. In Flow, Frames to Video: for clip N attach K(N-1) as the start frame and K(N) as the end frame, paste the prompt, generate 8 s.
5. Run `review_clips.py --keyframes`: it compares each clip's first and last frames with its keyframes and flags clips that drifted.

Why it is the default: a seam is the same image on both sides, so nobody can be swapped at a cut, and there is no 32 s extension chain to drift (Veo 3.1 Fast also supports first-and-last frames but not Extend).
Rules that make the bridge work:
- Keep the same people, place and light in both frames of a clip. Bridging an entrance or exit often fails; change people at clip boundaries. The builder warns.
- 1 to 4 shots per clip. The first shot has the start frame's framing and the last shot the end frame's framing; the builder warns when they differ.
- Write `ends_on` like a still photo: who, where, pose, which hand holds what, framing. It becomes a keyframe prompt.
- Fast energy goes into the cuts between clips and into `fx.py`, not into many cuts inside one clip.

## Extend mode
Used when story.json has `"mode": "extend"`.

### The rule
One Flow video is built from 8 second clips and can be extended up to 32 seconds:

| Clip | Range in that video | How it is made |
|---|---|---|
| 1 | 0-8 s | new video, full prompt |
| 2 | 8-16 s | extend clip 1 |
| 3 | 16-24 s | extend clip 2 |
| 4 | 24-32 s | extend clip 3 |

For a longer Short, start a NEW video for the next 32 s and repeat. A 60 s Short is Video 1 (0-32 s) plus
Video 2 (32-64 s, of which the last clip is trimmed). A 70 s Short still fits in two videos; beyond 64 s a
third video starts with only a few seconds, so trim the script instead. `split_script.py` does this split and
tells you if one trim saves a whole generation.

Verify in your own Flow version that the 8 s clip length and the 32 s extension cap still hold; both are
product limits that can change. The tools take `--clip-len` and `--clips-per-video` if they do.

### Extending (clips 2 to 4)
The generator sees the previous clip, so continuity of faces, costume and place comes mostly for free.
Do not lean on that. Each extension prompt still:
- starts with `CONTINUE directly from the last frame of the previous clip:` and one sentence saying what carries over (pose, place, light, props)
- repeats the SHORT style lock and the SHORT character locks of characters on screen
- repeats the full light plan (light drifts first)
- states the STATE changes in CHANGE (lamp died, match struck) so they are intended, not accidents

### New video (the seam, clip 5 onwards)
A new video has no memory. Treat it as a fresh generation:
- the prompt uses the FULL style lock and the FULL character locks, word for word
- give it a **start frame**: save the last frame of the previous video (`review_clips.py` writes `clipNN_last.jpg`) and use it as the starting image if your Flow version allows an image start; otherwise describe it in the `seed` field ("start frame: ...")
- plan the seam as a **hard cut**: end the previous video on a held or simple frame, open the new one on an establishing or detail shot of the next idea. The picture never needs to match mid-action across the seam
- keep the STATE ledger: weather, time, lamp, held props and key light must be the same in the first frame of the new video unless CHANGE says otherwise
- aim the seam at a clause or sentence boundary. The planner tells you where the nearest sentence end falls

### Clip ends (where people swap)
The last frame of a clip is what the next extension starts from; if it is unclear, the generator guesses and swaps people.
- End every clip on a steady shot of at least 1.2 s. The builder warns otherwise.
- Never let a character first appear in a clip's last shot unless that shot is held at least 2.5 s. The builder warns otherwise.
- The builder writes into every extension who is on screen in the cut frame, with their sex and age.
- Prefer ending on one person or on an object, not on a crowd or a two-shot in motion.

## Reference sheets (optional, `"reference_sheets": true`)
Off by default: the full descriptions plus the previous keyframe usually hold faces, and sheets add steps. Turn them on for a series or when faces still drift. Text alone can drift: faces, costumes, props and sets change between Flow videos. `build_prompts.py` writes `refs.md` with one image prompt per character (turnaround sheet: front, three-quarter, side, back, three expressions), a cast lineup (everyone side by side at true heights), one sheet per prop (front, side, three-quarter) and one empty plate per location, all in the film's look.
1. Generate them in your image tool (or Flow's image mode). Regenerate until each matches the look and the character sheet exactly: the video is never more consistent than its references.
2. For clip 1 of every Flow video, attach the sheets of the characters in that clip and the plate of its location (as ingredients/reference images, or use the plate as the start frame). prompts.md lists them on the `Attach:` line.
3. Extensions (clips 2 to 4) continue from the previous clip and carry the references on.
4. Keep the reference images for the whole series: the same character sheet means the same face in every episode.

## Lessons from the first Flow tests
- A 508 and a 580 word prompt were both followed shot for shot: length was not the problem.
- Camera sizes, angles, lenses and the rack focus all landed.
- The look did not: output was photoreal CGI with film-strip borders. Fixed by the new look lock and the reference pack.
- The generator added a lightning bolt in a clip whose light plan only mentioned lightning as an option. The builder now strips unused LIGHTNING slots and forbids bolts.
- "Laugh dies, smile fading" produced a broad grin. Emotion words are now flagged: describe eyes, brow and mouth.
- "No readable marks" on book spines still produced gilt lettering. Say "smooth blank spines, no lettering or gilding".
- A silhouette was asked for and a fully lit man appeared. Say "lit only from behind, no face or coat detail visible".
- A hand reached into a shot that named only books. The STRICT line now forbids unnamed hands and people.

## Prompt length
Aim for 500 to 800 words per clip; prompts up to about 850 words played in full in Flow tests. First clips of a video (full locks) run longest. If a prompt passes 650 words, trim shot actions first, then scene light, last the locks. The linter warns at 820 and errors at 900 (789 and 850 word, two-character prompts were followed shot for shot in Flow).

## What to do when a clip fails
1. Regenerate with the same prompt once (generation is random).
2. If it fails the same way, apply a fix pattern from `physics-logic.md` and regenerate.
3. If a clip in the middle of a video is bad, regenerate it and every extension after it (they inherit the problem), or cut it and treat the next clip as a hard cut if the story allows.
4. Never extend from a bad last frame: save a good frame and start a new video from it.

## Naming and files
Name clips `clip01.mp4` ... in story order (not generation order). Name voice files as voice.md shows (`narrator.mp3`, `hero.mp3` ..., or `L001_narrator.mp3` ... line by line); `fit_voice.py` places every line at its exact second. `review_clips.py` and `assemble.py` read clips in name order.

## Audio
Flow's own sound effects are useful: keep them quiet under the voice (`assemble.py --keep-clip-audio 0.5`). Prompts forbid speech and music from the generator so the voice-over and the music bed stay clean. The one exception is `flow` dialogue mode (see voice-and-dialogue.md), where Flow may speak only the dialogue written in the shots.

## Credits
The generation cost grows with every regeneration. Run the linter before generating, review each video's clips as soon as they finish, and fix a video before starting the next.
