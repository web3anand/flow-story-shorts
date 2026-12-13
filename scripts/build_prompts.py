#!/usr/bin/env python3
"""Build every deliverable from one story file, so locks, timings and voices always agree.

  build_prompts.py story.json -o out/

Writes into the output folder:
  shotlist.md    everything to paste, in order: references, then image + clip, image + clip ..., then voices
  refs.md        reference images to make first: a turnaround sheet per character, a cast lineup,
                 a sheet per prop and an empty plate per location, in the film's look
  keyframes.md   (keyframe mode) one Nano Banana Pro prompt per start/end frame: K00, K01 ...
  prompts.md     one Flow prompt per 8 s clip, grouped into Flow videos (paste into Flow)
  voice.md       ElevenLabs text: one single-paste block per voice, plus every line on its own
  lines.json     line manifest (who speaks what, when) used by fit_voice.py
  timeline.csv   clips and voice lines with start and end times for your editor
  subs.srt       estimated captions, coloured per speaker (fit_voice.py writes exact ones)

Spec shape (see examples/story.json):
{
  "title": "...", "clip_len": 8, "clips_per_video": 4,
  "mode": "keyframes",                    # default: start/end frames per clip (Frames to Video); or "extend"
  "dialogue_mode": "elevenlabs",          # or "flow": Flow speaks the dialogue itself
  "look": {"full": "...", "short": "..."},
  "voices": {"NARRATOR": {"description": "...", "settings": "...", "caption": "#FFD400"},
             "HERO":     {"description": "...", "settings": "...", "caption": "#FFFFFF"}},
  "characters": {"HERO": {"full": "...", "short": "...", "height": "in words",
                            "sex": "male", "age": 58, "build": "...", "hair": "...", "colour": "navy",
                            "tag": "lean stooped old man, huge crooked nose, navy coat"}},
  "props": {"lantern": "small brass lantern, glass chimney, wire handle"},
  "scenes": {"hall": {"place": "...", "short": "shorter place for extensions", "palette": "...",
                           "light": "...", "scale": "in words"}},
  "videos": [ {"clips": [ {
      "lines": [ {"speaker": "NARRATOR", "text": "..."},
                 {"speaker": "HERO", "text": "Who's there?", "at": 5.8} ],   # "at" optional
      "scene": "hall", "characters": ["HERO"],
      "state": {...}, "change": "...", "ends_on": "...",       # ends_on = the clip's end keyframe
      "opens_on": "...",                                         # first clip only: the film's first keyframe (K00)
      "continue": "...", "seed": "...",                          # extend mode only
      "shots": [ {"dur": 1.5, "size": "WS", "angle": "low angle", "lens": "24mm",
                  "action": "...", "move": "...", "light": "...", "sfx": "..."} ]
  } ]} ]
}
A clip may use "narration": "..." instead of "lines" (one narrator line).
"""
import argparse
import json
import os
import re
import sys

DEFAULT_NEGATIVE = (
    "no text, letters, numbers, subtitles, watermarks or film borders; not photoreal; no extra fingers or limbs; "
    "no morphing, merged or swapped faces; nobody changes sex, age, hair or clothes; light direction never changes"
)
STRICT_RULE = (
    "STRICT: show only what is named; no extra people, hands, animals, objects, signs or light sources. Each prop exists once and "
    "keeps its shape, parts, count and colour. Effects only where named (no flares, sparkles, particles, smoke, fog, rays, glows "
    "or overlays). Fast camera moves only where named. Real-world physics."
)
LEAD, GAP = 0.15, 0.3
CAPTION_COLOURS = ["#FFD400", "#FFFFFF", "#9FE7FF", "#FFB3B3", "#C8FFB0", "#E2C8FF"]


def speak_time(text, wps):
    """Estimated speaking time: words at --wps plus the pauses that punctuation adds."""
    words = text.split()
    if not words:
        return 0.0
    stops = len(re.findall(r"[.!?…:][\"')\]]*(?=\s|$)", text.strip())) - (1 if re.search(r"[.!?…:][\"')\]]*$", text.strip()) else 0)
    commas = len(re.findall(r"[,;—–](?=\s)", text))
    return len(words) / wps + 0.3 * max(stops, 0) + 0.15 * commas


def clip_lines(clip):
    if "lines" in clip:
        return [dict(l) for l in clip["lines"]]
    if clip.get("narration"):
        return [{"speaker": "NARRATOR", "text": clip["narration"]}]
    return []


def schedule(lines, wps):
    """Give every line a start ('at') and an estimated length inside its clip."""
    t = LEAD
    for l in lines:
        l["text"] = " ".join(l["text"].split())
        l["est"] = round(speak_time(l["text"], wps), 2)
        if "at" not in l:
            l["at"] = round(t, 2)
        t = l["at"] + l["est"] + GAP
    return lines


def shot_windows(clip):
    out, t = [], 0.0
    for s in clip["shots"]:
        out.append((t, t + s["dur"]))
        t += s["dur"]
    return out


FEMALE = {"female", "woman", "girl", "f"}
PROFILE_KEYS = ("sex", "age", "build", "hair", "colour")


