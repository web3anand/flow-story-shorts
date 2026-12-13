#!/usr/bin/env python3
"""Self-test: break the sample story on purpose and check that every guard catches it.

  python3 scripts/selftest.py

Covers the failures seen in real Flow generations: characters swapping at clip ends, two
characters sharing one face, a character changing sex mid-scene, props breaking, dialogue on
the wrong shot, lines too long for their clip, measurements drawn on screen. Exit code 0 when
every case behaves as expected.
"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from build_prompts import build  # noqa: E402

BASE = json.load(open(os.path.join(ROOT, "examples", "story.json")))
KF = json.load(open(os.path.join(ROOT, "examples", "keyframes", "story.json")))


def clips(d):
    return [c for v in d["videos"] for c in v["clips"]]


def run_build(d):
    text, errors, lines, warnings, _ = build(d, 3.0)
    return text, errors, warnings


def run_lint(text):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(text)
    r = subprocess.run([sys.executable, os.path.join(HERE, "lint_prompts.py"), f.name], capture_output=True, text=True)
    return r.stdout


def mutate(fn, base=None):
    d = copy.deepcopy(base or BASE)
    fn(d)
    return d


CASES = []


def case(name, expect, where="errors", base=None):
    def deco(fn):
        CASES.append((name, expect, where, fn, base))
        return fn
    return deco


@case("clean sample builds with no errors", None)
def _(d):
    pass


@case("two characters with the same profile are refused", "differ in only")
def _(d):
    k, c = d["characters"]["KEEPER"], d["characters"]["CAPTAIN"]
    for f in ("sex", "age", "build", "hair"):
        c[f] = k[f]


@case("two characters sharing a main colour are refused", "share the main colour")
def _(d):
    d["characters"]["CAPTAIN"]["colour"] = d["characters"]["KEEPER"]["colour"]


@case("a character without an identity profile is refused", "identity profile incomplete")
def _(d):
    del d["characters"]["CAPTAIN"]["sex"]


@case("a lock that never states the sex is refused", "never says")
def _(d):
    d["characters"]["CAPTAIN"]["short"] = "broad square captain, short black hair, yellow oilskin"


@case("a pronoun that does not fit the person on screen is refused", "is named. A pronoun")
def _(d):
    clips(d)[0]["shots"][2]["action"] = "KEEPER pushes the iron tower door shut with her shoulder, both hands flat on the door"


@case("a character on screen but missing from the clip cast is refused", "not in this clip's characters")
def _(d):
    clips(d)[0]["shots"][1]["action"] = "CAPTAIN looks at the logbooks, both hands at her sides"


@case("a character entering on a short last shot is warned", "first appears in the last shot", "warnings")
def _(d):
    c = clips(d)[4]
    c["shots"][-1]["action"] = "CAPTAIN stands on the dark rocks, both hands at her sides"
    c["shots"][-2]["dur"] = round(c["shots"][-2]["dur"] + c["shots"][-1]["dur"] - 1.5, 2)
    c["shots"][-1]["dur"] = 1.5
    c["characters"].append("CAPTAIN")


@case("a very short last shot is warned", "last shot is", "warnings")
def _(d):
    s = clips(d)[0]["shots"]
    s[-2]["dur"] = round(s[-2]["dur"] + s[-1]["dur"] - 0.6, 2)
    s[-1]["dur"] = 0.6


@case("an extension names who is in the cut frame", "On screen in that frame: KEEPER (old man)", "text")
def _(d):
    pass


@case("every clip with people has a CAST line", "CAST: exactly 2 different people", "text")
def _(d):
    pass


@case("a prop used in a clip gets its lock", "PROPS (exactly as described in every shot; each exists once): logbook", "text")
def _(d):
    pass


@case("a body part with a pronoun but no name is refused", "no character is named in this shot")
def _(d):
    clips(d)[0]["shots"][3]["action"] = "his wet black boot lands on the first iron step"


@case("dialogue on a shot that does not show the speaker is refused", "does not show")
def _(d):
    clips(d)[7]["lines"][1]["at"] = 6.3


@case("a voice line too long for its clip is refused", "past the 8 s clip")
def _(d):
    clips(d)[0]["lines"][0]["text"] += " And every night he wrote down the weather, the ships, the wind and the lamp."


@case("a number with a unit in a prompt is caught by the linter", "number with a unit", "lint")
def _(d):
    clips(d)[0]["shots"][0]["action"] = "the lighthouse, 40 m tall, on black rocks"


@case("dust floating in a sunbeam is not anti-gravity", None, "lint_clean")
def _(d):
    clips(d)[0]["shots"][1]["light"] = "warm sunbeam with dust floating in it"


@case("a floating person is still caught", "Anti-gravity wording", "lint")
def _(d):
    clips(d)[0]["shots"][0]["action"] = "the lighthouse keeper floats above the rocks"


@case("an age that contradicts the lock is refused", "Make the age and the words agree")
def _(d):
    d["characters"]["KEEPER"]["age"] = 25


@case("keyframe sample builds with no errors", None, base=KF)
def _(d):
    pass


@case("keyframe clips name their start and end frames", "START FRAME = K01, END FRAME = K02", "text", base=KF)
def _(d):
    pass


@case("keyframe mode refuses a clip without an end frame", "'ends_on' is required in keyframe mode", base=KF)
def _(d):
    del clips(d)[1]["ends_on"]


@case("keyframe mode refuses a film without a first frame", "needs 'opens_on'", base=KF)
def _(d):
    del clips(d)[0]["opens_on"]


@case("without reference sheets every clip carries the full character description", "small green eyes", "text", base=KF)
def _(d):
    pass


@case("reference sheets mode keeps the short locks in clips", "NEW VIDEO. Match the attached reference images", "text")
def _(d):
    d["reference_sheets"] = True


@case("extend clips continue from the previous clip's ends_on by default", "CONTINUE directly from the last frame", "text", base=KF)
def _(d):
    del d["mode"]


@case("people changing between start and end frame are warned", "people differ between start frame", "warnings", base=KF)
def _(d):
    clips(d)[2]["ends_on"] = "close-up of DRIVER's face, looking down at the brass key in his open right palm"


@case("a clip opening on a different framing than its start frame is warned", "Open on the same framing", "warnings", base=KF)
def _(d):
    clips(d)[1]["shots"][0]["size"] = "EWS"


def main():
    failed = 0
    for name, expect, where, fn, base in CASES:
        d = mutate(fn, base)
        text, errors, warnings = run_build(d)
        if where == "errors":
            ok = (not errors) if expect is None else any(expect in e for e in errors)
            got = errors
        elif where == "warnings":
            ok, got = any(expect in w for w in warnings), warnings
        elif where == "text":
            ok, got = expect in text, [m.group(0) for m in re.finditer(re.escape(expect.split(":")[0]) + r"[^\n]{0,80}", text)][:2]
        elif where == "lint_clean":
            out = run_lint(text)
            ok, got = "Anti-gravity" not in out, [x for x in out.splitlines() if "Anti-gravity" in x][:3]
        else:
            out = run_lint(text)
            ok, got = expect in out, out.splitlines()[:3]
        failed += not ok
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            print("     expected:", expect)
            print("     got:", got[:3])
    print(f"\n{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
