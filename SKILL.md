---
name: clip-shorts
description: Turn a long video (a podcast, stream, tutorial, interview or talk) into ready-to-post vertical Shorts, for free - transcribe it on your own computer with Whisper, read the whole transcript, pick the 3-5 moments most likely to work as Shorts (a strong first line, one complete idea, a payoff), then cut each to 1080x1920 with a hook title and word-by-word captions. No API keys, no credits, no upload to a clipping site. Use when the user asks to clip a video, find the best moments, make Shorts/Reels/TikToks from a long video, or repurpose a podcast or stream.
---

# Clip Shorts

`SKILL` = the folder this file is in. It needs Python 3.10+, `pip install openai-whisper`, and FFmpeg on PATH (see README).

## Workflow

1. **Get the video.** A local file, or a link the user has the right to clip: their own video, or a creator who allows clipping (many run clipping programs). If it's a link, download it with `yt-dlp -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "<project>/source.mp4" URL`. Don't clip someone else's video without permission.
2. **Transcribe:** `python SKILL/scripts/transcribe.py <project>/source.mp4`. It writes `source.transcript.txt` (one line per sentence, with times) and `source.words.json` (every word, with times). On a laptop CPU it takes roughly a third of the video's length; add `--model base.en` to go faster, or `--model large-v3-turbo` for accents and noisy audio.
3. **Read the whole transcript** before choosing. Pick the 3-5 best moments using `references/picking_moments.md`. Each must:
   - open on its strongest line: a claim, a number, a question or a surprise in the first 2 seconds, never "so", "um" or "as I said"
   - be one complete idea that makes sense with no context
   - end on a payoff (the answer, the punchline, the result), not mid-thought
   - run 20-55 seconds
4. **Write** `<project>/clips.json` (format below). Give each clip a `title`: a 2-6 word hook that makes someone stop scrolling. Use the transcript's times; the script snaps them to whole words.
5. **Check the look first:** `python SKILL/scripts/make_clips.py <project>/clips.json --stills` writes one frame per clip to `<project>/out/stills/`. Look at them. Fix a title that is too long (more than 3 lines), or switch `layout` if faces or the important part of the frame are cut off. If the source already has burned-in captions, hide them with `trim`.
6. **Render:** `python SKILL/scripts/make_clips.py <project>/clips.json` writes `<project>/out/<name>.mp4`, one per clip, normalized to YouTube loudness.
7. **Report:** for every clip give its time range, why it should work (the hook and the payoff in one line each), a title under 60 characters, and 3 hashtags including #shorts. Say which clip you'd post first.

## clips.json

```json
{
  "source": "source.mp4",
  "layout": "fit",
  "accent": "#FFD400",
  "clips": [
    {"name": "tomb-honey-myth", "start": 245.0, "end": 289.5, "title": "THE TOMB HONEY MYTH"}
  ]
}
```

| Field | Meaning |
|---|---|
| `source` | the video, relative to clips.json |
| `words` | optional, the `.words.json` from transcribe.py (guessed from `source`) |
| `layout` | `fit`: the whole frame, centred over a blurred copy (screen recordings, slides, wide shots). `crop`: fills the screen and cuts the sides (one person talking, gameplay) |
| `focus` | `crop` only: 0 keeps the left of the frame, 0.5 the centre, 1 the right |
| `trim` | optional, pixels to cut off the source's edges first: `{"bottom": 170}`. Use it to hide captions that are already burned into the source |
| `accent` | colour of the title box and the highlighted caption word |
| `clips[].name` | file name for the clip |
| `clips[].start`, `end` | seconds, from the transcript |
| `clips[].title` | the hook shown at the top for the whole clip (uppercase, up to about 3 short lines) |

## Rules
- Pick on substance, not on volume: the best clip is the one that makes sense with no context and has a clear payoff.
- Never stitch sentences from different places to make someone say something they didn't say.
- Keep every clip under 60 s.
- Only clip videos the user owns or has permission to clip.
- Captions come from Whisper. Read them in the stills: names and jargon are the usual mistakes. Fix a word by editing it in `source.words.json`, then render again.
