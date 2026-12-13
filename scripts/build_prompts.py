#!/usr/bin/env python3
"""Assemble Flow prompts from a story spec, so locks and timings are always exact.

  build_prompts.py story.json -o out/

Writes into the output folder:
  prompts.md     one Flow prompt per 8 s clip, grouped into Flow videos (paste into Flow)
  voice.md       the ElevenLabs line for every clip, same numbering (generate one file per line)
  timeline.csv   clip and voice file names with start and end times for your editor
  subs.srt       estimated subtitles (one cue per clip line, words spread over the line)

Why a builder: character locks must be copied word for word, shot times must add
up to the clip length, and the continuity ledger (STATE) must carry forward. Doing
that by hand is where mistakes creep in.

Spec shape (see examples/story.json):
{
  "title": "...",
  "clip_len": 8, "clips_per_video": 4,
  "look":   {"full": "...", "short": "..."},
  "negative": "...",
  "characters": {"KEEPER": {"full": "...", "short": "..."}},
  "scenes":   {"lamp_room": {"place": "...", "palette": "...", "light": "..."}},
  "videos": [ {"clips": [ {
      "narration": "...",            # words spoken during the clip (for you, not sent to Flow)
      "scene": "lamp_room",
      "characters": ["KEEPER"],
      "state": {"time": "night"},    # only keys that CHANGE; the rest carry over
      "change": "weather: storm -> eye of storm",   # required when a state key changes
      "continue": "what carries over from the last frame",   # extend clips
      "seed": "start frame description",                     # first clip of videos 2+
      "ends_on": "last frame in one sentence",
      "shots": [ {"dur": 1.5, "size": "WS", "angle": "low angle", "lens": "24mm",
                  "action": "...", "move": "slow push in", "light": "...", "sfx": "..."} ]
  } ]} ]
}
"""
import argparse
import json
import os
import re
import sys

DEFAULT_NEGATIVE = (
    "no text, letters, numbers, measurements, labels, logos or watermarks; no film border or sprocket holes; not photoreal; "
    "no extra fingers or limbs, no morphing faces, no flicker, no change of costume, props or light direction between shots"
)
AUDIO_RULE = "No speech, no narration, no singing, no music."
STRICT_RULE = (
    "STRICT: show only what is named here. No extra people, hands, animals, objects, signs, text or light sources; each prop exists once. "
    "No effects unless a shot or the LIGHT PLAN names them: no flares, light leaks, sparkles, particles, smoke, fog, rays, glows, glitches or overlays. "
    "Fast camera moves only where a shot names them. Real-world physics."
)