def age_band(a):
    try:
        a = int(a)
    except (TypeError, ValueError):
        return str(a)
    return "child" if a < 13 else "teen" if a < 18 else "young" if a < 36 else "middle" if a < 56 else "old"


def tag(c):
    return c.get("tag") or c.get("short", "")


def mini(c):
    """Two-word identity for shot lines: 'young woman', 'old man'."""
    band = age_band(c.get("age"))
    age = {"child": "little", "teen": "teenage", "young": "young", "middle": "middle-aged", "old": "old"}.get(band, "")
    sex = c.get("sex", "").lower()
    word = ("girl" if band in ("child", "teen") else "woman") if sex in FEMALE else ("boy" if band in ("child", "teen") else "man")
    return f"{age} {word}".strip()


def check_cast(chars):
    """Every character needs an identity profile, and no two characters may be near-copies."""
    errors = []
    for nm, c in chars.items():
        miss = [k for k in PROFILE_KEYS if not c.get(k)]
        if miss or not c.get("tag"):
            errors.append(f"character {nm}: identity profile incomplete (missing {', '.join(miss + ([] if c.get('tag') else ['tag']))}). "
                          "Give sex, age, build, hair, colour and a short tag so the generator cannot merge or swap faces")
        sex_word = "woman" if str(c.get("sex", "")).lower() in FEMALE else "man"
        for form in ("full", "short", "tag"):
            if c.get(form) and not re.search(r"\b(woman|man|girl|boy|lady|gentleman)\b", c[form].lower()):
                errors.append(f"character {nm}: the {form} lock never says '{sex_word}'. Name the sex in every lock so it cannot flip")
    words = {"young": r"\b(young|twenties|teen\w*)\b", "middle-aged": r"\b(middle-aged|forties|fifties|in (his|her) 40s|in (his|her) 50s)\b",
             "old": r"\b(old|elderly|sixties|seventies|eighties|grey-haired|white-haired)\b"}
    for nm, c in chars.items():
        m = mini(c).split()[0] if c.get("age") else ""
        for other, pat in words.items():
            if other != m and m in words and re.search(pat, (c.get("tag", "") + " " + c.get("full", "")).lower()) \
                    and not re.search(words[m], (c.get("tag", "") + " " + c.get("full", "")).lower()):
                errors.append(f"character {nm}: age {c.get('age')} reads as '{mini(c)}' but the lock describes them as {other}. "
                              "Make the age and the words agree")
                break
    names = list(chars)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = chars[names[i]], chars[names[j]]
            diff = sum([str(a.get("sex", "")).lower()[:1] != str(b.get("sex", "")).lower()[:1],
                        age_band(a.get("age")) != age_band(b.get("age")),
                        str(a.get("build", "")).lower() != str(b.get("build", "")).lower(),
                        str(a.get("hair", "")).lower() != str(b.get("hair", "")).lower(),
                        str(a.get("colour", "")).lower() != str(b.get("colour", "")).lower()])
            if diff < 3:
                errors.append(f"characters {names[i]} and {names[j]} differ in only {diff} of sex, age, build, hair and main colour. "
                              "Make at least 3 different or the generator will give them the same face")
            if str(a.get("colour", "")).lower() == str(b.get("colour", "")).lower():
                errors.append(f"characters {names[i]} and {names[j]} share the main colour '{a.get('colour')}'. Give each a different dominant colour")
    return errors


def on_screen(text, names):
    return [nm for nm in names if re.search(rf"\b{re.escape(nm)}\b", text)]


