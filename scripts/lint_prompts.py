#!/usr/bin/env python3
"""Check Flow prompts for structure, camera and lighting craft, and physics/logic slips.

  lint_prompts.py prompts.md [--locks story.json] [--clip-len 8]

Reads the format that build_prompts.py writes:
  ## V1 C2 | clip 02 | 8-16 s | EXTEND      (or ... | FRAMES K01 -> K02 in keyframe mode)
  STATE: key=value; ...
  CHANGE: ...
  ```  prompt  ```

ERROR = fix before generating (it costs credits and breaks continuity).
WARN  = look at it; sometimes intended.
Exit code 1 when there is at least one ERROR.
"""
import argparse
import json
import re
import sys

HEAD = re.compile(r"^## V(\d+) C(\d+) \|(?: clip \d+ \|)? ([\d.]+)-([\d.]+) ?s \| (NEW VIDEO|EXTEND|FRAMES)", re.M)
SHOT = re.compile(r"^SHOT (\d+) \(([\d.]+) to ([\d.]+)s\)\s*(?:\[(.*?)\])?:(.*)$", re.M)

ANGLES = ["low angle", "high angle", "eye level", "dutch", "over the shoulder", "pov", "worm's eye",
          "bird's eye", "top down", "overhead", "profile", "three-quarter", "ground level", "shoulder level"]
SIZES = ["ews", "ws", "ms", "mcu", "cu", "ecu", "ots", "insert", "two-shot", "full", "medium", "close", "wide"]

# (regex on lowercase prompt text, level, message). Physics and logic heuristics.
RULES = [
    (r"\b(float|floats|floating|hover|hovers|levitat\w*|falls upward|pours upward|flows upward|defies gravity)\b",
     "ERROR_UNLESS_SUPERNATURAL", "Anti-gravity wording. If it is a deliberate supernatural beat, set supernatural=yes in STATE and say what causes it."),
    (r"\b(reads?|reading) (the )?(sign|headline|newspaper|letter|screen|note|label)\b|\bheadline\b|\bwritten (on|across)\b|\bwriting appears\b",
     "ERROR", "Readable text in the picture. Generators garble it. Show the object, not its words."),
    (r"\b(crowd of|dozens|hundreds|mob|many people|army of|swarm of)\b",
     "WARN", "Crowd action melts faces and hands. Use 1 to 3 readable figures, or crowd as silhouettes far away."),
    (r"\b(handshake|shaking hands|holding hands|juggl\w+|typing fast|playing (the )?(piano|guitar|violin)|counting (coins|money|cash)|tying|knitting|shuffling cards)\b",
     "WARN", "Hand-heavy action is the usual failure point. Cut away or frame it as an insert with one clean motion."),
    (r"\b(fight|fighting|punch\w*|brawl|wrestl\w+|sword fight)\b",
     "WARN", "Multi-body contact breaks limbs. Show the aftermath or one body in silhouette."),
    (r"\b(mirror|reflection of the camera|camera reflected)\b",
     "WARN", "Mirrors often show the wrong person or the camera. Check the frame closely, or avoid."),
    (r"\b(walks?|walking|runs?|running|drives?|driving|rides?|riding|sails?|sailing|rows?|rowing)\b(?![^.]*\b(left|right|toward|towards|away|into|out of|up|down|across|along)\b)",
     "WARN", "Movement with no screen direction. Say left-to-right, toward or away from camera, and keep it the same across cuts (180 degree rule)."),
]



def parse(text):
    heads = list(HEAD.finditer(text))
    clips = []
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = text[h.end():end]
        m = re.search(r"```\n?(.*?)```", body, re.S)
        state = {}
        sm = re.search(r"^STATE:\s*(.*)$", body, re.M)
        if sm:
            for kv in sm.group(1).split(";"):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    state[k.strip()] = v.strip()
        cm = re.search(r"^CHANGE:\s*(.*)$", body, re.M)
        clips.append({
            "label": f"V{h.group(1)} C{h.group(2)}",
            "video": int(h.group(1)), "clip": int(h.group(2)),
            "start": float(h.group(3)), "end": float(h.group(4)), "mode": h.group(5),
            "prompt": m.group(1).strip() if m else "",
            "state": state, "change": (cm.group(1).strip() if cm else "none"),
        })
    return clips


