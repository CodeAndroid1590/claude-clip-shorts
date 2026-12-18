"""Cut vertical Shorts (1080x1920) out of a long video, with a hook title and word-by-word captions.

usage:  python make_clips.py clips.json            render every clip into out/
        python make_clips.py clips.json --stills   one still per clip into out/stills/ (check before rendering)
        python make_clips.py clips.json --only 2   render just clip number 2

clips.json:
{
  "source": "my-video.mp4",                 # relative to clips.json
  "words": "my-video.words.json",           # from transcribe.py (optional: guessed from source)
  "layout": "fit",                          # fit = whole frame over a blurred copy (screens, slides)
                                            # crop = fill the frame, cut the sides (faces, gameplay)
  "focus": 0.5,                             # crop only: 0 = keep left, 1 = keep right
  "trim": {"bottom": 170},                  # optional: cut pixels off the source's edges first
                                            # (top/bottom/left/right), e.g. to hide old burned-in captions
  "accent": "#FFD400",                      # title box and highlighted word
  "clips": [
    {"name": "honey-myth", "start": 245.0, "end": 289.5, "title": "THE TOMB HONEY MYTH"}
  ]
}
Start and end snap to whole words, so a clip never starts or ends mid-word.
"""
import argparse, json, os, re, subprocess, sys

W, H = 1080, 1920


def ass_color(hexstr):
    h = hexstr.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def wrap(text, width):
    out, line = [], ""
    for w in text.split():
        if line and len(line) + 1 + len(w) > width:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out


def snap(words, start, end):
    """Move start back to the first word that is still being spoken, end forward to the last one's end."""
    inside = [w for w in words if w["e"] > start + 0.05 and w["s"] < end - 0.05]
    if not inside:
        sys.exit(f"no speech between {start} and {end}: check the times against the transcript")
    return max(0.0, inside[0]["s"] - 0.12), inside[-1]["e"] + 0.30, inside


def groups(ws, size=3):
    """Caption groups of up to `size` words, broken early at punctuation or a pause."""
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        gap = ws[i + 1]["s"] - w["e"] if i + 1 < len(ws) else 9
        if len(cur) >= size or re.search(r"[.,!?;:]$", w["w"]) or gap > 0.6:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def clean(word):
    return re.sub(r"[{}\\]", "", word).upper()


