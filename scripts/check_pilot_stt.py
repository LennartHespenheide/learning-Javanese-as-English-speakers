#!/usr/bin/env python3
"""Transcribe every generated pilot line clip with ElevenLabs speech-to-text and compare it to the script.

Writes media/dialogue_pilot/stt_check.json: per variant/scene/line the expected text, the transcript and a similarity
score (0-1, letters only, so the o/a respelling and punctuation don't count). A low score means wrong words, a
spoken audio tag, or a bad cut. Already-transcribed clips are reused.
Usage: python3 -I scripts/check_pilot_stt.py [--lesson 1]
"""
import difflib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from tts_pilot import api_key  # noqa: E402
from dialogue_pilot import OUT, build_plan  # noqa: E402

CACHE = os.path.join(OUT, "stt_check.json")


def norm(t):
    t = t.lower().replace("o", "a").replace("é", "e").replace("è", "e")  # kulo/kula, Hé/he count as the same
    return re.sub(r"[^a-z]", "", t)


def stt(key, path):
    r = subprocess.run(["curl", "-sS", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-K", "-",
                        "-A", "dialogue-pilot/1.0", "--max-time", "120", "--form-string", "model_id=scribe_v1",
                        "--form-string", "language_code=jv", "-F", f"file=@{path}"],
                       input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return None, (r.stderr or r.stdout)[:200]
    return (j.get("text"), None) if "text" in j else (None, json.dumps(j)[:200])


def main():
    lesson = int(sys.argv[sys.argv.index("--lesson") + 1]) if "--lesson" in sys.argv else 1
    key = api_key()
    plan, _ = build_plan(lesson)
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for v in sorted(d for d in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, d))):
        for s in plan:
            for l in s["lines"]:
                ldir = os.path.join(OUT, v, s["scene"], "lines")
                clip = next((os.path.join(ldir, f"{l['i']:02d}.{x}") for x in ("m4a", "mp3")
                             if os.path.exists(os.path.join(ldir, f"{l['i']:02d}.{x}"))), None)
                if not clip:
                    continue
                k = f"{v}|{s['scene']}|{l['i']}"
                if k not in cache or cache[k].get("error"):
                    text, err = stt(key, clip)
                    cache[k] = {"expected": l["jv"], "heard": text, "error": err}
                    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=1)
                c = cache[k]
                c["score"] = round(difflib.SequenceMatcher(None, norm(c["expected"]), norm(c["heard"] or "")).ratio(), 2)
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False, indent=1)
    by_v = {}
    for k, c in cache.items():
        by_v.setdefault(k.split("|")[0], []).append(c["score"])
    for v, sc in sorted(by_v.items()):
        print(f"{v:28} lines {len(sc):3}  mean {sum(sc) / len(sc):.2f}  below 0.7: {sum(1 for x in sc if x < 0.7)}")
    print("lowest:")
    for k, c in sorted(cache.items(), key=lambda kv: kv[1]["score"])[:25]:
        print(f"  {c['score']:.2f} {k:42} want: {c['expected']}  heard: {c['heard'] or c['error']}")


if __name__ == "__main__":
    main()
