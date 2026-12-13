# Character detail: the 12-point sheet

"Man in a coat" is why AI characters look sloppy. Generators fill every unspecified feature with the
average face. Specific, asymmetric, worn details give each character a distinct identity that holds across
clips. Write one sheet per recurring character before any prompt. One hero and at most two supporting
characters per film.

## The sheet
1. **Age, build, posture** ("lean stooped man of 58"). Height relative to doors and objects if it matters.
2. **Face shape plus ONE asymmetry** (nose broken and healed crooked, one drooping eyelid, a scar through one eyebrow). Asymmetry is what makes a face real.
3. **Skin**: tone, texture, weathering (wind-burned cheeks, pores, sun lines, pallor). Never "smooth".
4. **Eyes**: colour, shape, state (cloudy grey-blue, tired, deep-set).
5. **Hair**: length, colour, condition and direction (thinning, damp, swept back, one grey streak).
6. **Facial hair or marks**: stubble length, freckles, moles, scars.
7. **Hero garment**: cut, material, colour, wear (navy wool peacoat, one button missing, salt stains at the hem, frayed cuffs).
8. **Under layer and collar**: what shows at neck and wrists (cream roll-neck with a darned elbow).
9. **Footwear and gloves**: material and condition.
10. **Signature prop and which hand holds it** (bandaged left thumb, brass pocket watch chain). A prop is a continuity anchor and a story tool.
11. **Silhouette feature**: something readable in pure black (stooped shoulders, hood shape, tall hat, rope over one shoulder). In dark, backlit and lightning shots this is all the viewer sees.
12. **Resting expression and one signature micro-expression** (tired and wary; jaw works when he is lying).

## Identity profile (required): stops face merging and sex swaps
Flow tests showed three failures: two characters given the same face, a character changing sex in the middle of a scene, and people swapping at clip ends. Every character in story.json therefore carries an identity profile:
```json
"sex": "female", "age": 24, "build": "slim", "hair": "one long thick black braid", "colour": "mustard",
"tag": "young slim woman in a faded mustard saree, one long black braid, mole on her left cheek"
```
- Any two characters must differ in at least 3 of sex, age band, build, hair and main colour, and never share the main colour. The builder refuses near-copies.
- Every lock (full, short, tag) says "man" or "woman" (or boy, girl). The builder refuses a lock that does not.
- The age must agree with the words: 55 reads as middle-aged, so do not call that character "old".
- The builder writes "NAME (young woman)" at the first mention in every shot that shows them, a CAST line ("exactly 2 different people: ...; never swap, merge or copy faces") in every clip, and "On screen in that frame: ..." in every extension.
- Pronouns: in a shot where only one person is named, never use a pronoun for someone else ("GUARD looks up at her" can turn the man into a woman). Name the other person or the place. The builder refuses the mismatch.
- With `"reference_sheets": true`, refs.md adds a cast lineup image (everyone side by side at true heights) for clips with more than one person.

## Height and scale (required)
Give every character a `height` in story.json and every scene a `scale` anchor, both IN WORDS, never numbers, and only against things in the same clip (comparing to an absent character can summon them) ("tall and stooped, his head just below the top of a door"; "the bench seat at knee height"). The builder writes a PROPORTIONS line and the linter refuses a clip with characters but no proportions. A Flow test drew "165 cm" and "230 cm" as labels on the picture when numbers were used. In wide shots, say where a head reaches against a fixed object ("his head reaches 90 percent of the door"). Flow tests without this showed characters growing and shrinking against the set between shots.

## Writing the lock
- FULL lock: 70 to 100 words, uses all 12 points. Used word for word in the first clip of every Flow video and the first time a character appears in a video.
- SHORT lock: 25 to 35 words, the identity features only: age, asymmetry, hair, hero garment, one prop. Used in extension clips.
- Put colours on costume items: maximum three main colours per character. Give each character a different dominant colour so they separate in dark scenes.
- Materials beat adjectives: "wool", "oilskin", "brass", "leather" read better than "nice" or "old".
- No beauty words (handsome, beautiful, perfect, stunning). They pull faces toward the generic.
- No brand, actor or character names.
- Side characters: same sheet, shorter, but never fewer than age, build, face feature, hero garment, colour, prop.

## Faces and emotion (no dialogue is generated, so faces carry it)
Say the muscles and the eyes, not the emotion word:
| Emotion | Write |
|---|---|
| Dread | brows pulled up and together, whites visible above the iris, mouth slightly open, stillness |
| Suspicion | one brow lowered, eyes narrowed, chin tucked, slow glance sideways |
| Grief | brow pinched in the middle, eyes glossy, lower lip pressed, slow blink |
| Forced calm | jaw tight, nostrils flare on a slow breath, smile only on the mouth |
| Realisation | eyes widen then drop to the object, micro-pause, breath stops |
Keep mouths closed or breathing unless the character has a dialogue line; the builder adds the timed mouth movement for that shot (see voice-and-dialogue.md). Give every speaking character a `voices` entry with the same voice in every film.

## Hands (the usual failure)
- Give hands one simple job (resting on a rail, holding one prop). No finger-fine tasks (tying, counting, typing).
- Hide hands in pockets or frame above them when the beat does not need them.
- State which hand holds the prop, and keep it the same in every clip (the STATE ledger tracks it).

## Scale and wardrobe continuity
- A character never changes clothes, loses a button, gains a bandage or swaps hands unless the CHANGE note says so.
- Describe a character relative to a fixed object in establishing shots (head height against the doorframe) so scale stays stable.

## Sloppy vs specific
| Sloppy | Specific |
|---|---|
| an old fisherman in a yellow coat | stocky man of 63, round weathered face, left eyelid drooping, white stubble, yellow oilskin coat patched at the right elbow, wool cap pulled low, rope burn scars across both palms |
| a beautiful young woman with dark hair | woman of 27, narrow face, high cheekbones, small gap in her front teeth, black hair cut bluntly at the jaw, charcoal wool coat with a torn pocket, silver ring on her right thumb |
| a scary villain | tall gaunt man of 50, long jaw, one milky eye, shaved head with a healed dent above the left ear, black greatcoat buttoned to the throat, leather gloves, wet shoes |

## Check before using a sheet
Cover the name: could someone pick this character from a line-up of ten? Can you describe the silhouette in black? Is there one asymmetry, one wear detail, one prop? If not, add them.
