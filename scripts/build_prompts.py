#!/usr/bin/env python3
"""Build every deliverable from one story file, so locks, timings and voices always agree.

  build_prompts.py story.json -o out/

Writes into the output folder:
  refs.md        reference images to make first: a turnaround sheet per character, a cast lineup,
                 a sheet per prop and an empty plate per location, in the film's look
  prompts.md     one Flow prompt per 8 s clip, grouped into Flow videos (paste into Flow)
  voice.md       ElevenLabs text: one single-paste block per voice, plus every line on its own
  lines.json     line manifest (who speaks what, when) used by fit_voice.py
  timeline.csv   clips and voice lines with start and end times for your editor
  subs.srt       estimated captions, coloured per speaker (fit_voice.py writes exact ones)

Spec shape (see examples/story.json):
{
  "title": "...", "clip_len": 8, "clips_per_video": 4,
  "dialogue_mode": "elevenlabs",          # or "flow": Flow speaks the dialogue itself
  "look": {"full": "...", "short": "..."},
  "voices": {"NARRATOR": {"description": "...", "settings": "...", "caption": "#FFD400"},
             "KEEPER":   {"description": "...", "settings": "...", "caption": "#FFFFFF"}},
  "characters": {"KEEPER": {"full": "...", "short": "...", "height": "in words",
                            "sex": "male", "age": 58, "build": "...", "hair": "...", "colour": "navy",
                            "tag": "lean stooped old man, huge crooked nose, navy peacoat"}},
  "props": {"logbook": "thick leather-bound logbook, dark brown cover, cream pages"},
  "scenes": {"lamp_room": {"place": "...", "short": "shorter place for extensions", "palette": "...",
                           "light": "...", "scale": "in words"}},
  "videos": [ {"clips": [ {
      "lines": [ {"speaker": "NARRATOR", "text": "..."},
                 {"speaker": "KEEPER", "text": "Who's there?", "at": 5.8} ],   # "at" optional
      "scene": "lamp_room", "characters": ["KEEPER"],
      "state": {...}, "change": "...", "continue": "...", "seed": "...", "ends_on": "...",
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
    warnings = []

    out = [f"# {spec.get('title', 'Prompts')}", "",
           "Flow: generate clip 1 of each video as a NEW video with the reference images from refs.md attached "
           "(as ingredients, or the plate as the start frame), then EXTEND clips 2 to 4 in order. "
           "Save the clips as clip01.mp4, clip02.mp4 ... in story order.", ""]
    errors, state, n, all_lines = check_cast(chars), {}, 0, []
    prev_last = []
    for vi, video in enumerate(spec["videos"], 1):
        seen = set()
        prev_last = []
        if len(video["clips"]) > per_video:
            errors.append(f"V{vi}: {len(video['clips'])} clips, Flow allows {per_video} per video")
        if vi > 1:
            out += ["---", ""]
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
                                  "but no character is named in this shot. Name the person (\"POSTMAN's boot\", not \"his boot\") so "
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
            for nm in last_who:
                if nm not in earlier and len(clip["shots"]) > 1 and clip["shots"][-1]["dur"] < 2.5:
                    warnings.append(f"{label}: {nm} first appears in the last shot. A character entering at the cut is where extensions swap "
                                    "people; show them earlier in the clip, or hold the last shot at least 2.5 s")
            if clip["shots"] and clip["shots"][-1]["dur"] < 1.2:
                warnings.append(f"{label}: last shot is {clip['shots'][-1]['dur']:.1f} s. End each clip on a steady shot of at least 1.2 s "
                                "so the next extension starts from a clear frame")
            char_lines = []
            for nm in names:
                if nm not in chars:
                    errors.append(f"{label}: unknown character {nm}")
                    continue
                form = "full" if (first or nm not in seen) else "short"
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
            if first and vi > 1:
                if not clip.get("seed"):
                    errors.append(f"{label}: new video needs a 'seed' (the opening frame)")
                head += f"\nNEW VIDEO. Start frame: {clip.get('seed', '')}. Same story world, characters and look as the reference images."
            elif first:
                head += "\nNEW VIDEO. Match the attached reference images exactly: faces, costumes, proportions, set and colours."
            else:
                if not clip.get("continue"):
                    errors.append(f"{label}: extend clip needs 'continue'")
                who_txt = ("On screen in that frame: " + ", ".join(f"{nm} ({mini(chars[nm])})" for nm in prev_last if nm in chars) + ". "
                           if prev_last else "No people in that frame. ")
                head += (f"\nCONTINUE directly from the last frame of the previous clip: {clip.get('continue', '').rstrip('.')}. "
                         + who_txt + "Same people with the same faces, same look, same light direction.")

            block = [head, "", f"STYLE: {look['full'] if first else look['short']}"]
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
            block.append("SCENE: " + " / ".join((x["place"] if first else x.get("short", x["place"])).rstrip(".") for x in sc_list) + "."
                         + (" Palette: " + " / ".join(x["palette"].rstrip(".") for x in sc_list) + "." if first else ""))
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
            out.append(f"## {label} | clip {n:02d} | {t0:g}-{t0 + clip_len:g} s | {'NEW VIDEO' if first else 'EXTEND'}")
            if first:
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
    for i, l in enumerate(all_lines, 1):
        l["id"] = f"L{i:03d}"
    return "\n".join(out), errors, all_lines, warnings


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
         "and download one file named as shown (narrator.mp3, keeper.mp3 ...). The pauses between lines let "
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
    text, errors, lines, warnings = build(spec, a.wps)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "prompts.md"), "w").write(text)
    write_refs(spec, a.out)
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
    for e in errors:
        print("ERROR:", e)
    for w in warnings:
        print("WARN: ", w)
    print(f"Wrote {a.out}/: refs.md, prompts.md, voice.md, lines.json, timeline.csv, subs.srt"
          + (f"  ({len(errors)} error(s))" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
