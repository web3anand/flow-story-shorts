# Changelog

## 1.0.0 (2026-12-13)

First public release.

- Script or idea to Flow prompts and ElevenLabs voice lines, one line per 8 s clip, in exact sync
- Flow video grouping: four 8 s clips per video, then a new video
- Prompt builder with character locks, word-only proportions, light plans, STRICT and NEGATIVE lines
- Prompt linter for structure, camera variety, lighting, strict rules, physics, logic, numbers and voice length
- Voice fitting, clip review, assembly with subtitles, post camera effects and style comparison tools

### Look development (kept in `presets/looks.json`)
Each look was generated in Flow and measured against a reference Short.
- **v1 painterly 3D**: Flow rendered near-photoreal CGI; character scale drifted.
- **v2 hand-drawn ink**: drawn, but faces soft and airbrushed.
- **v3 flat hard-edge**: shading as flat as the reference, but clean lines read soft.
- **v4 rough ink with cinematic light** (default): scratchy outlines, hatching, bright motivated light.