def lint_clip(c, clip_len, locks, findings):
    lab, p = c["label"], c["prompt"]
    low = p.lower()

    def add(level, msg):
        findings.append((level, lab, msg))

    if not p:
        add("ERROR", "no prompt block found")
        return

    # words
    wc = len(p.split())
    if wc > 900:
        add("ERROR", f"{wc} words: too long, the generator will drop the tail")
    elif wc > 820:
        add("WARN", f"{wc} words: long (prompts up to about 850 words have played in full in Flow). Trim shot actions before trimming locks")

    # sections
    for sec in ("STYLE:", "SCENE:", "LIGHT PLAN:", "STRICT:", "AUDIO:", "NEGATIVE:"):
        if sec not in p:
            add("ERROR", f"missing {sec}")
    if "CHARACTERS:" in p and "CAST:" not in p:
        add("ERROR", "characters on screen but no CAST line: say exactly how many different people appear and who they are")
    if "CHARACTERS:" in p and "PROPORTIONS" not in p:
        add("ERROR", "characters on screen but no PROPORTIONS line: give each character a relative height and the scene a size anchor (door, table, boat), in words")
    body = re.sub(r"\[[^\]]*\]", "", re.sub(r"\((\d+\.\d)\s*to\s*(\d+\.\d)s\)", "", p))
    m = re.search(r"\b\d+(\.\d+)?\s?(cm|mm|m|ft|feet|inch\w*|percent|%|k)\b", body, re.I)
    if m:
        add("ERROR", f"number with a unit in the prompt ('{m.group(0)}'). Flow draws measurements on screen. Use words: 'a head shorter than the door', 'warm candle-coloured light'")
    if "no text" not in low:
        add("ERROR", "NEGATIVE must forbid text/letters")
    audio = (re.search(r"AUDIO:(.*)", p) or [None, ""])[1].lower() if re.search(r"AUDIO:(.*)", p) else ""
    if not re.search(r"\bno\b[^.]*\bmusic\b", audio) or not re.search(r"\bno speech\b|only the dialogue written", audio):
        add("ERROR", "AUDIO must forbid music and any speech except dialogue written in the shots (voice-over and music are added later)")
    if c["mode"] == "EXTEND" and "continue directly" not in low:
        add("ERROR", "extend clip must begin with a CONTINUE line")
    if c["mode"] == "FRAMES" and not ("start frame" in low and "end frame" in low):
        add("ERROR", "keyframe clip must name its START FRAME and END FRAME")
    if c["mode"] == "NEW VIDEO" and c["video"] > 1 and not ("start frame" in low or "opening frame" in low):
        add("WARN", "new video without a start frame description: add one so the seam feels intended")

    # lighting plan quality
    lp = re.search(r"LIGHT PLAN:(.*)", p)
    if lp:
        t = lp.group(1).lower()
        if not re.search(r"\bkey\b", t):
            add("WARN", "LIGHT PLAN names no key light (where the main light comes from)")
        if not re.search(r"\b(rim|back ?light|edge)\b", t):
            add("WARN", "LIGHT PLAN has no rim/back light: characters will look flat and pasted on")
        if not re.search(r"\b(warm|cool|cold|teal|amber|blue|orange|\d{4}\s?k|sodium|tungsten|moonlight)\b", t):
            add("WARN", "LIGHT PLAN gives no colour temperature or colour")
        if not re.search(r"\b(left|right|behind|above|below|front|side|overhead|camera)\b", t):
            add("WARN", "LIGHT PLAN gives no light direction")

    # shots
    shots = list(SHOT.finditer(p))
    if not shots:
        add("ERROR", "no SHOT lines")
        return
    prev_end, framings = 0.0, []
    for s in shots:
        n, a, b = int(s.group(1)), float(s.group(2)), float(s.group(3))
        tag, rest = (s.group(4) or ""), s.group(5)
        if abs(a - prev_end) > 0.011:
            add("ERROR", f"shot {n} starts at {a} but the previous one ended at {prev_end}")
        if b <= a:
            add("ERROR", f"shot {n} has zero or negative length")
        if b - a < 0.5:
            add("WARN", f"shot {n} is {b - a:.1f}s: too short to read except as a deliberate flash cut")
        if b - a > 3.6:
            add("WARN", f"shot {n} is {b - a:.1f}s: long for a Short unless it is a held reveal")
        prev_end = b
        parts = [x.strip().lower() for x in tag.split("|")] if tag else []
        if len(parts) != 3:
            add("WARN", f"shot {n} has no [size | angle | lens] tag")
            framings.append(None)
        else:
            size, angle, lens = parts
            if not re.search(r"\d+\s?mm", lens):
                add("WARN", f"shot {n} lens '{lens}' is not a focal length like 35mm")
            if not any(x in angle for x in ANGLES):
                add("WARN", f"shot {n} angle '{angle}' is not a recognised camera angle")
            framings.append((size, angle))
        low_rest = rest.lower()
        action = re.split(r"\bMOVE:", rest, flags=re.I)[0].lower()
        if re.search(r"\b(hand|hands|fingers?)\b", action) and re.search(r"\b(sets?|puts?|places?|holds?|lifts?|picks?|grabs?|reaches?|pulls?|hands? over)\b", action) \
                and not re.search(r"\bboth (his |her )?hands\b|\b(other hand|left hand|right hand)\b[^.;]*\b(stays?|rests?|flat|in (his|her) pocket|at (his|her) side)\b", action):
            add("WARN", f"shot {n}: a hand does a task but the other hand's position is not stated. Generators add a third hand. Say where the other hand stays")
        vfx = re.search(r"\b(lens flares?|flares?|light leaks?|sparkl\w*|glitter\w*|particles?|magic\w*|auras?|god rays|light rays|bokeh|slow[- ]motion|speed ramp\w*|glitch\w*|chromatic|trails?|sparks?|embers?|holograph\w*|neon|energy|explosions?|bloom|orbs?)\b", low_rest)
        lp_text = (re.search(r"LIGHT PLAN:(.*)", p) or [None, ""])[1] if re.search(r"LIGHT PLAN:(.*)", p) else ""
        if vfx and vfx.group(0).lower() in lp_text.lower():
            vfx = None  # motivated by the light plan
        if vfx:
            add("WARN", f"shot {n}: visual effect '{vfx.group(0)}'. Strict mode: keep it only if the story needs it and it has a real cause on screen")
        vague = re.search(r"\b(epic|dramatic|magical|ethereal|mystical|mysterious|surreal|dreamlike|otherworldly|stunning|beautiful|breathtaking|intense|eerie|haunting|cinematic)\b", action)
        if vague:
            add("WARN", f"shot {n}: vague word '{vague.group(0)}' invites the generator to invent. Name the concrete thing instead")
        if re.search(r"\b(laugh\w*|smil\w+|grin\w*|happy|sad|angry|scared|afraid|terrified|furious|joyful)\b", action):
            add("WARN", f"shot {n}: emotion word in the action. Generators exaggerate it (a fading smile becomes a broad grin). Describe eyes, brow and mouth shape instead")
        if re.search(r"\b(logbooks?|books?|spines?|clock|signs?|labels?|maps?|letters?|newspapers?|posters?|pages?|documents?|ledger)\b", action) and not re.search(
                r"\b(blank|illegible|no lettering|no readable|unmarked|no numerals|scrawl|smooth)\b", action):
            add("WARN", f"shot {n}: writing surface with no 'blank / illegible / no lettering' note. Generators invent garbled gilt letters and numerals")
        if "move:" not in low_rest:
            add("ERROR", f"shot {n} has no camera MOVE")
        if "light:" not in low_rest:
            add("WARN", f"shot {n} has no LIGHT cue (what the light does in this shot)")
    if abs(prev_end - clip_len) > 0.011:
        add("ERROR", f"shots end at {prev_end}s, clip is {clip_len:g}s")
    lo, hi = (1, 4) if c["mode"] == "FRAMES" else (3, 6)
    if not lo <= len(shots) <= hi:
        add("WARN", f"{len(shots)} shots in one clip (3 to 6 per extend clip, 1 to 4 between two keyframes)")

    # camera variety
    statics = [m for m in re.findall(r"MOVE:\s*([^.]*)", "\n".join(x.group(0) for x in shots)) if re.match(r"\s*static\b", m.lower())]
    if len(statics) > 1:
        add("WARN", f"{len(statics)} static shots: keep the camera moving (push in, drift, crane, parallax); static at most once per clip")
    valid = [f for f in framings if f]
    for i in range(1, len(valid)):
        if valid[i] == valid[i - 1]:
            add("WARN", f"shots {i} and {i + 1} repeat the same size and angle: a cut should change at least one")
    if valid:
        if len({f[1] for f in valid}) < 3:
            add("WARN", "fewer than 3 different camera angles in this clip")
        if len({f[0] for f in valid}) < 3:
            add("WARN", "fewer than 3 different shot sizes in this clip (mix wide, medium, close)")

    # characters
    if locks:
        for name, lock in locks.items():
            if re.search(rf"\b{re.escape(name)}\b", p):
                full, short = lock["full"], lock["short"]
                present_full, present_short = full in p, short in p
                if not (present_full or present_short):
                    add("ERROR", f"{name} appears but its character lock is missing or was altered")
                elif c["clip"] == 1 and c["mode"] != "FRAMES" and not present_full:
                    add("ERROR", f"{name}: first clip of a video needs the FULL lock, word for word")

    # physics and logic heuristics
    supernatural = c["state"].get("supernatural", "no").lower() in ("yes", "true")
    shot_low = "\n".join(m.group(0) for m in shots).lower()
    # things that really do float or hang in air: dust in sunbeams, pollen, ash, snow, feathers, mist
    shot_low = re.sub(r"\b(dust|motes?|pollen|ash|snow\w*|feathers?|mist|seeds?|sparks?|embers?|bubbles?)\b(\s+\w+){0,2}?\s+(float\w*|hover\w*|drift\w*)"
                      r"|\b(float\w*|hover\w*|drift\w*)\s+(\w+\s+){0,2}?(dust|motes?|pollen|ash|snow\w*|feathers?|mist|seeds?|bubbles?)\b",
                      " ", shot_low)
    for pat, level, msg in RULES:
        if re.search(pat, shot_low):
            if level == "ERROR_UNLESS_SUPERNATURAL":
                add("WARN" if supernatural else "ERROR", msg)
            else:
                add(level, msg)
    shot_text = "\n".join(m.group(0) for m in shots)
    if "lightning" in shot_text.lower():
        if "thunder" not in shot_text.lower():
            add("WARN", "lightning with no thunder in AUDIO. Light travels first, thunder follows 1 to 3 s later for a near strike")
        else:
            for seg in re.findall(r"thunder.*?(?:\.(?=\s|$)|;|\n|$)", shot_text, re.I):
                if not re.search(r"after|\d+(\.\d+)?\s*s\b|delayed|lag", seg, re.I):
                    add("WARN", f"'{seg.strip()[:40]}': thunder with no delay after the flash. Say e.g. 'thunder rolls 2 s after the flash' (never simultaneous unless the strike is on top of them)")
        if not re.search(r"shadow|silhouette|rim|backlit|backlight|\blit\b", shot_text.lower()):
            add("WARN", "lightning flash with no visible effect on the scene (hard shadows, silhouette, wet highlights)")
    if re.search(r"\b(rain|rainy|storm|drizzle)\b", low) and re.search(r"\b(sunny|sunlight|golden hour|clear sky|blue sky)\b", low):
        add("WARN", "rain/storm and sunlight/clear sky in one clip: check they are not contradicting each other")
    if re.search(r"\b(candle|lantern|torch|fire|flame|lamp)\b", low) and not re.search(r"flicker|sway|pulse|steady|stable|warm|glow", low):
        add("WARN", "a flame or lamp is on screen but its light behaviour is not described (flicker, colour, steadiness)")
    sm = re.search(r"smoke[^.;]{0,50}\b(falls|sinks|drops|pours down)\b", low)
    if sm and not re.search(r"cold|heavy|fog", sm.group(0)):
        add("WARN", "smoke that falls: hot smoke rises. Say heavy cold fog or change the motion")
    if c["state"]:
        for key in ("time", "weather", "key_light"):
            if key not in c["state"]:
                add("WARN", f"STATE has no '{key}': the continuity ledger needs it")
        t = c["state"].get("time", "").lower()
        if "night" in t and re.search(r"\b(sunrise|sunset|midday|noon|daylight|sun rays|sunbeams)\b", low):
            add("WARN", "STATE says night but the prompt mentions sun or daylight")
        for key, val in c["state"].items():
            if key.endswith("_holds") and val not in ("none", "") and val.split("(")[0].split()[0].lower() not in low:
                add("WARN", f"STATE says {key}={val} but the prompt never mentions it: it may vanish on screen")