def build(spec, wps):
    clip_len = float(spec.get("clip_len", 8))
    per_video = int(spec.get("clips_per_video", 4))
    mode = spec.get("dialogue_mode", "elevenlabs")
    look, chars, scenes = spec["look"], spec.get("characters", {}), spec["scenes"]
    voices = spec.get("voices", {})
    neg = spec.get("negative", DEFAULT_NEGATIVE)
    props = spec.get("props", {})
    gen = spec.get("mode", "extend")
    sheets = spec.get("reference_sheets", False)  # default: no sheets, every prompt carries the full description
    if gen not in ("keyframes", "extend"):
        sys.exit("mode must be 'keyframes' or 'extend'")
    warnings, keyframes = [], []

    if gen == "keyframes":
        intro = ("Flow, Frames to Video: for every clip attach its start frame and end frame (images from keyframes.md, "
                 "made in Nano Banana Pro) and paste the prompt. Every clip is its own generation. "
                 "Save the clips as clip01.mp4, clip02.mp4 ... in story order.")
    else:
        intro = ("Flow: generate clip 1 of each video as a NEW video with the reference images from refs.md attached "
                 "(as ingredients, or the plate as the start frame), then EXTEND clips 2 to 4 in order. "
                 "Save the clips as clip01.mp4, clip02.mp4 ... in story order.")
    out = [f"# {spec.get('title', 'Prompts')}", "", intro, ""]
    errors, state, n, all_lines = check_cast(chars), {}, 0, []
    prev_last, prev_ends = [], ""
    for vi, video in enumerate(spec["videos"], 1):
        seen = set()
        prev_last = []
        if gen == "extend" and len(video["clips"]) > per_video:
            errors.append(f"V{vi}: {len(video['clips'])} clips, Flow allows {per_video} per video")
        if vi > 1:
            out += ["---", ""]
        if gen == "extend":
            out += [f"# FLOW VIDEO {vi}  ({(vi - 1) * per_video * clip_len:g}-{vi * per_video * clip_len:g} s of the film)", ""]
        for ci, clip in enumerate(video["clips"], 1):
            n += 1
            first = ci == 1
            label = f"V{vi} C{ci}"
            state = {**state, **clip.get("state", {})}
            if first and vi == 1 and not clip.get("state"):
                errors.append(f"{label}: first clip needs a full STATE")

            total = round(sum(s["dur"] for s in clip["shots"]), 2)
            if abs(total - clip_len) > 0.011:
                errors.append(f"{label}: shot durations add up to {total}, expected {clip_len:g}")

            # voice lines: timing, and the shots that show who is speaking
            lines = schedule(clip_lines(clip), wps)
            wins = shot_windows(clip)
            speak_notes, prev_end = {}, 0.0
            for li, l in enumerate(lines, 1):
                spk, a, b = l["speaker"], l["at"], l["at"] + l["est"]
                if a < prev_end - 0.01:
                    errors.append(f"{label}: line {li} ({spk}) starts at {a:.2f} s, before the previous line ends ({prev_end:.2f} s)")
                if b > clip_len - 0.25:
                    errors.append(f"{label}: line {li} ({spk}) runs to about {b:.1f} s, past the {clip_len:g} s clip. Move words to the next clip")
                prev_end = b
                if spk != "NARRATOR":
                    if spk not in chars:
                        errors.append(f"{label}: {spk} speaks but is not in characters")
                    if spk not in clip.get("characters", []):
                        errors.append(f"{label}: {spk} speaks but is not listed in this clip's characters")
                    hit = [k for k, (x, y) in enumerate(wins) if x < b and y > a]
                    k = max(hit, key=lambda k: min(wins[k][1], b) - max(wins[k][0], a)) if hit else None
                    if k is None or spk not in clip["shots"][k]["action"]:
                        errors.append(f"{label}: {spk} speaks at {a:.1f}-{b:.1f} s but the shot on screen then does not show {spk}")
                    elif clip["shots"][k]["size"].upper() not in ("MS", "MCU", "CU", "ECU", "OTS"):
                        errors.append(f"{label}: {spk} speaks in a {clip['shots'][k]['size']} shot; use MS, MCU, CU or OTS so the mouth reads")
                    else:
                        x0 = max(a, wins[k][0]) - wins[k][0]
                        x1 = min(b, wins[k][1]) - wins[k][0]
                        if mode == "flow":
                            vdesc = voices.get(spk, {}).get("description", "")
                            note = f'{spk} says "{l["text"]}"' + (f' ({vdesc})' if vdesc else '') + f', lips in sync, {x0:.1f} to {x1:.1f} s of this shot'
                        else:
                            note = f"{spk} speaks silently from {x0:.1f} to {x1:.1f} s of this shot, lips and jaw moving"
                        speak_notes.setdefault(k, []).append(note)
                all_lines.append({"clip": n, "video": vi, "speaker": spk, "text": l["text"],
                                  "start": round((n - 1) * clip_len + a, 2), "est": l["est"],
                                  "clip_start": (n - 1) * clip_len})

            names = clip.get("characters", [])
            shot_lines, t, shot_cast = [], 0.0, []
            for i, s in enumerate(clip["shots"]):
                a, b = t, t + s["dur"]
                t = b
                action = s["action"].rstrip(".")
                who = on_screen(action, list(chars))
                shot_cast.append(who)
                for nm in who:
                    if nm not in names:
                        errors.append(f"{label} shot {i + 1}: {nm} is on screen but not in this clip's characters")
                if not who and re.search(r"\b(he|she|his|her|him|hers)\b", action.lower()):
                    errors.append(f"{label} shot {i + 1}: '{re.search(r'\b(he|she|his|her|him|hers)\b', action.lower()).group(0)}' "
                                  "but no character is named in this shot. Name the person (\"NAME's boot\", not \"his boot\") so "
                                  "their identity is written into the shot and into the next clip's cut frame")
                if len(who) == 1 and who[0] in chars:
                    female = str(chars[who[0]].get("sex", "")).lower() in FEMALE
                    wrong = r"\b(he|him|his|himself)\b" if female else r"\b(she|her|hers|herself)\b"
                    if re.search(wrong, action.lower()):
                        errors.append(f"{label} shot {i + 1}: '{re.search(wrong, action.lower()).group(0)}' in a shot where only {who[0]} "
                                      f"({mini(chars[who[0]])}) is named. A pronoun that does not fit the person on screen is how sexes "
                                      "swap mid-scene; name the other person or the place instead")
                for nm in who:
                    if nm in chars:
                        action = re.sub(rf"\b{re.escape(nm)}\b('s)?",
                                        lambda m, nm=nm: f"the {mini(chars[nm])} {nm}'s" if m.group(1) else f"{nm} ({mini(chars[nm])})",
                                        action, count=1)
                if i in speak_notes:
                    action += "; " + "; ".join(speak_notes[i])
                shot_lines.append(f"SHOT {i + 1} ({a:.1f} to {b:.1f}s) [{s['size']} | {s['angle']} | {s['lens']}]: "
                                  f"{action}. MOVE: {s['move'].rstrip('.')}. LIGHT: {s['light'].rstrip('.')}. SFX: {s['sfx'].rstrip('.')}.")

            # seams: who is in the last frame, and nobody new arriving at the very end
            last_who = shot_cast[-1] if shot_cast else []
            earlier = {nm for w in shot_cast[:-1] for nm in w}
            for nm in (last_who if gen == "extend" else []):
                if nm not in earlier and len(clip["shots"]) > 1 and clip["shots"][-1]["dur"] < 2.5:
                    warnings.append(f"{label}: {nm} first appears in the last shot. A character entering at the cut is where extensions swap "
                                    "people; show them earlier in the clip, or hold the last shot at least 2.5 s")
            if gen == "extend" and clip["shots"] and clip["shots"][-1]["dur"] < 1.2:
                warnings.append(f"{label}: last shot is {clip['shots'][-1]['dur']:.1f} s. End each clip on a steady shot of at least 1.2 s "
                                "so the next extension starts from a clear frame")
            char_lines = []
            for nm in names:
                if nm not in chars:
                    errors.append(f"{label}: unknown character {nm}")
                    continue
                form = "full" if not sheets or (gen == "extend" and (first or nm not in seen)) else "short"
                seen.add(nm)
                char_lines.append(f"{nm}: {chars[nm][form]}")

            shots_txt = " ".join(f"{x['action']} {x['light']} {x['sfx']}" for x in clip["shots"]).lower()
            uses_lightning = bool(re.search(r"lightning|flash", shots_txt))
            names_sc = clip["scene"] if isinstance(clip["scene"], list) else [clip["scene"]]
            for x in names_sc:
                if x not in scenes:
                    errors.append(f"{label}: unknown scene {x}")
            sc_list = [dict(scenes[x]) for x in names_sc if x in scenes]
            if not uses_lightning:
                for x in sc_list:  # generators add bolts whenever the plan mentions lightning
                    x["light"] = re.sub(r"\s*LIGHTNING:[^.]*\.", "", x["light"])

            head = f"Vertical 9:16, 24 fps, {clip_len:g} seconds, multi-shot cinematic sequence, hard cuts between shots."
            if gen == "keyframes":
                ks, ke = f"K{n - 1:02d}", f"K{n:02d}"
                if n == 1:
                    if not (clip.get("opens_on") or clip.get("seed")):
                        errors.append(f"{label}: the first clip needs 'opens_on' (the film's first frame, K00)")
                    keyframes.append({"id": ks, "desc": clip.get("opens_on") or clip.get("seed", ""), "scene": names_sc[0],
                                      "shot": clip["shots"][0], "clip": n, "role": "start of clip 01"})
                if not clip.get("ends_on"):
                    errors.append(f"{label}: 'ends_on' is required in keyframe mode (it becomes keyframe {ke})")
                keyframes.append({"id": ke, "desc": clip.get("ends_on", ""), "scene": names_sc[-1], "shot": clip["shots"][-1],
                                  "clip": n, "role": f"end of clip {n:02d}, start of clip {n + 1:02d}"})
                k0, k1 = keyframes[-2], keyframes[-1]
                if n > 1 and (k0["shot"]["size"], k0["shot"]["angle"]) != (clip["shots"][0]["size"], clip["shots"][0]["angle"]):
                    warnings.append(f"{label}: the first shot is {clip['shots'][0]['size']}/{clip['shots'][0]['angle']} but the start frame {ks} "
                                    f"was framed {k0['shot']['size']}/{k0['shot']['angle']} (last shot of the previous clip). Open on the same framing")
                w0, w1 = set(on_screen(k0["desc"], list(chars))), set(on_screen(k1["desc"], list(chars)))
                if w0 != w1:
                    warnings.append(f"{label}: people differ between start frame {ks} ({', '.join(sorted(w0)) or 'nobody'}) and end frame {ke} "
                                    f"({', '.join(sorted(w1)) or 'nobody'}). Frames to Video often fails to bridge entrances and exits; "
                                    "keep the same people in both frames and change people at clip boundaries")
                if not 1 <= len(clip["shots"]) <= 4:
                    warnings.append(f"{label}: {len(clip['shots'])} shots between two fixed frames; keyframe clips work best with 1 to 4")
                head = (f"Vertical 9:16, 24 fps, {clip_len:g} seconds, FRAMES TO VIDEO. START FRAME = {ks}, END FRAME = {ke} (both attached). "
                        "The video opens exactly on the start frame and ends exactly on the end frame; people, faces, clothes, props and "
                        "light match both frames. " + ("Hard cuts between shots." if len(clip["shots"]) > 1 else "One continuous shot."))
            elif first and vi > 1:
                seed = clip.get("seed") or prev_ends
                if not seed:
                    errors.append(f"{label}: new video needs a 'seed' (the opening frame) or an 'ends_on' on the clip before")
                head += (f"\nNEW VIDEO. Opening frame: {seed.rstrip('.')}. Same story world, characters and look as "
                         + ("the reference images." if sheets else "the previous video; every person, prop and place exactly as described below."))
            elif first:
                head += ("\nNEW VIDEO. Match the attached reference images exactly: faces, costumes, proportions, set and colours." if sheets
                         else "\nNEW VIDEO. Draw every person, prop and place exactly as described below.")
                if clip.get("opens_on"):
                    head += f" Opening frame: {clip['opens_on'].rstrip('.')}."
            else:
                if not (clip.get("continue") or prev_ends):
                    errors.append(f"{label}: extend clip needs 'continue' (or an 'ends_on' on the clip before)")
                clip = dict(clip, **{"continue": clip.get("continue") or prev_ends})
                who_txt = ("On screen in that frame: " + ", ".join(f"{nm} ({mini(chars[nm])})" for nm in prev_last if nm in chars) + ". "
                           if prev_last else "No people in that frame. ")
                head += (f"\nCONTINUE directly from the last frame of the previous clip: {clip.get('continue', '').rstrip('.')}. "
                         + who_txt + "Same people with the same faces, same look, same light direction.")

            full_ctx = first and gen == "extend"
            block = [head, "", f"STYLE: {look['full'] if full_ctx else look['short']}"]
            if char_lines:
                block.append("CHARACTERS: " + " | ".join(char_lines))
                cast = [nm for nm in names if nm in chars]
                ids = ", ".join(f"{nm} ({mini(chars[nm])})" for nm in cast)
                block.append(f"CAST: exactly {len(cast)} {'person' if len(cast) == 1 else 'different people'}: {ids}"
                             + ("; never swap, merge or copy their faces" if len(cast) > 1 else "") + ". Nobody else.")
            else:
                block.append("CAST: no people in this clip.")
            scale_bits = [f"{nm} is {chars[nm]['height']}" for nm in names if nm in chars and chars[nm].get("height")]
            anchors = list(dict.fromkeys(x["scale"] for x in sc_list if x.get("scale")))
            if scale_bits or anchors:
                block.append("PROPORTIONS (never drawn as text): " + "; ".join(scale_bits + [x.rstrip(".") for x in anchors])
                             + ". Sizes never change.")
            block.append("SCENE: " + " / ".join((x["place"] if full_ctx else x.get("short", x["place"])).rstrip(".") for x in sc_list) + "."
                         + (" Palette: " + " / ".join(x["palette"].rstrip(".") for x in sc_list) + "." if first or gen == "keyframes" else ""))
            if len({x["light"] for x in sc_list}) == 1:
                block.append(f"LIGHT PLAN: {sc_list[0]['light']}")
            else:
                block.append("LIGHT PLAN: " + " || ".join(f"({nm}) {x['light']}" for nm, x in zip(names_sc, sc_list)))
            clip_text = " ".join(x["action"] for x in clip["shots"]).lower()
            used_props = [k for k in props if re.search(rf"\b{re.escape(k.lower())}s?\b", clip_text)]
            if used_props:
                block.append("PROPS (exactly as described in every shot; each exists once): "
                             + "; ".join(f"{k}: {props[k].rstrip('.')}" for k in used_props) + ".")
            block += [""] + shot_lines + ["", STRICT_RULE]
            if mode == "flow" and any(l["speaker"] != "NARRATOR" for l in lines):
                block.append("AUDIO: the sound effects listed per shot and only the dialogue written in the shots, lips in sync; "
                             "no narration, other speech, singing or music.")
            else:
                block.append("AUDIO: only the sound effects listed per shot; no speech, narration, singing or music.")
            block.append(f"NEGATIVE: {neg}{'' if uses_lightning else '; no lightning bolts or lightning flashes in this clip'}.")

            t0 = (ci - 1) * clip_len
            if gen == "keyframes":
                out.append(f"## {label} | clip {n:02d} | {(n - 1) * clip_len:g}-{n * clip_len:g} s | FRAMES K{n - 1:02d} -> K{n:02d}")
                out.append(f"Attach: start frame K{n - 1:02d}.png, end frame K{n:02d}.png")
            else:
                out.append(f"## {label} | clip {n:02d} | {t0:g}-{t0 + clip_len:g} s | {'NEW VIDEO' if first else 'EXTEND'}")
            if first and gen == "extend" and sheets:
                att = [f"{nm} sheet" for nm in names] + (["cast lineup"] if len(names) > 1 else []) \
                    + [f"{x} plate" for x in names_sc] + [f"{k} prop sheet" for k in used_props]
                out.append("Attach: " + ", ".join(att))
            for l in lines:
                out.append(f"Voice at {l['at']:.2f} s  {l['speaker']}: \"{l['text']}\"")
            out.append("STATE: " + "; ".join(f"{k}={v}" for k, v in state.items()))
            out.append(f"CHANGE: {clip.get('change', 'none')}")
            out.append(f"Ends on: {clip.get('ends_on', '')}")
            out += ["", "```", "\n".join(block), "```", ""]
            prev_last = last_who
            prev_ends = clip.get("ends_on", "")
    for i, l in enumerate(all_lines, 1):
        l["id"] = f"L{i:03d}"
    return "\n".join(out), errors, all_lines, warnings, keyframes


