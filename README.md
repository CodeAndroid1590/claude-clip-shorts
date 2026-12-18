# Clip Shorts: a free Claude Code skill

Give Claude Code a long video and say **"clip this into Shorts"**. It transcribes the video on your own computer, reads the whole transcript, picks the moments most likely to work as Shorts, and cuts each one into a vertical 1080x1920 MP4 with:

- a hook title at the top
- word-by-word captions, with the spoken word highlighted
- whole-word cuts, so no clip starts or ends mid-word
- a blurred fill for screen recordings, or a centre crop for talking heads and gameplay
- audio normalized to YouTube's loudness

**No API keys, no credits, no upload to a clipping site.** Transcription uses OpenAI's open-source Whisper model, running locally.

![Four Shorts cut from one long video](docs/preview.jpg)

Made for the AI Wired YouTube channel. The tutorial video is on the channel.

## Install (5 minutes)

1. Install **Python 3.10+** and **FFmpeg**:
   - Windows: `winget install Python.Python.3.12` and `winget install Gyan.FFmpeg`
   - macOS: `brew install python ffmpeg`
   - Linux: `sudo apt install python3-pip ffmpeg`
2. Install Whisper (and, to clip videos from a link, yt-dlp):
   ```
   pip install openai-whisper yt-dlp
   ```
3. Clone this repo into your Claude Code skills folder as `clip-shorts`:
   ```
   git clone https://github.com/CodeAndroid1590/claude-clip-shorts ~/.claude/skills/clip-shorts
   ```
   (Windows: `%USERPROFILE%\.claude\skills\clip-shorts`)

That's it. Claude Code finds skills in that folder on its own.

## Use it

In any folder with a video:

```
claude "Use the clip-shorts skill to find the best 4 Shorts in my-podcast.mp4 and render them."
```

Or by hand, without Claude:

```
python scripts/transcribe.py my-podcast.mp4
# read my-podcast.transcript.txt, then write clips.json (see SKILL.md)
python scripts/make_clips.py clips.json --stills   # check one frame per clip
python scripts/make_clips.py clips.json            # render into out/
```

## Honest limits

- Whisper runs on your CPU. An hour of audio takes about 20 minutes on a normal laptop with `small.en`. Use `--model base.en` to go faster.
- Captions are only as good as the transcript: check names and jargon in the stills.
- The `crop` layout keeps a fixed part of the frame (set with `focus`). It doesn't track faces.
- Only clip videos you own or have permission to clip.

## Licence

MIT. See [LICENSE](LICENSE).