def lint_ledger(clips, findings):
    """A state key must not change between consecutive clips unless CHANGE says so."""
    prev = None
    for c in clips:
        if prev is not None:
            for k in sorted(set(prev["state"]) | set(c["state"])):
                a, b = prev["state"].get(k), c["state"].get(k)
                if a != b and k.lower() not in c["change"].lower():
                    findings.append(("ERROR", c["label"],
                                     f"STATE '{k}' changed from '{a}' to '{b}' with no matching CHANGE note. "
                                     "Unexplained jumps are the classic continuity bug (a prop vanishes, the weather flips)."))
        prev = c
    for c in clips:
        if c["change"].lower() not in ("none", "") and c["mode"] == "EXTEND" and not any(
                k.lower() in c["change"].lower() for k in c["state"]):
            findings.append(("WARN", c["label"], "CHANGE mentions no STATE key: the ledger will not catch it later"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompts")
    ap.add_argument("--locks", help="story.json with the characters block (checks locks are verbatim)")
    ap.add_argument("--clip-len", type=float, default=8.0)
    a = ap.parse_args()

    text = open(a.prompts).read()
    clips = parse(text)
    if not clips:
        print("ERROR: no '## V<n> C<n> | a-bs | MODE' headings found")
        return 1
    locks = json.load(open(a.locks)).get("characters") if a.locks else None
    findings = []
    for c in clips:
        lint_clip(c, a.clip_len, locks, findings)
    lint_ledger(clips, findings)

    errs = [f for f in findings if f[0] == "ERROR"]
    warns = [f for f in findings if f[0] == "WARN"]
    for level, lab, msg in sorted(findings, key=lambda f: (f[1], f[0] != "ERROR")):
        print(f"{level:<5} {lab}: {msg}")
    print(f"\n{len(clips)} clips checked: {len(errs)} error(s), {len(warns)} warning(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