def write_keyframes(spec, out, keyframes):
    look, chars, scenes, props = spec["look"], spec.get("characters", {}), spec["scenes"], spec.get("props", {})
    sheets = spec.get("reference_sheets", False)
    last = keyframes[-1]["id"] if keyframes else ""
    k = [f"# Keyframes for Nano Banana Pro: {spec.get('title', '')}", "",
         "Make these after the reference images in refs.md. For each keyframe attach the listed images, paste the prompt, "
         "and save the result as K00.png, K01.png ... Check every keyframe before making any video: same faces, sexes, ages, "
         "clothes and props as the sheets. A keyframe is the end of one clip and the start of the next, so each one is made once.", ""]
    prev = None
    for f in keyframes:
        role = f["role"] if f["id"] != last else f"end of clip {f['clip']:02d} (last frame of the film)"
        who = [nm for nm in on_screen(f["desc"], list(chars))]
        sc = scenes.get(f["scene"], {})
        used = [p for p in props if re.search(rf"\b{re.escape(p.lower())}s?\b", f["desc"].lower())]
        if sheets:
            attach = [f"{nm} sheet" for nm in who] + (["cast lineup"] if len(who) > 1 else []) + [f"{f['scene']} plate"] \
                + [f"{p} prop sheet" for p in used] + ([f"{prev['id']}.png (continuity)"] if prev and prev["scene"] == f["scene"] else [])
        else:
            attach = [f"{prev['id']}.png"] if prev else []
        light = re.sub(r"\s*LIGHTNING:[^.]*\.", "", sc.get("light", "")) if "lightning" not in f["desc"].lower() else sc.get("light", "")
        if sheets:
            first_line = ("Vertical 9:16 single still frame from an animated film. Keep every face, body, costume and prop exactly as in the "
                          "attached reference sheets.")
        elif prev:
            first_line = (f"Vertical 9:16 single still frame from an animated film, the next moment after the attached image {prev['id']}. "
                          "Same art style, same light and the same design for every person and object that appears in both.")
        else:
            first_line = "Vertical 9:16 single still frame from an animated film, the first frame of the film."
        parts = [first_line, f"STYLE: {look['full']}"]
        if who:
            parts.append("CHARACTERS (draw each exactly like this in every image): " + " | ".join(f"{nm}: {chars[nm]['full']}" for nm in who))
            parts.append(f"CAST: exactly {len(who)} {'person' if len(who) == 1 else 'different people'}: "
                         + ", ".join(f"{nm} ({mini(chars[nm])})" for nm in who) + ". Nobody else.")
            hb = [f"{nm} is {chars[nm]['height']}" for nm in who if chars[nm].get("height")]
            if hb or sc.get("scale"):
                parts.append("PROPORTIONS: " + "; ".join(hb + ([sc["scale"]] if sc.get("scale") else [])) + ".")
        else:
            parts.append("CAST: no people in this frame.")
        if used:
            parts.append("PROPS: " + "; ".join(f"{p}: {props[p].rstrip('.')}" for p in used) + ".")
        parts.append(f"SCENE: {sc.get('place', '').rstrip('.')}. Palette: {sc.get('palette', '').rstrip('.')}.")
        parts.append(f"LIGHT: {light}")
        sh = f["shot"]
        desc = f["desc"].rstrip(".")
        for nm in who:
            desc = re.sub(rf"\b{re.escape(nm)}\b('s)?", lambda m, nm=nm: f"the {mini(chars[nm])} {nm}'s" if m.group(1) else f"{nm} ({mini(chars[nm])})",
                          desc, count=1)
        parts.append(f"FRAMING: {sh['size']}, {sh['angle']}, {sh['lens']} lens.")
        parts.append(f"FRAME: {desc}.")
        parts.append("Show only what is named. No text, letters, numbers, logos, watermarks or borders; nobody changes face, sex, age or clothes; "
                     "every object keeps its exact shape and parts.")
        k += [f"## {f['id']}  ({role})", "Attach: " + (", ".join(attach) or "nothing"), "```", "\n".join(parts), "```", ""]
        prev = f
    open(os.path.join(out, "keyframes.md"), "w").write("\n".join(k))


