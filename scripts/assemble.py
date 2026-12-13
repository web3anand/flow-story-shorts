#!/usr/bin/env python3
"""Join the generated clips, voice-over and (optional) music into the final vertical video.

  assemble.py clips/ --voice voice_synced.wav [--subs out/subs.srt] [--music bed.mp3] -o final.mp4
              [--keep-clip-audio 0.5]

- Every clip is normalised to 1080x1920, 24 fps, cut or padded to exactly 8.00 s (Flow clips run a few
  frames long, which would drift the picture against the voice) and joined in name order.
- Flow's own sound effects are kept under the voice (volume --keep-clip-audio, 0 to drop them).
- The voice from fit_voice.py is already on the 8 s grid, so it is laid at 0:00 and lines up with every clip.
- Subtitles are burned in from an .srt (build_prompts.py writes an estimated one; replace it with
  your editor's auto-captions for word-exact timing).
Requires ffmpeg (with libass for subtitles) and ffprobe.
"""
import argparse
import glob
import os
import subprocess
import sys
import tempfile

EXT = (".mp4", ".mov", ".webm", ".mkv")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-1500:])
        sys.exit(f"ffmpeg failed: {' '.join(cmd[:6])} ...")
    return r


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return "audio" in r.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips")
    ap.add_argument("--voice", required=True)
    ap.add_argument("--subs", help=".srt file to burn in")
    ap.add_argument("--music")
    ap.add_argument("--music-volume", type=float, default=0.14)
    ap.add_argument("--keep-clip-audio", type=float, default=0.5, help="volume of the clips' own sound effects, 0 drops them")
    ap.add_argument("--clip-len", type=float, default=8.0, help="every clip is cut or padded to exactly this length")
    ap.add_argument("-o", "--out", default="final.mp4")
    a = ap.parse_args()

    files = sorted(f for f in glob.glob(os.path.join(a.clips, "*")) if f.lower().endswith(EXT))
    if not files:
        sys.exit("no clips found")
    vdur = duration(a.voice)
    tmp = tempfile.mkdtemp(prefix="assemble_")

    # 1 normalise each clip (always with an audio track so concat is safe)
    norm = []
    for i, f in enumerate(files, 1):
        o = os.path.join(tmp, f"n{i:02d}.mp4")
        vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=24,format=yuv420p,setsar=1,"
              f"tpad=stop_mode=clone:stop_duration={a.clip_len}")
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", f]
        if not has_audio(f):
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            amap = ["-map", "0:v:0", "-map", "1:a:0"]
        else:
            amap = ["-map", "0:v:0", "-map", "0:a:0"]
        cmd += ["-vf", vf, "-af", "apad", *amap, "-t", f"{a.clip_len}", "-ar", "48000", "-ac", "2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-c:a", "aac", "-b:a", "192k", o]
        run(cmd)
        norm.append(o)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("\n".join(f"file '{p}'" for p in norm))
    joined = os.path.join(tmp, "joined.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    picture = duration(joined)
    if abs(picture - vdur) > 0.3:
        print(f"WARNING: clips total {picture:.1f}s but the voice is {vdur:.1f}s. Check that every clip and every voice line is there.")
    total = min(picture, vdur)

    # 2 mix audio
    inputs = ["-i", joined, "-i", a.voice]
    fc = [f"[0:a]volume={a.keep_clip_audio}[sfx]", "[1:a]volume=1.0[vo]"]
    mix = ["[sfx]", "[vo]"]
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", a.music]
        fc.append(f"[2:a]volume={a.music_volume}[mus]")
        mix.append("[mus]")
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=longest:normalize=0,alimiter=limit=0.95[aout]")

    vfilter = "null"
    if a.subs:
        srt = os.path.join(tmp, "subs.srt")
        open(srt, "w").write(open(a.subs).read())
        style = ("FontName=DejaVu Sans,Bold=1,FontSize=11,PrimaryColour=&H0000D7FF,OutlineColour=&H00000000,"
                 "BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=70")
        vfilter = f"subtitles={srt}:force_style='{style}'"
    fc.append(f"[0:v]{vfilter}[vout]")

    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out])
    print(f"Wrote {a.out}  ({duration(a.out):.1f}s, {len(files)} clips)")


if __name__ == "__main__":
    sys.exit(main())
