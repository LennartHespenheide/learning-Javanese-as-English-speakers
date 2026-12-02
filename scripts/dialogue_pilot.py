#!/usr/bin/env python3
"""Dialogue voice pilot: whole scenes from ElevenLabs, compared against the original stitched recordings.

Scenes come from the built app data (web/src/data/course.json), so the text is the final, respelled lesson text.
Casting and optional audio tags: data/voice_cast.json. TTS input respelling: scripts/tts_rules.py (pilot-approved).

  plan                         write data/dialogue_pilot_input.json (what would be sent; no API calls)
  voices [--lang id]           search the ElevenLabs voice library for casting candidates
  generate VARIANT [--model M] call the API. Variants:
        scene           POST /v1/text-to-dialogue, one request per scene, plain text
        scene_directed  same, with the audio tags from voice_cast.json
        lines           POST /v1/text-to-speech per line, with previous_text/next_text for continuity
  split VARIANT                cut scene audio into per-line clips at the longest pauses (scene variants)
  sheet                        build dialogue_pilot.html (contact sheet with ratings + CSV export)

Output: media/dialogue_pilot/<variant>_<model>/<scene>/full.mp3 and lines/NN.m4a.
The API key is read from .env (ELEVENLABS_API_KEY) and never printed. Standard library + macOS afconvert only.
Usage: python3 -I scripts/dialogue_pilot.py <command> [--lesson 1]
"""
import argparse, array, html, json, math, os, subprocess, sys, tempfile, time, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from tts_rules import tts_input  # noqa: E402
from tts_pilot import api_key  # noqa: E402

API = "https://api.elevenlabs.io"
OUT = os.path.join(ROOT, "media", "dialogue_pilot")
CAST = json.load(open(os.path.join(ROOT, "data", "voice_cast.json"), encoding="utf-8"))
MAX_CHARS = 2000  # docs: keep text-to-dialogue requests at or below ~2,000 characters


