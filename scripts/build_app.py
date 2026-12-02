#!/usr/bin/env python3
"""Build the web app's data and media from the extracted course.

  web/src/data/course.json   lessons with words/phrases/sentences, readings, grammar notes (compact)
  web/public/audio/<id>.mp3  only the original recordings the app references
  web/public/audio/scenes/<scene>/NN.m4a  generated scene audio picked in data/scene_audio.json

No user data is involved: the output is static content only.
Usage: python3 -I scripts/build_app.py
"""
import array, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
WEB = os.path.join(ROOT, "web")
DATA_OUT = os.path.join(WEB, "src", "data")
AUDIO_OUT = os.path.join(WEB, "public", "audio")
os.makedirs(DATA_OUT, exist_ok=True)
os.makedirs(AUDIO_OUT, exist_ok=True)


def key(s):
    return re.sub(r"[^\w\s-]", "", re.sub(r"\(.*?\)", "", s.lower())).strip()


course = json.load(open(os.path.join(DATA, "course.json")))
items = json.load(open(os.path.join(DATA, "items.json")))
vocab = json.load(open(os.path.join(DATA, "vocabulary.json")))
readings = {r["lesson"]: r for r in json.load(open(os.path.join(DATA, "readings.json")))}
grammar = json.load(open(os.path.join(DATA, "grammar.json")))
corr = json.load(open(os.path.join(DATA, "corrections.json")))["items"]

# Course-wide respelling to standard modern Javanese (data/spelling.json, STYLE_GUIDE.md). Spelling only.
_sp = json.load(open(os.path.join(DATA, "spelling.json")))
_words = sorted(_sp["words"], key=len, reverse=True)
_sp_re = re.compile(r"(?<![\w/-])(" + "|".join(re.escape(w) for w in _words) + r")(?![\w/-])", re.IGNORECASE)


def respell(text):
    if not text:
        return text
    for junk in _sp["strip"]:
        text = text.replace(junk, "")
    def sub(m):
        new = _sp["words"][m.group(1).lower()]
        return new[0].upper() + new[1:] if m.group(1)[0].isupper() else new
    text = _sp_re.sub(sub, text)
    text = re.sub(r"\b(\w+) \((\1)\)", r"\1", text, flags=re.I)  # "gria (griya)" respelled to "griya (griya)" -> "griya"
    return re.sub(r"^[.\s]+", "", text)


# Curated lesson content (data/lessons/Lnn.json): titles, intro, goals, tips, item and vocabulary overrides.
LESSON_DIR = os.path.join(DATA, "lessons")
curated = {}
for fn in sorted(os.listdir(LESSON_DIR)) if os.path.isdir(LESSON_DIR) else []:
    m = re.fullmatch(r"L(\d+)\.json", fn)
    if m:
        curated[int(m.group(1))] = json.load(open(os.path.join(LESSON_DIR, fn), encoding="utf-8"))
overrides = {}
for c in curated.values():
    overrides.update(c.get("items", {}))
    overrides.update(c.get("vocabulary", {}))

# Dialogues with curated scenes (data/dialogue_scenes.json); their lines leave the plain sentence lists.
dialogues_raw = {d["id"]: d for d in json.load(open(os.path.join(DATA, "dialogues.json")))}
scenes = json.load(open(os.path.join(DATA, "dialogue_scenes.json")))["scenes"]
scene_audio = json.load(open(os.path.join(DATA, "scene_audio.json")))["scenes"]


# --- Syllable timings for the dialogue subtitles (data/alignment.json from scripts/align_scenes.py) ---
ALIGN_PATH = os.path.join(DATA, "alignment.json")
alignment = json.load(open(ALIGN_PATH, encoding="utf-8")) if os.path.exists(ALIGN_PATH) else {}
VOWELS = set("aeiouéèêåAEIOUÉÈÊ")
DIGRAPHS = ("ng", "ny", "dh", "th", "kh", "sy")


def syllable_spans(text):
    """Split text into spans that join back to the text exactly; each span is one written syllable plus any
    spaces or punctuation after it. Rule of thumb: V.CV and VC.CV, with ng/ny/dh/th as one consonant."""
    spans, i, n = [], 0, len(text)
    while i < n:
        if not text[i].isalpha():  # leading punctuation joins the first syllable
            j = i
            while j < n and not text[j].isalpha():
                j += 1
            if spans:
                spans[-1][1] = j
            else:
                spans.append([i, j])
            i = j
            continue
        j = i  # one word
        while j < n and (text[j].isalpha() or text[j] in "-'"):
            j += 1
        w = text[i:j]
        units, k = [], 0  # letters grouped into consonant units and vowels
        while k < len(w):
            two = w[k:k + 2].lower()
            if two in DIGRAPHS and not (len(w) > k + 2 and w[k + 2].lower() in "aeiouéèê" and two == "ng" and False):
                units.append((k, k + 2, False)); k += 2
            else:
                units.append((k, k + 1, w[k] in VOWELS)); k += 1
        vow = [u for u, x in enumerate(units) if x[2]]
        cuts = []
        for a, b in zip(vow, vow[1:]):
            cons = [u for u in range(a + 1, b) if units[u][1] - units[u][0] >= 1 and not units[u][2] and w[units[u][0]] not in "-'"]
            if not cons:
                cuts.append(units[b][0])
            elif len(cons) == 1:
                cuts.append(units[cons[0]][0])
            else:
                cuts.append(units[cons[1]][0])
        starts = [0] + cuts
        ends = cuts + [len(w)]
        for s, e in zip(starts, ends):
            spans.append([i + s, i + e])
        i = j
    return spans


