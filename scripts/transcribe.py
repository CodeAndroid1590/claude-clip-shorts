"""Transcribe a video with word-level timestamps, for free, on your own computer (OpenAI Whisper).

usage:  python transcribe.py VIDEO [--model small.en] [--language en]
writes: VIDEO.words.json   every word with start/end seconds (used for captions)
        VIDEO.transcript.txt   one line per sentence with [mm:ss] times (for Claude to read)
"""
import argparse, json, os, sys


def fmt(t):
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--model", default="small.en",
                    help="tiny / base / small / medium / large-v3-turbo (.en = English only, faster)")
    ap.add_argument("--language", default=None)
    a = ap.parse_args()
    if not os.path.exists(a.video):
        sys.exit(f"not found: {a.video}")
    try:
        import whisper
    except ImportError:
        sys.exit("Whisper is missing. Run:  pip install openai-whisper")

    print(f"loading Whisper '{a.model}' (first run downloads it once)...", flush=True)
    model = whisper.load_model(a.model)
    print("transcribing (on CPU this takes roughly a third of the video's length)...", flush=True)
    lang = a.language or ("en" if a.model.endswith(".en") else None)
    r = model.transcribe(a.video, word_timestamps=True, language=lang, verbose=False, fp16=False)

    words, lines = [], []
    for seg in r["segments"]:
        ws = [w for w in seg.get("words", []) if w["word"].strip()]
        for w in ws:
            words.append({"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)})
        if ws:
            lines.append(f"[{fmt(ws[0]['start'])} - {fmt(ws[-1]['end'])}] {seg['text'].strip()}")

    base = os.path.splitext(a.video)[0]
    with open(base + ".words.json", "w", encoding="utf-8") as f:
        json.dump({"source": os.path.basename(a.video), "words": words}, f, ensure_ascii=False)
    with open(base + ".transcript.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(words)} words -> {base}.words.json")
    print(f"{len(lines)} lines -> {base}.transcript.txt")


if __name__ == "__main__":
    main()