def call(path, key, body, accept="audio/mpeg"):
    """POST via system curl (macOS trust store). Key goes in a curl config on stdin, never argv."""
    with tempfile.TemporaryDirectory() as td:
        out, hdr = os.path.join(td, "out"), os.path.join(td, "hdr")
        args = ["curl", "-sS", "-X", "POST", API + path, "-K", "-", "-o", out, "-D", hdr, "-w", "%{http_code}",
                "-H", "Content-Type: application/json", "-H", f"Accept: {accept}", "-A", "dialogue-pilot/1.0",
                "--max-time", "300", "--data-binary", json.dumps(body, ensure_ascii=False)]
        r = subprocess.run(args, input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
        if r.returncode != 0:
            return 0, r.stderr.encode(), {}
        headers = {}
        for line in open(hdr, encoding="latin-1"):
            k, _, v = line.partition(":")
            if v:
                headers[k.strip().lower()] = v.strip()
        return int(r.stdout.strip() or 0), open(out, "rb").read(), headers


def scenes(lesson):
    course = json.load(open(os.path.join(ROOT, "web", "src", "data", "course.json"), encoding="utf-8"))
    L = next(l for l in course["lessons"] if l["n"] == lesson)
    return L["dialogues"]


def build_plan(lesson, only=None):
    plan, missing = [], set()
    for d in scenes(lesson):
        if only and d["id"] not in only:
            continue
        lines = []
        for i, ln in enumerate(d["lines"]):
            label = CAST["speakers"].get(ln["s"])
            v = CAST["voices"].get(label or "", {})
            if not v.get("id"):
                missing.add(f"{ln['s']} -> {label}")
            tag = CAST.get("direction", {}).get(d["id"], {}).get(str(i), "")
            lines.append({"i": i, "speaker": ln["s"], "voice": label, "voice_id": v.get("id"), "jv": ln["jv"],
                          "en": ln["en"], "original_audio": f"media/audio/{ln['a']}.mp3",
                          "tts": tts_input(ln["jv"], v.get("rules", "ujang")), "tag": tag})
        chars = sum(len(l["tts"]) for l in lines)
        plan.append({"scene": d["id"], "title": d["title"], "setting": d["setting"], "chars": chars, "lines": lines})
    return plan, sorted(missing)


def cmd_plan(a):
    plan, missing = build_plan(a.lesson)
    json.dump({"lesson": a.lesson, "scenes": plan}, open(os.path.join(ROOT, "data", "dialogue_pilot_input.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in plan:
        print(f"{s['scene']}  {s['title']:24} {len(s['lines']):2} lines  {s['chars']:4} chars")
        for l in s["lines"]:
            print(f"    {l['speaker']:10} {l['voice'] or '?':14} {l['tag'] + ' ' if l['tag'] else ''}{l['tts']}")
    print(f"total ~{sum(s['chars'] for s in plan)} characters per variant")
    if missing:
        print("UNCAST:", "; ".join(missing))


def cmd_voices(a):
    key = api_key()
    q = f"/v1/shared-voices?page_size=60&language={a.lang}" + (f"&gender={a.gender}" if a.gender else "")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "o")
        r = subprocess.run(["curl", "-sS", API + q, "-K", "-", "-o", out, "-w", "%{http_code}", "-A", "dialogue-pilot/1.0"],
                           input=f'header = "xi-api-key: {key}"\n', capture_output=True, text=True)
        if r.stdout.strip() != "200":
            sys.exit(f"voice library: HTTP {r.stdout.strip()} {open(out).read()[:200] if os.path.exists(out) else ''}")
        data = json.load(open(out))
    rows = []
    for v in data.get("voices", []):
        rows.append({k: v.get(k) for k in ("voice_id", "public_owner_id", "name", "gender", "age", "accent", "language",
                                           "use_case", "descriptive", "usage_character_count_1y", "preview_url")})
        print(f"{v.get('voice_id')}  {(v.get('name') or '')[:28]:28} {v.get('gender') or '':7} {v.get('age') or '':12} "
              f"{v.get('accent') or '':12} {v.get('descriptive') or ''}")
    json.dump(rows, open(os.path.join(ROOT, "data", f"voice_library_{a.lang}.json"), "w"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} voices -> data/voice_library_{a.lang}.json (listen via preview_url before casting)")


def cmd_generate(a):
    plan, missing = build_plan(a.lesson, a.scene)
    if missing:
        sys.exit("cast these speakers in data/voice_cast.json first: " + "; ".join(missing))
    key = api_key()
    vdir = os.path.join(OUT, f"{a.variant}_{a.model}")
    log, billed = [], 0
    for s in plan:
        sdir = os.path.join(vdir, s["scene"])
        os.makedirs(sdir, exist_ok=True)
        if a.variant.startswith("scene"):
            dst = os.path.join(sdir, "full.mp3")
            if os.path.exists(dst):
                continue
            directed = a.variant == "scene_directed"
            inputs = [{"text": (l["tag"] + " " if directed and l["tag"] else "") + l["tts"], "voice_id": l["voice_id"]}
                      for l in s["lines"]]
            if sum(len(x["text"]) for x in inputs) > MAX_CHARS:
                sys.exit(f"{s['scene']}: over {MAX_CHARS} characters; split the scene first")
            body = {"inputs": inputs, "model_id": a.model, "language_code": "jv"}
            if a.seed is not None:
                body["seed"] = a.seed
            st, data, hdr = call("/v1/text-to-dialogue?output_format=mp3_44100_128", key, body)
            entry = {"scene": s["scene"], "variant": a.variant, "model": a.model, "status": st,
                     "request_id": hdr.get("request-id"), "inputs": inputs}
            if st == 200:
                open(dst, "wb").write(data)
                billed += sum(len(x["text"]) for x in inputs)
            else:
                entry["error"] = data[:300].decode("utf-8", "replace")
                print("FAIL", s["scene"], st, entry["error"][:200])
            log.append(entry)
        else:  # per-line TTS with neighbouring text as context
            ldir = os.path.join(sdir, "lines")
            os.makedirs(ldir, exist_ok=True)
            for l in s["lines"]:
                dst = os.path.join(ldir, f"{l['i']:02d}.mp3")
                if os.path.exists(dst):
                    continue
                i = l["i"]
                body = {"text": l["tts"], "model_id": a.model, "language_code": "jv"}
                if i > 0:
                    body["previous_text"] = s["lines"][i - 1]["tts"][-100:]
                if i + 1 < len(s["lines"]):
                    body["next_text"] = s["lines"][i + 1]["tts"][:100]
                st, data, hdr = call(f"/v1/text-to-speech/{l['voice_id']}?output_format=mp3_44100_128", key, body)
                if st in (400, 422) and ("previous_text" in body or "next_text" in body):
                    body.pop("previous_text", None)
                    body.pop("next_text", None)  # model may not support context: retry plain, and log it
                    st, data, hdr = call(f"/v1/text-to-speech/{l['voice_id']}?output_format=mp3_44100_128", key, body)
                    l["context"] = False
                entry = {"scene": s["scene"], "line": i, "variant": a.variant, "model": a.model, "status": st,
                         "context": l.get("context", True), "text": body["text"]}
                if st == 200:
                    open(dst, "wb").write(data)
                    billed += len(body["text"])
                else:
                    entry["error"] = data[:300].decode("utf-8", "replace")
                    print("FAIL", s["scene"], i, st, entry["error"][:200])
                log.append(entry)
                time.sleep(0.3)
    lp = os.path.join(ROOT, "data", "dialogue_pilot_log.json")
    old = json.load(open(lp)) if os.path.exists(lp) else []
    json.dump(old + log, open(lp, "w"), ensure_ascii=False, indent=1)
    print(f"{sum(1 for e in log if e['status'] == 200)}/{len(log)} requests ok, ~{billed} characters billed")


# --- splitting scene audio into lines -------------------------------------------------------------------------
WIN_MS, SIL_DB, MIN_GAP_MS = 10, -35, 120


def decode(src):
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "in.wav")
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", src, raw], check=True, capture_output=True)
        w = wave.open(raw)
        ch, sr = w.getnchannels(), w.getframerate()
        mono = array.array("h", w.readframes(w.getnframes()))[::ch]
        w.close()
    return mono, sr


def write_clip(samples, sr, dst):
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "c.wav")
        w = wave.open(wav, "wb")
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes(samples.tobytes())
        w.close()
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "96000" if sr >= 32000 else "48000", wav, dst], check=True, capture_output=True)