def md_blocks(path):
    """(heading, notes, code) for every '## heading' section with a code block in a generated file."""
    if not os.path.exists(path):
        return []
    items = []
    for sec in re.split(r"(?m)^## ", open(path).read())[1:]:
        head, _, body = sec.partition("\n")
        code = re.search(r"```\n(.*?)```", body, re.S)
        if code:
            notes = [x for x in body[:code.start()].splitlines() if x.strip()]
            items.append((head.strip(), notes, code.group(1).strip()))
    return items


def write_shotlist(spec, out, gen):
    """Everything to paste, in order: references once, then image + clip, image + clip ..., then voices."""
    title = spec.get("title", "")
    refs = md_blocks(os.path.join(out, "refs.md"))
    keys = {h.split()[0]: (h, n, c) for h, n, c in md_blocks(os.path.join(out, "keyframes.md"))}
    clips = md_blocks(os.path.join(out, "prompts.md"))
    voices = md_blocks(os.path.join(out, "voice.md"))
    o = [f"# {title}", ""]
    if spec.get("reference_sheets", False):
        o += ["## References (make once, in your image tool)", ""]
        for i, (h, _, c) in enumerate(refs, 1):
            o += [f"**R{i} · {h}**", "```", c, "```", ""]
    for i, (h, notes, c) in enumerate(clips, 1):
        m = re.search(r"\| clip (\d+) \| ([\d.]+-[\d.]+ s)", h)
        num, span = (m.group(1), m.group(2)) if m else (f"{i:02d}", "")
        o += [f"## Clip {num} · {span}", ""]
        if gen == "keyframes":
            ks, ke = f"K{i - 1:02d}", f"K{i:02d}"
            for k in ([ks] if i == 1 else []) + [ke]:
                if k in keys:
                    kh, kn, kc = keys[k]
                    att = next((x[len("Attach: "):] for x in kn if x.startswith("Attach: ")), "")
                    o += [f"**Image {k}** · Nano Banana Pro" + (f" · attach {att.replace('.png', '')}" if att and att != "nothing" else ""),
                          "```", kc, "```", ""]
            o += [f"**Clip {num}** · Flow, Frames to Video · start {ks} · end {ke}", "```", c, "```", ""]
        else:
            att = next((x for x in notes if x.startswith("Attach: ")), "")
            mode = "new video" if "NEW VIDEO" in h else "extend the previous clip"
            o += [f"**Clip {num}** · Flow, {mode}" + (f" · {att}" if att else ""), "```", c, "```", ""]
    if voices:
        o += ["## Voices (ElevenLabs, one paste each)", ""]
        for h, notes, c in voices:
            if "->" not in h:
                continue
            spk, _, rest = h.partition("->")
            vline = next((x for x in notes if x.startswith("Voice:")), "")
            o += [f"**{rest.split()[0]}** · {vline}", "```", c, "```", ""]
    open(os.path.join(out, "shotlist.md"), "w").write("\n".join(o).rstrip() + "\n")