def syllable_times(text, chars):
    """[[syllable text, start_ms, end_ms], ...] from per-character times, or None if they don't fit the text."""
    if "".join(c[0] for c in chars) != text:
        return None
    out = []
    for a, b in syllable_spans(text):
        letters = [chars[k] for k in range(a, b) if text[k].isalpha()] or [chars[a]]
        out.append([text[a:b], letters[0][1], letters[-1][2]])
    return out


def level(path):
    """Loudness proxy for a clip: 95th percentile of absolute sample values. Returns (level, samples, rate)."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from dialogue_pilot import decode
    samples, sr = decode(path)
    return sorted(abs(x) for x in samples)[int(len(samples) * 0.95)] or 1, samples, sr


def write_clip(samples, sr, dst):
    from dialogue_pilot import write_clip as wc
    wc(samples, sr, dst)

dialogues_by_lesson, in_dialogue = {}, set()
for sc in scenes:
    # A long source dialogue can be split into several scenes: "source" + "range" [first, last] (source line indices).
    d = dialogues_raw[sc.get("source", sc["id"])]
    lo, hi = sc.get("range", [0, len(d["lines"]) - 1])
    lines = []
    for i, l in enumerate(d["lines"]):
        k = str(i)
        if not lo <= i <= hi or i in sc.get("drop", []):  # line leaves the scene (merged into another, or a contradicting drill)
            continue
        if k in sc.get("s", {}):
            spk = sc["s"][k]
        elif "alternate" in sc:
            spk = sc["alternate"][i % 2]
        else:
            spk = sc.get("speakers", {}).get(l["speaker"] or "-", l["speaker"])
        lines.append({"s": spk, "jv": respell(sc.get("jv", {}).get(k, l["jv"])), "en": sc.get("en", {}).get(k, l["en"]),
                      "a": l["audio"], "id": l["itemId"], "note": sc.get("notes", {}).get(k)})
        if l["itemId"]:
            in_dialogue.add(l["itemId"])
    scene = {"id": sc["id"], "title": sc["title"], "setting": sc["setting"], "translation": sc["translation"], "lines": lines}
    if sc.get("image"):
        scene["image"] = sc["image"]
    pick = scene_audio.get(sc["id"])
    if pick:  # generated voices: one clip per line, cut mid-pause, so they play back to back with natural pacing
        dst_dir = os.path.join(AUDIO_OUT, "scenes", sc["id"])
        if os.path.isdir(dst_dir):
            shutil.rmtree(dst_dir)
        os.makedirs(dst_dir)
        clip = lambda v, j: os.path.join(ROOT, "media", "dialogue_pilot", v, sc["id"], "lines", f"{j:02d}.m4a")  # noqa: E731
        borrowed = {int(j): v for j, v in pick.get("lines", {}).items()}
        target = None
        if borrowed:  # lines from another take: match their loudness to the main take
            own = [level(clip(pick["variant"], j))[0] for j in range(len(lines)) if j not in borrowed]
            target = sum(own) / len(own)
        for j, ln in enumerate(lines):
            src = clip(borrowed.get(j, pick["variant"]), j)
            if not os.path.exists(src):
                raise SystemExit(f"{sc['id']}: missing generated clip {src}")
            dst = os.path.join(dst_dir, f"{j:02d}.m4a")
            if j in borrowed:
                lv, samples, sr = level(src)
                g = target / lv
                write_clip(array.array("h", (max(-32768, min(32767, int(x * g))) for x in samples)), sr, dst)
            else:
                shutil.copy2(src, dst)
            ln["a"] = f"scenes/{sc['id']}/{j:02d}.m4a"
        scene["voices"] = "generated"
    for ln in lines:  # syllable timings, when the audio has been aligned to exactly this text
        al = alignment.get(ln["a"])
        if al and al["text"] == ln["jv"]:
            sy = syllable_times(ln["jv"], al["chars"])
            if sy:
                ln["sy"] = sy
    dialogues_by_lesson.setdefault(d["lesson"], []).append(scene)

lessons, seen, audio_used = [], set(), set()
per_lesson = {L["lesson"]: [] for L in course["lessons"]}
for i in items:
    ov = overrides.get(i["id"], {})
    en = ov.get("en", i["en"])
    if i["kind"] not in ("word", "phrase", "sentence") or not en or ov.get("hide"):
        continue
    jv = respell(ov.get("jv", corr.get(i["id"], {}).get("jv", i["jv"])))
    k = key(jv)
    if i["id"] in in_dialogue:
        audio_used.add(i["audio"])
        continue
    if not k or k in seen:
        continue
    seen.add(k)
    per_lesson[i["lesson"]].append({"id": i["id"], "jv": jv, "en": en, "k": i["kind"][0], "a": i["audio"]})
    audio_used.add(i["audio"])
for v in vocab:
    ov = overrides.get(v["id"], {})
    jv, en = respell(ov.get("jv", v["jv"])), ov.get("en", v["en"])
    k = key(jv)
    if not k or k in seen or not en or ov.get("hide"):
        continue
    seen.add(k)
    kind = "w" if len(jv.split()) == 1 else "p"
    per_lesson[v["lesson"]].append({"id": v["id"], "jv": jv, "en": en, "k": kind, "a": None})

for L in course["lessons"]:
    n = L["lesson"]
    r = readings.get(n, {})
    c = curated.get(n, {})
    lesson = {
        "n": n,
        "title": c.get("title") or L["title"] or f"Lesson {n}",
        "titleJv": c.get("titleJv") or L["title_jv"] or "",
        "goals": c.get("goals") or L["objectives"],
        "reading": {"jv": [respell(p) for p in r.get("jv", [])], "en": r.get("en", [])},
        # Curated tips replace the raw 2007 grammar notes.
        "grammar": [] if c.get("tips") else [g["text"] for g in grammar if g["lesson"] == n],
        "items": per_lesson[n],
        "dialogues": dialogues_by_lesson.get(n, []),
    }
    if c.get("intro"):
        lesson["intro"] = c["intro"]
    if c.get("tips"):
        lesson["tips"] = c["tips"]
    if c.get("culture"):
        lesson["culture"] = c["culture"]
    lessons.append(lesson)
for L in lessons:
    for d in L["dialogues"]:
        if d.get("voices") != "generated":
            for ln in d["lines"]:
                audio_used.add(ln["a"])

# Every tip example must point at an item or dialogue line the app knows.
known = {it["id"] for L in lessons for it in L["items"]} | {ln["id"] for L in lessons for d in L["dialogues"] for ln in d["lines"]}
for L in lessons:
    for t in L.get("tips", []):
        missing = [e for e in t.get("examples", []) if e not in known]
        if missing:
            raise SystemExit(f"Lesson {L['n']} tip '{t['title']}': unknown example ids {missing}")

# Core glossary (added words, not from the 2007 course): reuse a course recording when one exists.
audio_by_word = {}
for L in lessons:
    for it in L["items"]:
        w = key(it["jv"]).strip(" .")
        if it["a"] and " " not in w and w not in audio_by_word:
            audio_by_word[w] = it["a"]
gl = json.load(open(os.path.join(DATA, "glossary_core.json")))
glossary = []
for g in gl["words"]:
    a = g.get("audio") or audio_by_word.get(g["jv"])  # "audio": a generated clip in media/audio (e.g. the home tagline)
    glossary.append({"id": f"G-{g['jv']}", "jv": g["jv"], "en": g["en"], "k": "w", "a": a})
    if a:
        audio_used.add(a)

out = {"version": 1, "title": "Basa Jawa · Krama",
       "source": "Javanese Familiarization Course (200 hrs), I Corps FLTC, 2007, with original native recordings.",
       "lessons": lessons,
       "glossary": glossary,
       "introduction": json.load(open(os.path.join(DATA, "introduction.json")))}
with open(os.path.join(DATA_OUT, "course.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))

IMG_OUT = os.path.join(WEB, "public", "images")
os.makedirs(IMG_OUT, exist_ok=True)
referenced = set(re.findall(r'"/images/([^"]+)"', json.dumps(out, ensure_ascii=False)))
for dirpath, _, files in os.walk(os.path.join(WEB, "src")):  # pages may name images directly (e.g. the Guide)
    for fn in files:
        if fn.endswith(".tsx"):
            referenced |= set(re.findall(r"(img-[\w-]+\.(?:jpg|gif|png)|map-[\w-]+\.svg)", open(os.path.join(dirpath, fn), encoding="utf-8").read()))
for f in sorted(referenced):
    src = os.path.join(ROOT, "media", "images", f)
    if not os.path.exists(src):
        raise SystemExit(f"missing image media/images/{f}")
    if not os.path.exists(os.path.join(IMG_OUT, f)):
        shutil.copy2(src, os.path.join(IMG_OUT, f))

copied = 0
for a in sorted(audio_used):
    src = os.path.join(ROOT, "media", "audio", a + ".mp3")
    dst = os.path.join(AUDIO_OUT, a + ".mp3")
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
        copied += 1

n_items = sum(len(L["items"]) for L in lessons)
print(f"dialogues {sum(len(L['dialogues']) for L in lessons)} ({sum(len(d['lines']) for L in lessons for d in L['dialogues'])} lines) | glossary {len(glossary)} ({sum(1 for g in glossary if g['a'])} with course audio) | lessons {len(lessons)} | items {n_items} ({sum(1 for L in lessons for x in L['items'] if x['a'])} with audio) | "
      f"audio files {len(audio_used)} (copied {copied}) | course.json "
      f"{os.path.getsize(os.path.join(DATA_OUT, 'course.json')) / 1024:.0f} KB")