def choose_cuts(gaps, first, last, weights):
    """Pick len(weights)-1 cut gaps so each segment's length fits its line's share of the text, preferring long pauses.

    Dynamic programming over candidate gaps (in time order). A segment's expected length is proportional to its
    line's weight (characters); cost = squared relative length error minus a bonus for long pauses.
    """
    n, G = len(weights), len(gaps)
    if G < n - 1:
        return sorted(gaps, key=lambda g: g[1])
    gaps = sorted(gaps, key=lambda g: g[1])
    speech = (last - first) - sum(g[0] for g in gaps) * 0.5  # rough speech+pause budget
    total_w = sum(weights)
    exp = [speech * w / total_w for w in weights]
    starts = [first] + [(g[1] + g[2]) // 2 for g in gaps]
    ends = [(g[1] + g[2]) // 2 for g in gaps] + [last]

    def seg_cost(k, a, b):  # line k covers starts[a] .. ends[b]
        d = ends[b] - starts[a]
        return ((d - exp[k]) / max(exp[k], 1)) ** 2

    INF = float("inf")
    # best[k][j]: lines 0..k placed, line k ends at gap j (cut j); j in 0..G-1 for k < n-1
    best = [[INF] * G for _ in range(n)]
    back = [[-1] * G for _ in range(n)]
    for j in range(G):
        best[0][j] = seg_cost(0, 0, j) - 0.6 * min(gaps[j][0] / 60, 1.0)
    for k in range(1, n - 1):
        for j in range(k, G):
            for p in range(k - 1, j):
                if best[k - 1][p] == INF:
                    continue
                c = best[k - 1][p] + seg_cost(k, p + 1, j) - 0.6 * min(gaps[j][0] / 60, 1.0)
                if c < best[k][j]:
                    best[k][j], back[k][j] = c, p
    # last line runs from after cut p to the end
    fin, arg = INF, -1
    for p in range(n - 2, G):
        if best[n - 2][p] < INF:
            c = best[n - 2][p] + seg_cost(n - 1, p + 1, G)
            if c < fin:
                fin, arg = c, p
    cuts, k, j = [], n - 2, arg
    while k >= 0 and j >= 0:
        cuts.append(gaps[j])
        j, k = back[k][j], k - 1
    return sorted(cuts, key=lambda g: g[1])


def split_scene(src, n_lines, ldir, weights=None):
    mono, sr = decode(src)
    win = sr * WIN_MS // 1000
    rms = [math.sqrt(sum(x * x for x in mono[i:i + win]) / max(1, len(mono[i:i + win]))) for i in range(0, len(mono), win)]
    peak = max(rms) or 1
    silent = [20 * math.log10(max(r, 1) / peak) < SIL_DB for r in rms]
    first = next(i for i, s in enumerate(silent) if not s)
    last = len(silent) - next(i for i, s in enumerate(reversed(silent)) if not s)
    gaps, i = [], first
    while i < last:  # silent runs inside the speech
        if silent[i]:
            j = i
            while j < last and silent[j]:
                j += 1
            if (j - i) * WIN_MS >= MIN_GAP_MS:
                gaps.append((j - i, i, j))
            i = j
        else:
            i += 1
    if weights:
        cuts = choose_cuts(gaps, first, last, weights)
    else:
        cuts = sorted(sorted(gaps, reverse=True)[:n_lines - 1], key=lambda g: g[1])
    ok = len(cuts) == n_lines - 1
    bounds = [first] + [c for g in cuts for c in ((g[1] + g[2]) // 2, (g[1] + g[2]) // 2)] + [last]
    os.makedirs(ldir, exist_ok=True)
    pad = 8  # windows (80 ms)
    for k in range(len(bounds) // 2):
        a, b = max(0, bounds[2 * k] - pad), min(len(rms), bounds[2 * k + 1] + pad)
        write_clip(mono[a * win:b * win], sr, os.path.join(ldir, f"{k:02d}.m4a"))
    shortest = min((g[0] * WIN_MS for g in cuts), default=0)
    return ok, len(cuts) + 1, shortest


def cmd_split(a):
    plan, _ = build_plan(a.lesson)
    vdir = os.path.join(OUT, f"{a.variant}_{a.model}")
    report = {}
    for s in plan:
        src = os.path.join(vdir, s["scene"], "full.mp3")
        if not os.path.exists(src):
            continue
        directed = a.variant == "scene_directed"
        weights = [len(l["tts"]) + (12 if directed and l["tag"] else 0) + 6 for l in s["lines"]]  # +6: turn overhead
        ok, got, shortest = split_scene(src, len(s["lines"]), os.path.join(vdir, s["scene"], "lines"), weights)
        report[s["scene"]] = {"lines": len(s["lines"]), "segments": got, "clean": ok, "shortest_cut_ms": shortest}
        print(f"{s['scene']}: {got}/{len(s['lines'])} segments, shortest pause used {shortest} ms{'' if ok else '  CHECK'}")
    json.dump(report, open(os.path.join(vdir, "split_report.json"), "w"), indent=1)


def cmd_lines_full(a):
    """lines variant: also join the per-line clips into one scene file (0.4 s pause) for whole-scene listening."""
    plan, _ = build_plan(a.lesson)
    vdir = os.path.join(OUT, f"lines_{a.model}")
    for s in plan:
        ldir = os.path.join(vdir, s["scene"], "lines")
        files = [os.path.join(ldir, f"{l['i']:02d}.mp3") for l in s["lines"]]
        if not all(os.path.exists(f) for f in files):
            continue
        out, sr = array.array("h"), None
        for f in files:
            m, sr = decode(f)
            out.extend(m)
            out.extend(array.array("h", [0]) * int(sr * 0.4))
        write_clip(out, sr, os.path.join(vdir, s["scene"], "full.m4a"))
    print("joined line clips per scene")


# --- contact sheet ------------------------------------------------------------------------------------------
LABELS = {"scene_eleven_v3": "A · whole scene (v3)", "scene_directed_eleven_v3": "B · whole scene + mood tags (v3)",
          "scene_directed_eleven_v4": "C · whole scene + mood tags (v4)", "lines_eleven_v3": "D · line by line (v3)"}


def cmd_sheet(a):
    plan, _ = build_plan(a.lesson)
    e = html.escape
    sp = os.path.join(OUT, "stt_check.json")
    stt = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    variants = sorted((d for d in os.listdir(OUT) if os.path.isdir(os.path.join(OUT, d))),
                      key=lambda d: LABELS.get(d, "Z" + d)) if os.path.isdir(OUT) else []
    secs = []
    for s in plan:
        orig = json.dumps([l["original_audio"] for l in s["lines"]])
        blocks = [f'<div class="v"><div class="vh"><span class="tag orig">Original (stitched drill clips)</span>'
                  f'<button class="seq" data-files=\'{e(orig)}\'>▶ Play scene</button></div></div>']
        for v in variants:
            sd = os.path.join(OUT, v, s["scene"])
            full = next((f for f in ("full.mp3", "full.m4a") if os.path.exists(os.path.join(sd, f))), None)
            if not full:
                continue
            lines = []
            for l in s["lines"]:
                clip = next((f"lines/{l['i']:02d}.{x}" for x in ("m4a", "mp3")
                             if os.path.exists(os.path.join(sd, "lines", f"{l['i']:02d}.{x}"))), None)
                src = f"media/dialogue_pilot/{v}/{s['scene']}/{clip}" if clip else ""
                chk = stt.get(f"{v}|{s['scene']}|{l['i']}")
                heard = ""
                if chk and chk.get("heard") is not None:
                    flag = chk["score"] < 0.7
                    heard = (f'<div class="heard{" flag" if flag else ""}">{"⚠ check · " if flag else ""}machine heard: '
                             f'“{e(chk["heard"])}”</div>')
                lines.append(f'<li><button class="one" data-src="{e(src)}" {"" if clip else "disabled"}>▶</button>'
                             f'<span class="spk">{e(l["speaker"])}</span> {e(l["jv"])}'
                             f'<label class="bad"><input type="checkbox" data-k="{e(s["scene"])}|{e(v)}|line{l["i"]}">off</label>{heard}</li>')
            n_flag = sum(1 for l in s["lines"] if (stt.get(f"{v}|{s['scene']}|{l['i']}") or {}).get("score", 1) < 0.7)
            radios = "".join(f'<label><input type="radio" name="{e(s["scene"])}|{e(v)}" value="{n}">{n}</label>' for n in range(1, 6))
            blocks.append(
                f'<div class="v"><div class="vh"><span class="tag" title="{e(v)}">{e(LABELS.get(v, v))}</span>'
                f'<audio controls preload="none" src="media/dialogue_pilot/{e(v)}/{e(s["scene"])}/{full}"></audio>'
                f'<span class="r" data-k="{e(s["scene"])}|{e(v)}">{radios}</span></div>'
                f'<input class="c" data-k="{e(s["scene"])}|{e(v)}" placeholder="pacing, emotion, wrong sounds…">'
                f'<details><summary>Lines (tick “off” for a line that sounds wrong or is cut badly)'
                f'{f" · ⚠ {n_flag} to check" if n_flag else ""}</summary><ol>{"".join(lines)}</ol></details></div>')
        script = "".join(f'<li><b>{e(l["speaker"])}</b> {e(l["jv"])} <span class="en">{e(l["en"] or "")}</span></li>' for l in s["lines"])
        secs.append(f'<section><h2>{e(s["title"])}</h2><p class="set">{e(s["setting"])}</p>'
                    f'<details><summary>Script</summary><ol class="script">{script}</ol></details>{"".join(blocks)}</section>')
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dialogue Voice Pilot</title><style>
:root{{--bg:#fff;--fg:#1f2328;--mut:#6b7280;--card:#fff;--line:#e5e7eb;--acc:#c2410c}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,system-ui,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:24px 16px 80px}}.lead,.set,.en{{color:var(--mut)}}
section{{border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:16px 0}}h2{{margin:0}}
.v{{border-top:1px solid var(--line);padding:10px 0}}.vh{{display:flex;flex-wrap:wrap;gap:10px;align-items:center}}
.tag{{font-weight:600;color:var(--acc);min-width:170px}}.tag.orig{{color:var(--fg)}}audio{{height:32px;width:260px;max-width:100%}}
.r label{{margin-right:6px;font-size:13px}}.c{{width:100%;box-sizing:border-box;margin-top:6px;padding:5px 7px;border:1px solid var(--line);border-radius:6px}}
button{{background:var(--acc);color:#fff;border:0;border-radius:999px;padding:5px 12px;cursor:pointer}}button:disabled{{opacity:.3}}
ol{{padding-left:22px}}li{{margin:3px 0}}.spk{{font-weight:600;margin:0 6px}}.bad{{margin-left:8px;font-size:12px;color:var(--mut)}}
.heard{{font-size:12px;color:var(--mut);margin-left:34px}}.heard.flag{{color:#b45309;font-weight:600}}
summary{{cursor:pointer;color:var(--mut);font-size:13px;margin-top:6px}}#x{{padding:10px 18px;font-size:15px;border-radius:8px}}
</style></head><body><main><h1>Dialogue voice pilot · Lesson {a.lesson}</h1>
<p class="lead">Each scene: first the original course recordings played back to back (as the app does now), then generated versions.
Rate the whole scene 1–5 for how natural it sounds as a conversation (pacing, emotion, pronunciation). Open “Lines” to check single
lines; tick “off” where a line sounds wrong or is cut badly. Under each line: what speech recognition heard (it often mishears
Javanese, so treat it as a hint; ⚠ marks lines worth a careful listen, e.g. a switch to Indonesian or a bad cut).
Ratings stay in this browser until you export.</p>
{"".join(secs)}<button id="x">Export CSV</button></main>
<script>
const K="dialogue-pilot-l{a.lesson}";let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}};const A=new Audio();
document.querySelectorAll(".seq").forEach(b=>b.onclick=()=>{{const f=JSON.parse(b.dataset.files);let i=0;
 const next=()=>{{if(i<f.length){{A.src=f[i++];A.play()}}}};A.onended=()=>setTimeout(next,350);next()}});
document.querySelectorAll(".one").forEach(b=>b.onclick=()=>{{A.onended=null;A.src=b.dataset.src;A.play()}});
document.querySelectorAll(".r").forEach(g=>{{const k=g.dataset.k;g.querySelectorAll("input").forEach(i=>{{
 if(S[k]&&S[k].score==i.value)i.checked=true;i.onchange=()=>{{S[k]={{...(S[k]||{{}}),score:i.value}};save()}}}})}});
document.querySelectorAll(".c").forEach(i=>{{const k=i.dataset.k;if(S[k])i.value=S[k].comment||"";i.oninput=()=>{{S[k]={{...(S[k]||{{}}),comment:i.value}};save()}}}});
document.querySelectorAll(".bad input").forEach(i=>{{const k=i.dataset.k;i.checked=!!S[k];i.onchange=()=>{{if(i.checked)S[k]=1;else delete S[k];save()}}}});
document.getElementById("x").onclick=()=>{{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';let csv="scene,variant,item,score,comment\\n";
 for(const [k,v] of Object.entries(S)){{const p=k.split("|");csv+=[p[0],p[1],p[2]||"scene",typeof v==="object"?v.score||"":"off",typeof v==="object"?v.comment||"":""].map(q).join(",")+"\\n"}}
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{{type:"text/csv"}}));a.download="dialogue_pilot_ratings_l{a.lesson}.csv";a.click()}};
</script></body></html>'''
    open(os.path.join(ROOT, "dialogue_pilot.html"), "w", encoding="utf-8").write(page)
    print(f"wrote dialogue_pilot.html ({len(variants)} generated variants found)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["plan", "voices", "generate", "split", "lines_full", "sheet"])
    ap.add_argument("variant", nargs="?", default="scene_directed", choices=["scene", "scene_directed", "lines"])
    ap.add_argument("--lesson", type=int, default=1)
    ap.add_argument("--model", default="eleven_v3")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--lang", default="id")
    ap.add_argument("--gender")
    ap.add_argument("--scene", action="append", help="limit generate to these scene ids (repeatable)")
    a = ap.parse_args()
    {"plan": cmd_plan, "voices": cmd_voices, "generate": cmd_generate, "split": cmd_split,
     "lines_full": cmd_lines_full, "sheet": cmd_sheet}[a.command](a)