def write_refs(spec, out):
    look, chars, scenes = spec["look"], spec.get("characters", {}), spec["scenes"]
    strict = "Show only what is named. No text, letters, numbers, labels, logos or watermarks; no border."
    r = [f"# Reference images: {spec.get('title', '')}", "",
         "Make these BEFORE any video, in your image tool (or Flow's image mode), and keep only the ones that match the look.",
         "Attach the sheets of its characters and the plate of its location to clip 1 of every Flow video "
         "(as ingredients, or the plate as the start frame). Extensions carry them on from the previous clip.",
         "Regenerate a reference until it is right: the video is never more consistent than its references.", ""]
    for nm, c in chars.items():
        r += [f"## {nm} sheet", "```",
              f"Character turnaround sheet on a plain light grey background. STYLE: {look['full']}. CHARACTER {nm}: {c['full']}. "
              + (f"Proportions: {nm} is {c['height']}. " if c.get("height") else "")
              + "Top row: the same character standing in a neutral pose, full body, in front view, three-quarter view, side view "
              "and back view, identical costume, props and proportions in every view. Bottom row: three head close-ups with "
              "different expressions (calm, worried, shocked), shown through the eyes, brows and mouth. Even soft light from the "
              "front, no cast shadows. " + strict, "```", ""]
    if len(chars) > 1:
        r += ["## cast lineup", "```",
              f"Cast lineup on a plain light grey background, all characters standing side by side facing the camera, full body, "
              f"at their true heights relative to each other. STYLE: {look['full']}. "
              + " ".join(f"{nm}: {c['full']}." for nm, c in chars.items())
              + " Each is a clearly different person: different face shape, sex, age, body, hair and colours. Even soft front light. "
              + strict, "```", ""]
    for k, lock in spec.get("props", {}).items():
        r += [f"## {k} prop sheet", "```",
              f"Object reference sheet on a plain light grey background: one {k}, {lock.rstrip('.')}, shown in front view, side view "
              f"and three-quarter view, identical in every view, every part clearly drawn. STYLE: {look['full']}. Even soft light. "
              + strict, "```", ""]
    for nm, s in scenes.items():
        light = re.sub(r"\s*LIGHTNING:[^.]*\.", "", s["light"])
        r += [f"## {nm} plate", "```",
              f"Vertical 9:16 empty establishing frame, no people. STYLE: {look['full']}. PLACE: {s['place']}. "
              f"PALETTE: {s['palette']}. LIGHT: {light} " + (f"Scale: {s['scale']}. " if s.get("scale") else "")
              + "Eye-level wide view that shows the whole set clearly. " + strict, "```", ""]
    open(os.path.join(out, "refs.md"), "w").write("\n".join(r))


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def caption_colours(spec, speakers):
    voices, cols, k = spec.get("voices", {}), {}, 0
    for s in ["NARRATOR"] + sorted(x for x in speakers if x != "NARRATOR"):
        if s in speakers:
            cols[s] = voices.get(s, {}).get("caption") or CAPTION_COLOURS[k % len(CAPTION_COLOURS)]
            k += 1
    return cols


