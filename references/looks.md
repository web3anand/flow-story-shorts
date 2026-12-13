# Look presets

Pick one look per film and never mix. Each has a FULL lock (first clip of every Flow video) and a SHORT lock (extension clips). The exact text lives in `presets/looks.json`; copy it into story.json `look`.

Every look must say how lines, surfaces, colour and exposure are drawn. Never name a studio, film, show, game or artist. Do not use film-stock words (35mm, frame grab, scratches): Flow draws the film strip.

## F. Painted cinematic 2D (DEFAULT since v5)  (`v5-painted-cinematic`)
Painted cinematic 2D: clean thin ink lines, rounded characters with soft painted volume, richly painted deep environments, golden-hour cinematic light, camera always moving. Built from measurements of a strong reference Short (low ink density, soft volume shading, 96% of frames in camera motion, about 3 s shots).

- full: hand-drawn 2D animated feature film, cinematic and polished: clean thin confident ink outlines; characters with rounded appealing forms and real volume, painted in two to three soft tones with warm light and cool shadow on skin and cloth, rosy cheeks, expressive eyes with bright catchlights; richly painted, highly detailed environments with real depth, atmospheric perspective and soft haze in the distance; cinematic lighting with a strong warm key, cool coloured shadows, glowing rim light and gentle bloom on bright areas; shallow depth of field with soft foreground and background blur; high-key and saturated, never murky; not 3D render, not photoreal, not anime, not flat vector
- short: polished hand-drawn 2D feature film: clean thin ink lines, rounded characters with soft painted volume, warm key and cool shadows, rim light, richly painted deep backgrounds with haze, shallow depth of field; not 3D, not photoreal

Characters in this look: rounded, appealing shapes with clear volume (heads, cheeks, hands), soft two- to three-tone shading, expressive eyes with catchlights, readable silhouettes; keep the caricature to one or two features, not the whole face. Light plans name the cinematic effects they want (light shafts through trees or windows, dust in sunbeams, bloom on bright sky, haze layers), so the STRICT line allows them.

## E. Rough hand-inked caricature with cinematic light (v4)  (`v4-rough-ink`)
Rough hand-inked caricature with bright cinematic light. Closest measured match to the reference (brightness, flat shading, camera energy with fx.py).

- full: hand-drawn 2D animated film with a rough hand-made finish: scratchy black ink outlines of uneven weight with dry-brush ends, cross-hatching and short ink strokes on skin, hair, cloth folds and shadows, flat colour with gouache brush texture and paper grain on every surface, angular caricature faces with huge noses and small eyes, salmon-pink skin with a hatched red blush, bright saturated colour, shadows blue or purple never black, loosely painted backgrounds, animated on twos; not 3D, not clean vector, not photoreal
- short: rough hand-inked 2D: scratchy uneven outlines, cross-hatching on skin and cloth, gouache brush texture and paper grain, angular caricature faces, bright saturated colour, coloured shadows; not clean vector, not 3D

## D. Flat hard-edge caricature  (`v3-flat-ink`)
Flat hard-edge caricature. Flat shading matched the reference but read clean and soft (half the ink and hatching).

- full: hand-drawn 2D animated film: completely flat colour with no gradients or soft shading, hard-edged angular caricature faces built from simple triangles and rectangles, very thick even black ink outlines, few lines inside faces, flat salmon-pink skin with a flat red blush patch, huge noses, small eyes, bright saturated high-key colour (night is bright blue mid-tones, never murky black), simple painted backgrounds, animated on twos; not 3D, not photoreal, not anime
- short: flat hand-drawn 2D, no gradients on skin, hard-edged angular caricature faces, thick even ink outlines, few face lines, flat blush patch, saturated colour; not 3D, not photoreal

## B. Hand-drawn 2D ink  (`v2-ink-2d`)
First hand-drawn look. Drawn, but faces came out soft and airbrushed.

- full: hand-drawn 2D animated film, indie graphic-novel look: thick wobbly black ink outlines, flat cel-shaded colour, grainy gouache paper texture, painted hazy backgrounds, caricatured characters with exaggerated noses, ears, jaws and hands, salmon-pink skin with red cheeks, bold warm-against-cool colour, glowing rim light, animated on twos; not 3D, not CGI, not photoreal, not anime
- short: hand-drawn 2D ink-line film, thick wobbly black outlines, flat cel-shaded colour, gouache grain, caricatured salmon-pink characters, rim-lit silhouettes; not 3D, not photoreal

## A. Painterly stylized 3D  (`v1-painterly-3d`)
Painterly stylized 3D. Flow rendered it as near-photoreal CGI; backgrounds strong, character scale drifted.

- full: a moody stylized 3D animated film, full-bleed, no film border; mature painterly 3D characters with simplified sculpted forms and visible brush-stroke texture (not Pixar, not photoreal); hand-painted smudgy low-detail surfaces, heavy visible film grain, soft halation on bright lights; muted green-grey tint; underexposed, 70% of the frame in deep shadow, one dominant light, subject silhouetted against the brightest area; low camera, dark negative space
- short: moody painterly stylized 3D film, full-bleed, no film border, brush texture, not photoreal, heavy grain, muted green-grey tint, 70% deep shadow, one dominant light, soft halation

## What the tests taught
- Flow pulls toward photoreal. Strong graphic wording (thick ink lines, flat colour, caricature) holds; soft wording (stylized, painterly 3D) does not.
- A strong graphic style also hides small scale and anatomy slips that a realistic picture exposes.
- Soft faces come from gradients and clean even lines. Ask for no gradients on skin, scratchy uneven outlines and hatching.
- Bright does not mean flat: one strong motivated key, glowing rims, bloom on practicals, coloured shadows.
- Measure a new look against a reference with `scripts/compare_style.py` (brightness, soft %, ink %, hatch %).
- If a look still drifts, make a still in the look first (image tool) and start the Flow video from it.
