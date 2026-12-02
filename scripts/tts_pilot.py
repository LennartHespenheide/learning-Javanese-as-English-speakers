#!/usr/bin/env python3
"""ElevenLabs voice pilot for the 20-item test set.

  discover   list models (with their languages) and the account's voices -> data/elevenlabs_discovery.json
  generate   synthesise data/voice_test_set.json with the chosen voices -> media/tts_pilot/<voice>/<item>.mp3

The API key is read from .env (ELEVENLABS_API_KEY) and is never printed or written anywhere.
Usage:
  python3 -I scripts/tts_pilot.py discover
  python3 -I scripts/tts_pilot.py generate --model eleven_v3 --lang jv --voices A=<id> B=<id> C=<id>
Standard library only.
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.elevenlabs.io"


def api_key():
    with open(os.path.join(ROOT, ".env"), encoding="utf-8") as fh:
        for line in fh:
            k, _, v = line.strip().partition("=")
            if k.strip() == "ELEVENLABS_API_KEY" and v.strip():
                return v.strip().strip('"').strip("'")
    sys.exit("ELEVENLABS_API_KEY not found in .env")


def call(method, path, key, body=None, accept="application/json"):
    """HTTP via the system curl (uses the macOS trust store). The key is passed on stdin, not argv."""
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile(delete=False) as out:
        out_path = out.name
    cfg = f'header = "xi-api-key: {key}"\n'
    args = ["curl", "-sS", "-X", method, API + path, "-K", "-", "-o", out_path, "-w", "%{http_code}",
            "-H", "Content-Type: application/json", "-H", f"Accept: {accept}", "-A", "tts-pilot/1.0",
            "--max-time", "120"]
    if body is not None:
        args += ["--data-binary", json.dumps(body, ensure_ascii=False)]
    r = subprocess.run(args, input=cfg, capture_output=True, text=True)
    data = open(out_path, "rb").read()
    os.unlink(out_path)
    if r.returncode != 0:
        return 0, r.stderr.encode(), {}
    return int(r.stdout.strip() or 0), data, {}


def discover(key):
    st, data, _ = call("GET", "/v1/models", key)
    models = json.loads(data) if st == 200 else []
    if st != 200:
        print(f"models: not readable with this key (HTTP {st})")
    m_out = []
    for m in models:
        langs = m.get("languages") or []
        jv = [l for l in langs if (l.get("language_id") or "").lower() in ("jv", "jav", "jw")
              or "javanese" in (l.get("name") or "").lower()]
        id_ = [l for l in langs if (l.get("language_id") or "").lower() in ("id", "ind")]
        m_out.append({"model_id": m.get("model_id"), "name": m.get("name"),
                      "can_do_tts": m.get("can_do_text_to_speech"),
                      "javanese": bool(jv), "indonesian": bool(id_), "n_languages": len(langs),
                      "max_chars": m.get("maximum_text_length_per_request")})
    st, data, _ = call("GET", "/v1/voices", key)
    if st != 200:
        print(f"voices: not readable with this key (HTTP {st})")
        data = b'{"voices": []}'
    voices = [{"voice_id": v.get("voice_id"), "name": v.get("name"), "category": v.get("category"),
               "labels": v.get("labels"), "verified_languages": [l.get("language") for l in v.get("verified_languages") or []]}
              for v in json.loads(data).get("voices", [])]
    st, data, _ = call("GET", "/v1/user/subscription", key)
    sub = json.loads(data) if st == 200 else {}
    out = {"models": m_out, "voices": voices,
           "subscription": {k: sub.get(k) for k in ("tier", "character_count", "character_limit")}}
    json.dump(out, open(os.path.join(ROOT, "data", "elevenlabs_discovery.json"), "w"), ensure_ascii=False, indent=1)
    print("models (tts):")
    for m in m_out:
        if m["can_do_tts"]:
            print(f"  {m['model_id']:28} langs={m['n_languages']:3} javanese={m['javanese']} indonesian={m['indonesian']}")
    print(f"voices: {len(voices)}")
    for v in voices[:40]:
        lab = v["labels"] or {}
        print(f"  {v['voice_id']}  {v['name'][:22]:22} {v['category'] or '':10} {lab.get('gender','')}/{lab.get('accent','')}/{lab.get('age','')}  verified={v['verified_languages'][:4]}")
    print("subscription:", out["subscription"])


def generate(key, model, lang, voices, field="tts_text"):
    tests = json.load(open(os.path.join(ROOT, "data", "voice_test_set.json")))["items"]
    log, chars = [], 0
    for label, vid in voices.items():
        d = os.path.join(ROOT, "media", "tts_pilot", label)
        os.makedirs(d, exist_ok=True)
        for t in tests:
            dst = os.path.join(d, t["id"] + ".mp3")
            if os.path.exists(dst):
                continue
            fld = field.replace("{voice}", label.split("_")[0])  # ujang_r2 -> ujang
            if fld not in t:
                sys.exit(f"text field {fld!r} missing in test set; nothing sent for {label}")
            body = {"text": t[fld], "model_id": model}
            if lang:
                body["language_code"] = lang
            st, data, hdr = call("POST", f"/v1/text-to-speech/{vid}?output_format=mp3_44100_128", key, body, "audio/mpeg")
            if st != 200 and lang:
                # language_code not accepted by this model: retry without it, and record that
                body.pop("language_code")
                st, data, hdr = call("POST", f"/v1/text-to-speech/{vid}?output_format=mp3_44100_128", key, body, "audio/mpeg")
                lang_used = None
            else:
                lang_used = lang
            entry = {"voice": label, "voice_id": vid, "id": t["id"], "model": model, "language_code": lang_used,
                     "text": body["text"], "status": st}
            if st == 200:
                open(dst, "wb").write(data)
                chars += len(body["text"])
                entry["file"] = os.path.relpath(dst, ROOT)
            else:
                entry["error"] = data[:300].decode("utf-8", "replace")
                print("FAIL", label, t["id"], st, entry["error"][:160])
            log.append(entry)
            time.sleep(0.3)
    lp = os.path.join(ROOT, "data", "tts_pilot_log.json")
    old = json.load(open(lp)) if os.path.exists(lp) else []
    json.dump(old + log, open(lp, "w"), ensure_ascii=False, indent=1)
    ok = sum(1 for e in log if e["status"] == 200)
    print(f"generated {ok}/{len(log)} clips, ~{chars} characters billed")


VOICE_IDS = {"ujang": "KCiLcCPs7bkrLUKGPXsU", "putri": "I7sakys8pBZ1Z5f0UhT9"}


def variants(key, spec_path, out_label, model="eleven_v3", lang="jv"):
    """Generate per-item variants (text + speed) from a spec file into media/tts_pilot/<voice>_<out_label>/."""
    spec = json.load(open(spec_path))["variants"]
    log, chars = [], 0
    for sp in spec:
        d = os.path.join(ROOT, "media", "tts_pilot", f"{sp['voice']}_{out_label}")
        os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, f"{sp['id']}_{sp['v']}.mp3")
        if os.path.exists(dst):
            continue
        body = {"text": sp["text"], "model_id": model, "language_code": lang,
                "voice_settings": {"speed": sp.get("speed", 1.0)}}
        st, data, _ = call("POST", f"/v1/text-to-speech/{VOICE_IDS[sp['voice']]}?output_format=mp3_44100_128",
                           key, body, "audio/mpeg")
        entry = {"round": out_label, **{k: sp[k] for k in ("id", "voice", "v", "text")},
                 "speed": sp.get("speed", 1.0), "model": model, "language_code": lang, "status": st}
        if st != 200:
            entry["error"] = data[:300].decode("utf-8", "replace")
            log.append(entry)
            print("FAIL", sp["voice"], sp["id"], sp["v"], st, entry["error"][:200])
            break  # stop on first error, no silent fallback
        open(dst, "wb").write(data)
        chars += len(sp["text"])
        entry["file"] = os.path.relpath(dst, ROOT)
        log.append(entry)
        time.sleep(0.3)
    lp = os.path.join(ROOT, "data", "tts_pilot_log.json")
    old = json.load(open(lp)) if os.path.exists(lp) else []
    json.dump(old + log, open(lp, "w"), ensure_ascii=False, indent=1)
    print(f"generated {sum(e['status'] == 200 for e in log)}/{len(spec)} variant clips, ~{chars} characters billed")


def convert(key, src, voice, dst, model="eleven_multilingual_sts_v2"):
    """Speech-to-speech (voice changer): re-voice an approved clip with another voice, keeping its pronunciation."""
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile(delete=False) as out:
        out_path = out.name
    args = ["curl", "-sS", "-X", "POST", f"{API}/v1/speech-to-speech/{VOICE_IDS[voice]}?output_format=mp3_44100_128",
            "-K", "-", "-o", out_path, "-w", "%{http_code}", "-A", "tts-pilot/1.0", "--max-time", "120",
            "-F", f"audio=@{src}", "--form-string", f"model_id={model}",
            "--form-string", "remove_background_noise=false"]
    r = subprocess.run(args, input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
    data = open(out_path, "rb").read(); os.unlink(out_path)
    st = int(r.stdout.strip() or 0) if r.returncode == 0 else 0
    entry = {"round": "sts", "voice": voice, "source_clip": os.path.relpath(src, ROOT), "model": model, "status": st}
    if st == 200:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "wb").write(data)
        entry["file"] = os.path.relpath(dst, ROOT)
        print("converted ->", entry["file"])
    else:
        entry["error"] = (data or r.stderr.encode())[:300].decode("utf-8", "replace")
        print("FAIL", st, entry["error"][:240])
    lp = os.path.join(ROOT, "data", "tts_pilot_log.json")
    old = json.load(open(lp)) if os.path.exists(lp) else []
    json.dump(old + [entry], open(lp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["discover", "generate", "variants", "convert"])
    ap.add_argument("--spec", default="data/voice_round3.json")
    ap.add_argument("--label", default="r3")
    ap.add_argument("--src")
    ap.add_argument("--voice")
    ap.add_argument("--out")
    ap.add_argument("--model", default="eleven_v3")
    ap.add_argument("--lang", default="")
    ap.add_argument("--voices", nargs="*", default=[])
    ap.add_argument("--field", default="tts_text", help="text field; {voice} is replaced by the label")
    a = ap.parse_args()
    key = api_key()
    if a.cmd == "discover":
        discover(key)
    elif a.cmd == "convert":
        convert(key, os.path.join(ROOT, a.src), a.voice, os.path.join(ROOT, a.out))
    elif a.cmd == "variants":
        variants(key, os.path.join(ROOT, a.spec), a.label)
    else:
        generate(key, a.model, a.lang, dict(v.split("=", 1) for v in a.voices), a.field)
