#!/usr/bin/env python3
"""Time every character of every dialogue line against its audio (ElevenLabs forced alignment).

The app uses the timings to light up syllables in sync with the audio. Reads the built app data
(web/src/data/course.json, so run build_app.py first) and the audio the app plays (web/public/audio/...).
Cache: data/alignment.json  {audio path: {"text": line text, "chars": [[char, start_ms, end_ms], ...], "loss": x}}
A cached entry is reused while the line text is unchanged. Run build_app.py again afterwards to put the timings in.
Usage: python3 -I scripts/align_scenes.py [--lesson 1]
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from tts_pilot import api_key  # noqa: E402

CACHE = os.path.join(ROOT, "data", "alignment.json")
AUDIO = os.path.join(ROOT, "web", "public", "audio")


def audio_path(a):
    return os.path.join(AUDIO, a if "." in a else a + ".mp3")


def align(key, path, text):
    r = subprocess.run(["curl", "-sS", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment", "-K", "-",
                        "-A", "keminter-align/1.0", "--max-time", "120", "-F", f"file=@{path}",
                        "--form-string", f"text={text}"],
                       input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return None, (r.stderr or r.stdout)[:200]
    if "characters" not in j:
        return None, json.dumps(j)[:200]
    chars = [[c["text"], round(c["start"] * 1000), round(c["end"] * 1000)] for c in j["characters"]]
    return {"text": text, "chars": chars, "loss": round(j.get("loss", 0), 3)}, None


def main():
    lesson = int(sys.argv[sys.argv.index("--lesson") + 1]) if "--lesson" in sys.argv else 1
    course = json.load(open(os.path.join(ROOT, "web", "src", "data", "course.json"), encoding="utf-8"))
    L = next(x for x in course["lessons"] if x["n"] == lesson)
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    key = api_key()
    done = failed = 0
    for d in L["dialogues"]:
        for ln in d["lines"]:
            k = ln["a"]
            if k in cache and cache[k]["text"] == ln["jv"]:
                continue
            res, err = align(key, audio_path(k), ln["jv"])
            if err:
                print(f"FAIL {d['id']} {k}: {err}")
                failed += 1
                continue
            cache[k] = res
            done += 1
            json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"aligned {done}, failed {failed}, cached total {len(cache)}")
    worst = sorted(((v["loss"], k) for k, v in cache.items()), reverse=True)[:5]
    print("highest loss (worst fit):", worst)


if __name__ == "__main__":
    main()