def srt_cues(lines, colours, durations=None, group=3):
    """Captions, 3 words per cue, each word timed by its length inside the spoken line."""
    cues, n = [], 1
    for l in lines:
        dur = (durations or {}).get(l["id"], l["est"])
        words = l["text"].split()
        if not words:
            continue
        weights = [max(len(re.sub(r"\W", "", w)), 2) + 1 for w in words]
        tot, t, stamps = sum(weights), l["start"], []
        for w in weights:
            stamps.append(t)
            t += dur * w / tot
        stamps.append(l["start"] + dur)
        for g in range(0, len(words), group):
            a, b = stamps[g], stamps[min(g + group, len(words))]
            text = " ".join(words[g:g + group]).upper()
            cues.append(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n<font color=\"{colours.get(l['speaker'], '#FFFFFF')}\">{text}</font>\n")
            n += 1
    return "\n".join(cues)


def write_voice(spec, out, lines):
    voices, speakers = spec.get("voices", {}), []
    for l in lines:
        if l["speaker"] not in speakers:
            speakers.append(l["speaker"])
    v = [f"# Voice for ElevenLabs: {spec.get('title', '')}", "",
         "ONE PASTE PER VOICE. For each voice below: choose the voice, set the settings, paste the whole block, "
         "and download one file named as shown (narrator.mp3, hero.mp3 ...). The pauses between lines let "
         "fit_voice.py cut the file back into lines and place every line at its exact second.",
         "Use an ElevenLabs model that supports break tags. If a model reads them aloud or ignores them, "
         "use the line-by-line files at the end instead.", ""]
    for s in speakers:
        mine = [l for l in lines if l["speaker"] == s]
        vd = voices.get(s, {})
        v += [f"## {s}  ->  {s.lower()}.mp3   ({len(mine)} line{'s' if len(mine) != 1 else ''})",
              f"Voice: {vd.get('description', 'calm storyteller' if s == 'NARRATOR' else 'a voice that fits the character')}. "
              f"Settings: {vd.get('settings', 'stability about 50, similarity about 75, style low, speed 1.0')}.",
              "```", '\n<break time="1.5s" />\n'.join(l["text"] for l in mine), "```", ""]
    v += ["## Line by line (alternative)", "One file per line, named exactly as shown.", ""]
    for l in lines:
        v.append(f"- `{l['id']}_{l['speaker'].lower()}.mp3`   clip {l['clip']:02d}, at {l['start']:.2f} s   {l['speaker']}: {l['text']}")
    v += ["", "Then run: `python3 scripts/fit_voice.py voice/ --lines out/lines.json -o voice_synced.wav`"]
    open(os.path.join(out, "voice.md"), "w").write("\n".join(v) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", default="out", help="output folder")
    ap.add_argument("--wps", type=float, default=3.0, help="speaking pace in words per second, before punctuation pauses")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    text, errors, lines, warnings, keyframes = build(spec, a.wps)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "prompts.md"), "w").write(text)
    if spec.get("reference_sheets", False):
        write_refs(spec, a.out)
    elif os.path.exists(os.path.join(a.out, "refs.md")):
        os.remove(os.path.join(a.out, "refs.md"))
    if keyframes:
        write_keyframes(spec, a.out, keyframes)
    write_voice(spec, a.out, lines)
    clip_len = float(spec.get("clip_len", 8))
    per_video = int(spec.get("clips_per_video", 4))
    n_clips = sum(len(v["clips"]) for v in spec["videos"])
    colours = caption_colours(spec, {l["speaker"] for l in lines})
    json.dump({"clip_len": clip_len, "clips": n_clips, "captions": colours, "lines": lines},
              open(os.path.join(a.out, "lines.json"), "w"), indent=2)
    open(os.path.join(a.out, "subs.srt"), "w").write(srt_cues(lines, colours))
    rows = ["kind,clip,flow_video,file,speaker,start,end,text"]
    rows += [f"video,{k},{(k - 1) // per_video + 1},clip{k:02d}.mp4,,{(k - 1) * clip_len:g},{k * clip_len:g},"
             for k in range(1, n_clips + 1)]
    rows += [f'voice,{l["clip"]},{l["video"]},{l["id"]}_{l["speaker"].lower()}.mp3,{l["speaker"]},'
             f'{l["start"]:.2f},{l["start"] + l["est"]:.2f},"{l["text"]}"' for l in lines]
    open(os.path.join(a.out, "timeline.csv"), "w").write("\n".join(rows) + "\n")
    write_shotlist(spec, a.out, spec.get("mode", "extend"))
    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARN: ", w)
    print(f"Wrote {a.out}/: shotlist.md (everything to paste, in order), {'refs.md, ' if spec.get('reference_sheets') else ''}{'keyframes.md, ' if keyframes else ''}prompts.md, voice.md, lines.json, timeline.csv, subs.srt"
          + (f"  ({len(errors)} error(s))" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