def build_ass(path, clip, ws, t0, t1, accent):
    acc = ass_color(accent)
    title = wrap(clip.get("title", "").upper(), 16)
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Title,Arial Black,74,&H00111111,&H00111111,{acc},&H00000000,1,0,0,0,100,100,0,0,3,18,0,8,60,60,0,1",
        "Style: Cap,Arial Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,7,4,5,40,40,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    dur = t1 - t0
    if title:
        y = 300
        for i, ln in enumerate(title):
            lines.append(f"Dialogue: 1,{ts(0)},{ts(dur)},Title,,0,0,0,,{{\\pos({W // 2},{y + i * 112})\\fad(150,0)}}{ln}")
    cy = 1450
    events = []  # (start, end, text): one per spoken word, the word highlighted inside its group
    for g in groups(ws):
        for k, w in enumerate(g):
            s = w["s"] - t0
            e = (g[k + 1]["s"] if k + 1 < len(g) else max(w["e"], w["s"] + 0.25)) - t0
            parts = []
            for j, x in enumerate(g):
                if j == k:
                    parts.append(f"{{\\c{acc}\\fscx112\\fscy112}}{clean(x['w'])}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
                else:
                    parts.append(clean(x["w"]))
            events.append([s, e, " ".join(parts)])
    # Captions share one position, so never let two be on screen at once: each one ends where the next
    # begins, and a short pause (under 0.4 s) is bridged so the captions don't flicker off and on.
    for i, ev in enumerate(events):
        if i + 1 < len(events):
            nxt = events[i + 1][0]
            ev[1] = nxt if nxt - ev[1] < 0.4 else min(ev[1], nxt)
        ev[1] = min(ev[1], dur)
    for s, e, text in events:
        if e - s >= 0.02:
            lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\pos({W // 2},{cy})}}" + text)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def vfilter(layout, focus, ass_name, dur, trim=None):
    t = {k: int(v) for k, v in (trim or {}).items()}
    pre = ""
    if any(t.values()):
        l, r, tp, b = t.get("left", 0), t.get("right", 0), t.get("top", 0), t.get("bottom", 0)
        pre = f"crop=iw-{l + r}:ih-{tp + b}:{l}:{tp},"
    fade = f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0, dur - 0.35):.2f}:d=0.35"
    if layout == "crop":
        x = f"(iw-{W})*{focus:.3f}"
        base = f"[0:v]{pre}scale=-2:{H},crop={W}:{H}:{x}:0,setsar=1[v0]"
    else:
        base = (f"[0:v]{pre}split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"gblur=sigma=28,eq=brightness=-0.18:saturation=0.8[bg];[b]scale={W}:-2[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2-60,setsar=1[v0]")
    return f"{base};[v0]ass='{ass_name}',{fade},format=yuv420p[v]"


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("ffmpeg failed:\n" + p.stderr[-2000:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--only", type=int, default=0)
    a = ap.parse_args()

    root = os.path.dirname(os.path.abspath(a.clips))
    cfg = json.load(open(a.clips, encoding="utf-8"))
    src = os.path.join(root, cfg["source"])
    wpath = os.path.join(root, cfg.get("words") or os.path.splitext(cfg["source"])[0] + ".words.json")
    if not os.path.exists(src):
        sys.exit(f"source video not found: {src}")
    if not os.path.exists(wpath):
        sys.exit(f"no transcript: run  python transcribe.py \"{src}\"  first")
    words = json.load(open(wpath, encoding="utf-8"))["words"]
    layout, focus = cfg.get("layout", "fit"), float(cfg.get("focus", 0.5))
    accent = cfg.get("accent", "#FFD400")
    out = os.path.join(root, "out")
    os.makedirs(os.path.join(out, "stills"), exist_ok=True)

    for n, clip in enumerate(cfg["clips"], 1):
        if a.only and n != a.only:
            continue
        t0, t1, ws = snap(words, float(clip["start"]), float(clip["end"]))
        dur = t1 - t0
        name = re.sub(r"[^a-z0-9-]+", "-", clip.get("name", f"clip-{n}").lower()).strip("-")
        ass_name = f"{name}.ass"
        build_ass(os.path.join(out, ass_name), clip, ws, t0, t1, accent)
        vf = vfilter(layout, focus, ass_name, dur, cfg.get("trim"))
        if dur > 60:
            print(f"  ! {name}: {dur:.1f} s is over 60 s, so YouTube will not treat it as a Short")
        if a.stills:
            mid = min(dur - 0.1, max(1.5, dur * 0.4))
            run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.2f}", "-i", src, "-t", f"{dur:.2f}",
                 "-filter_complex", vf, "-map", "[v]", "-ss", f"{mid:.2f}", "-frames:v", "1",
                 os.path.join("stills", f"{n:02d}-{name}.jpg")], out)
            print(f"still {n:02d}-{name}.jpg   ({ts(t0)} to {ts(t1)}, {dur:.1f} s)")
            continue
        print(f"rendering {name}  ({dur:.1f} s)...", flush=True)
        af = f"afade=t=in:st=0:d=0.15,afade=t=out:st={max(0, dur - 0.35):.2f}:d=0.35,loudnorm=I=-14:TP=-1.5:LRA=11"
        run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.2f}", "-i", src, "-t", f"{dur:.2f}",
             "-filter_complex", vf, "-map", "[v]", "-map", "0:a?", "-af", af,
             "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", f"{name}.mp4"], out)
        print(f"  -> out/{name}.mp4")


if __name__ == "__main__":
    main()