def build(spec):
    clip_len = float(spec.get("clip_len", 8))
    per_video = int(spec.get("clips_per_video", 4))
    look = spec["look"]
    neg = spec.get("negative", DEFAULT_NEGATIVE)
    chars = spec.get("characters", {})
    scenes = spec["scenes"]

    out = [f"# {spec.get('title', 'Prompts')}", ""]
    errors = []
    state = {}
    n = 0
    for vi, video in enumerate(spec["videos"], 1):
        seen = set()
        if len(video["clips"]) > per_video:
            errors.append(f"V{vi}: {len(video['clips'])} clips, Flow allows {per_video} per video")
        for ci, clip in enumerate(video["clips"], 1):
            n += 1
            first = ci == 1
            t0 = (ci - 1) * clip_len
            label = f"V{vi} C{ci}"
            state = {**state, **clip.get("state", {})}
            if first and vi == 1 and not clip.get("state"):
                errors.append(f"{label}: first clip needs a full STATE")

            # shots
            total = round(sum(s["dur"] for s in clip["shots"]), 2)
            if abs(total - clip_len) > 0.011:
                errors.append(f"{label}: shot durations add up to {total}, expected {clip_len}")
            shot_lines, t = [], 0.0
            for i, s in enumerate(clip["shots"], 1):
                a, b = t, t + s["dur"]
                t = b
                line = (f"SHOT {i} ({a:.1f} to {b:.1f}s) [{s['size']} | {s['angle']} | {s['lens']}]: "
                        f"{s['action'].rstrip('.')}. MOVE: {s['move'].rstrip('.')}. "
                        f"LIGHT: {s['light'].rstrip('.')}. SFX: {s['sfx'].rstrip('.')}.")
                shot_lines.append(line)

            # characters: full lock the first time they appear in a video, short after that
            names = clip.get("characters", [])
            char_lines = []
            for nm in names:
                if nm not in chars:
                    errors.append(f"{label}: unknown character {nm}")
                    continue
                form = "full" if (nm not in seen) else "short"
                seen.add(nm)
                char_lines.append(f"{nm}: {chars[nm][form]}")

            shots_txt = " ".join(f"{x['action']} {x['light']} {x['sfx']}" for x in clip["shots"]).lower()
            uses_lightning = bool(re.search(r"lightning|flash", shots_txt))
            names_sc = clip["scene"] if isinstance(clip["scene"], list) else [clip["scene"]]
            sc_list = [dict(scenes[x]) for x in names_sc]
            if not uses_lightning:
                # generators add bolts whenever the plan mentions lightning, so drop the slot from clips that do not use it
                for x in sc_list:
                    x["light"] = re.sub(r"\s*LIGHTNING:[^.]*\.", "", x["light"])
            head = f"Vertical 9:16, 24 fps, {clip_len:g} seconds, multi-shot cinematic sequence, hard cuts between shots."
            if first and vi > 1:
                if not clip.get("seed"):
                    errors.append(f"{label}: new video needs a 'seed' (the start frame / opening situation)")
                head += f"\nNEW VIDEO. Start frame: {clip.get('seed', '')}. Same story world as before; everything below is the full lock."
            elif not first:
                if not clip.get("continue"):
                    errors.append(f"{label}: extend clip needs 'continue'")
                head += (f"\nCONTINUE directly from the last frame of the previous clip: {clip.get('continue', '')}. "
                         "Same characters, same look, same light direction.")

            style = look["full"] if first else look["short"]
            block = [head, "", f"STYLE: {style}"]
            if char_lines:
                block.append("CHARACTERS: " + " | ".join(char_lines))
            scale_bits = [f"{nm} is {chars[nm]['height']}" for nm in names if nm in chars and chars[nm].get("height")]
            anchors = [x["scale"] for x in sc_list if x.get("scale")]
            if scale_bits or anchors:
                block.append("PROPORTIONS (never drawn as text or marks): " + "; ".join(scale_bits + [a.rstrip(".") for a in anchors])
                             + ". Every character keeps this size against the set in every shot.")
            block.append("SCENE: " + " / ".join(x["place"].rstrip(".") for x in sc_list) + ". Palette: "
                         + " / ".join(x["palette"].rstrip(".") for x in sc_list) + ".")
            if len(sc_list) == 1:
                block.append(f"LIGHT PLAN: {sc_list[0]['light']}")
            else:
                block.append("LIGHT PLAN: " + " || ".join(f"({n}) {x['light']}" for n, x in zip(names_sc, sc_list)))
            block.append("")
            block.extend(shot_lines)
            block.append("")
            block.append(STRICT_RULE)
            block.append(f"AUDIO: sound effects only, exactly as listed in each shot. {AUDIO_RULE}")
            extra = "" if uses_lightning else "; no lightning bolts or lightning flashes in this clip"
            block.append(f"NEGATIVE: {neg}{extra}.")

            mode = "NEW VIDEO" if first else "EXTEND"
            out.append(f"## {label} | {t0:g}-{t0 + clip_len:g}s | {mode}")
            out.append(f"Narration: \"{clip.get('narration', '')}\"")
            out.append("STATE: " + "; ".join(f"{k}={v}" for k, v in state.items()))
            out.append(f"CHANGE: {clip.get('change', 'none')}")
            out.append(f"Ends on: {clip.get('ends_on', '')}")
            out.append("")
            out.append("```")
            out.append("\n".join(block))
            out.append("```")
            out.append("")
    return "\n".join(out), errors


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_voice(spec, out, max_words, wps):
    """ElevenLabs lines, editor timeline and estimated subtitles, all on the same 8 s grid."""
    clip_len = float(spec.get("clip_len", 8))
    lead = 0.15
    voice = spec.get("voice", {})
    lines = [f"# Voice-over for ElevenLabs: {spec.get('title', '')}", "",
             f"Voice: {voice.get('description', 'calm, slightly rough storyteller')}. "
             f"Settings: {voice.get('settings', 'stability about 50, similarity about 75, style low, speed 1.0')}.",
             "Generate ONE file per line below and name it exactly as shown (v01.mp3, v02.mp3 ...).",
             f"Each line must fit inside its {clip_len:g} s clip. Then run: python3 scripts/fit_voice.py voice/ -o voice_synced.wav",
             "fit_voice.py puts every line at the start of its clip, so voice and picture stay in sync.", ""]
    rows = ["clip,flow_video,flow_range,video_file,voice_file,start,end,narration"]
    srt, errors, k, cue = [], [], 0, 1
    for vi, video in enumerate(spec["videos"], 1):
        for ci, clip in enumerate(video["clips"], 1):
            k += 1
            text = " ".join(clip.get("narration", "").split())
            wc = len(text.split())
            start = (k - 1) * clip_len
            est = wc / wps
            if wc > max_words:
                errors.append(f"V{vi} C{ci}: voice line has {wc} words (max {max_words}, about {clip_len - 0.5:g} s). Move words to the next clip")
            note = f"about {est:.1f} s" + ("  (long: may need slight speed-up)" if est > clip_len - 0.6 else "")
            lines.append(f"## v{k:02d}.mp3  |  clip {k}  |  Flow video {vi}, {(ci - 1) * clip_len:g}-{ci * clip_len:g} s  |  {wc} words, {note}")
            lines.append("```")
            lines.append(text)
            lines.append("```")
            lines.append("")
            rows.append(f'{k},{vi},{(ci - 1) * clip_len:g}-{ci * clip_len:g},clip{k:02d}.mp4,v{k:02d}.mp3,{start:g},{start + clip_len:g},"{text}"')
            words = text.split()
            if words:
                per = min(est, clip_len - 0.4) / len(words)
                for g in range(0, len(words), 3):
                    a = start + lead + g * per
                    b = start + lead + min(g + 3, len(words)) * per
                    srt.append(f"{cue}\n{srt_time(a)} --> {srt_time(b)}\n{' '.join(words[g:g + 3]).upper()}\n")
                    cue += 1
    open(os.path.join(out, "voice.md"), "w").write("\n".join(lines))
    open(os.path.join(out, "timeline.csv"), "w").write("\n".join(rows) + "\n")
    open(os.path.join(out, "subs.srt"), "w").write("\n".join(srt))
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default="out", help="output folder")
    ap.add_argument("--max-words", type=int, default=21, help="most words a voice line may have (about 7.5 s)")
    ap.add_argument("--wps", type=float, default=2.7, help="speaking pace for estimated subtitles")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    text, errors = build(spec)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "prompts.md"), "w").write(text)
    errors += write_voice(spec, a.out, a.max_words, a.wps)
    for e in errors:
        print("ERROR:", e)
    print(f"Wrote {a.out}/prompts.md, voice.md, timeline.csv, subs.srt" + (f" with {len(errors)} error(s)" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
