#!/usr/bin/env python3
"""Phase 1 extractor for the 2007 Javanese SOF Familiarization Course.

Reads the Word/FrontPage HTML export (read-only) and writes structured JSON:

  data/course.json      lessons -> ordered pages -> blocks (paragraphs/tables/images),
                        segmented into activities; intro metadata
  data/items.json       every audio-linked Javanese item with English gloss + audio id
  data/vocabulary.json  per-lesson vocabulary lists, merged with audio where text matches
  data/readings.json    bilingual cultural readings from the lesson intros
  data/grammar.json     grammar notes
  data/answer_keys.json answer keys segmented by exercise
  data/audio_manifest.json  original mp3 -> stable id (+ duration), unreferenced clips
  data/report.json      counts and items flagged for human review

Usage:  python3 -I scripts/extract.py "<course root>" "<output root>"
Standard library only.
"""
import json, os, re, subprocess, sys, unicodedata
from collections import Counter, defaultdict
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from htmltree import parse_file, clean, Node

COURSE = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2])
HTML = os.path.join(COURSE, "Javanese SOF Fam HTML")
DATA = os.path.join(OUT, "data")
os.makedirs(DATA, exist_ok=True)

# ---------------------------------------------------------------- helpers
def tidy(s: str) -> str:
    return clean((s or "").replace("\u00ad", ""))

LABEL = re.compile(r"^\s*((?:\d{1,2}\.\s*)?(?:[A-H]\.|[A-Z][a-z]+(?: [A-Z][a-z]+)?:))\s*")

def split_label(s):
    """'A. Thank you.' -> ('A.', 'Thank you.');  'Doctor: How long' -> ('Doctor', 'How long')."""
    m = LABEL.match(s or "")
    if not m:
        return None, s
    return m.group(1).rstrip(":").strip(), s[m.end():].strip()

def norm_key(s: str) -> str:
    """Comparison key for Javanese text: lowercase, no notes in parentheses, no punctuation."""
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^\w\s-]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def audio_id(path: str) -> str:
    base = os.path.splitext(os.path.basename(path))[0]
    m = re.match(r"(\d+)[-_ ]+SF_FAM_JV_(\d+)(?:\s*\((\d+)\))?$", base, re.I)
    if m:
        les, trk, n = m.group(1), m.group(2), m.group(3) or "0"
        return f"a{int(les):02d}-{int(trk):02d}-{int(n):02d}"
    return "a-" + re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")

def kind_of(jv: str) -> str:
    words = len(jv.split())
    if re.search(r"[.?!]$", jv.strip()) or words >= 5:
        return "sentence"
    return "word" if words == 1 else "phrase"

def is_tag(n, *tags):
    return isinstance(n, Node) and n.tag in tags

def audio_links(node):
    return [a for a in node.find_all("a") if (a.get("href") or "").lower().split("#")[0].endswith(".mp3")]

def resolve(page_path, href):
    href = unquote(href.split("#")[0])
    return os.path.normpath(os.path.join(os.path.dirname(page_path), href))

def rel(p):
    return os.path.relpath(p, COURSE)

# ---------------------------------------------------------------- pass 0: Javanese lexicon
# Every anchor text of an audio link is Javanese. Use the vocabulary to tell English from Javanese.
def all_pages():
    for d in sorted(os.listdir(HTML)):
        full = os.path.join(HTML, d)
        if d.startswith("Lesson ") and os.path.isdir(full):
            for f in sorted(os.listdir(full)):
                if f.lower().endswith(".htm"):
                    yield os.path.join(full, f)

TREES = {p: parse_file(p) for p in all_pages()}
JV_LEX = Counter()
for root in TREES.values():
    for a in audio_links(root):
        for w in norm_key(a.text()).replace("-", " ").split():
            JV_LEX[w] += 1
EN_DICT = set()
try:
    with open("/usr/share/dict/words", encoding="utf-8", errors="ignore") as fh:
        EN_DICT = {w.strip().lower() for w in fh if len(w.strip()) > 1 or w.strip() in ("a", "I")}
except OSError:
    pass
EN_COMMON = set("""the a an is are was were be to of and or in on at for with from by this that these those
it he she they we you i my your his her their our what where when who how which do does did have has
not no yes please thank good morning evening night day week am pm one two three four five six seven
eight nine ten hello bye go come eat drink house room hospital military soldier car big small""".split())

def jv_score(text):
    """Share of tokens that are known Javanese and not common English. 1.0 = surely Javanese."""
    toks = [t for t in norm_key(text).replace("-", " ").split() if not t.isdigit()]
    if not toks:
        return 0.5
    jv = sum(1 for t in toks if t in JV_LEX and t not in EN_COMMON)
    return jv / len(toks)

def en_score(text):
    """Share of tokens found in the English dictionary (or common English list)."""
    toks = [t for t in re.findall(r"[a-z']+", norm_key(text).replace("-", " ")) if t]
    if not toks:
        return 0.0
    return sum(1 for t in toks if t in EN_COMMON or t in EN_DICT) / len(toks)

def is_javanese_para(text):
    # Few English dictionary words AND a fair share of known Javanese words (numbers/names alone don't count).
    return en_score(text) < 0.55 and jv_score(text) >= 0.25

def looks_english(text):
    t = clean(text)
    if not t or not re.search(r"[A-Za-z]", t):
        return False
    return en_score(t) >= 0.6 or (jv_score(t) < 0.34 and en_score(t) >= 0.4)

# ---------------------------------------------------------------- page -> blocks
BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "li", "div"}

def cell_payload(td, page):
    links = audio_links(td)
    imgs = [resolve(page, i.get("src")) for i in td.find_all("img") if i.get("src")]
    return {
        "text": clean(td.text()),
        "audio": [{"jv": clean(a.text()), "audio": audio_id(resolve(page, a.get("href")))} for a in links],
        "images": [rel(i) for i in imgs],
    }

def page_blocks(root, page):
    """Flatten a page into ordered blocks; nested tables are flattened into their own blocks."""
    blocks = []
    body = next((n for n in root.iter() if n.tag == "body"), root)

    def walk(node):
        for c in node.children:
            if not isinstance(c, Node):
                continue
            if c.tag in ("script", "style", "head"):
                continue
            if c.tag == "table":
                rows = []
                for tr in c.iter():
                    if tr.tag == "tr" and tr.ancestor("table") is c:
                        cells = [cell_payload(td, page) for td in tr.children if is_tag(td, "td", "th")]
                        if any(x["text"] or x["images"] for x in cells):
                            rows.append(cells)
                if rows:
                    blocks.append({"type": "table", "rows": rows})
            elif c.tag in BLOCK_TAGS and not any(is_tag(x, "table") for x in c.iter() if x is not c):
                txt = clean(c.text())
                imgs = [rel(resolve(page, i.get("src"))) for i in c.find_all("img") if i.get("src")]
                links = audio_links(c)
                if txt or imgs:
                    b = {"type": "p", "text": txt}
                    if imgs:
                        b["images"] = imgs
                    if links:
                        b["audio"] = [{"jv": clean(a.text()), "audio": audio_id(resolve(page, a.get("href")))} for a in links]
                    if c.tag.startswith("h") or c.find_all("b") and clean(" ".join(clean(b_.text()) for b_ in c.find_all("b"))) == txt:
                        b["bold"] = True
                    blocks.append(b)
            elif c.tag == "img" and c.get("src"):
                blocks.append({"type": "image", "src": rel(resolve(page, c.get("src")))})
            else:
                walk(c)

    walk(body)
    return blocks

# ---------------------------------------------------------------- audio items with gloss
SPEAKER = re.compile(r"^\s*([A-Z][\w .']{0,25}?|[A-D]\.|\d{1,2}\.)\s*[:.]?\s*$")

def gloss_for(a, page):
    """Find the English gloss for an audio link. Returns (english, label, method)."""
    td = a.ancestor("td")
    label = None
    if td is not None:
        own = clean(td.text())
        rest = clean(own.replace(clean(a.text()), " ", 1))
        # label in same cell: "Mayor:", "A.", "3."
        m = re.match(r"^((?:\d{1,2}\.\s*)?(?:[A-D]\.|[A-Z][a-z]+(?: [A-Z][a-z]+)?:))\s*", rest)
        if m:
            label = m.group(1).strip()
            rest = rest[m.end():].strip()
        # 1) earlier paragraph in the same cell (picture grids)
        before = []
        for p in td.iter():
            if p is a:
                break
            if p.tag == "p" and a not in list(p.iter()) and not audio_links(p):
                before.append(clean(p.text()))
        cand = clean(" ".join(before))
        if cand and looks_english(cand):
            return cand, label, "same-cell"
        # 2) nearest preceding sibling cell without audio
        tr = td.parent
        cells = [c for c in tr.children if is_tag(c, "td", "th")]
        idx = cells.index(td) if td in cells else -1
        for c in reversed(cells[:idx]):
            t = clean(c.text())
            if not t:
                continue
            if audio_links(c):
                break
            t2 = re.sub(r"^\d{1,2}\.\s*(?:[A-D]\.\s*)?", "", t)
            sp = re.match(r"^([A-Z][a-z]+(?: [A-Z][a-z]+)?):\s*", t2)
            if sp:
                label = label or sp.group(1)
                t2 = t2[sp.end():]
            if looks_english(t2):
                return t2, label, "row-left"
            break
        # 3) same column, previous row (English row above a Javanese row)
        table = tr.ancestor("table")
        if table is not None and idx >= 0:
            rows = [r for r in table.iter() if r.tag == "tr" and r.ancestor("table") is table]
            ri = rows.index(tr) if tr in rows else -1
            if ri > 0:
                prev = [c for c in rows[ri - 1].children if is_tag(c, "td", "th")]
                if len(prev) == len(cells) and not audio_links(rows[ri - 1]):
                    t = clean(prev[idx].text())
                    if t and looks_english(t):
                        return t, label, "row-above"
        # 4) English note inside the same cell after the link, e.g. "Halo (only used ...)"
        if rest and looks_english(rest) and len(rest) > 2:
            return rest, label, "same-cell-after"
    else:
        # paragraph: "English = Javanese" pattern
        ptxt = clean(a.parent.text()) if a.parent is not None else ""
        m = re.match(r"^(.*?)\s*=\s*", ptxt)
        if m and looks_english(m.group(1)):
            return m.group(1).strip(" “”\""), label, "para-equals"
    return None, label, None

# ---------------------------------------------------------------- lessons
def lesson_dirs():
    for d in sorted(os.listdir(HTML)):
        m = re.match(r"Lesson (\d+)$", d)
        if m and os.path.isdir(os.path.join(HTML, d)):
            yield int(m.group(1)), os.path.join(HTML, d)

def nav_order(ldir, n):
    left = next((os.path.join(ldir, f) for f in os.listdir(ldir) if re.match(rf"Lesson {n}_left\.htm$", f, re.I)), None)
    order = []
    if left:
        for a in parse_file(left).find_all("a"):
            p = resolve(left, a.get("href") or "")
            if os.path.dirname(p) == ldir and os.path.exists(p) and not re.search(r"Lesson \d+\.htm$", p):
                order.append(p)
    return order

def page_kind(fname):
    f = fname.lower()
    if "intro" in f: return "intro"
    if "vocabulary" in f: return "vocabulary"
    if "answer" in f: return "answer_key"
    if "end_of_lesson" in f: return "end_tasks"
    if "activit" in f: return "activities"
    return "other"

ACT_HEAD = re.compile(r"^\s*(\d{1,2})\.\s+(?=[A-Z“\"])(.{3,})")

def segment_activities(blocks, expected):
    """Split blocks into activities at headings like '5. Listen to ...' whose number is expected."""
    acts, cur = [], None
    for b in blocks:
        m = ACT_HEAD.match(b.get("text", "")) if b["type"] == "p" else None
        if m and int(m.group(1)) in expected and not b.get("audio"):
            cur = {"number": int(m.group(1)), "instruction": b["text"][m.end(1) + 1:].strip(), "blocks": []}
            acts.append(cur)
            expected = {x for x in expected if x != int(m.group(1))}
            continue
        if cur is None:
            cur = {"number": None, "instruction": None, "blocks": []}
            acts.append(cur)
        cur["blocks"].append(b)
    return [a for a in acts if a["number"] is not None or a["blocks"]]

def expected_numbers(fname):
    nums = [int(x) for x in re.findall(r"(?<=[_ ])(\d{1,2})(?=[_.])", fname)[1:]]  # skip lesson no.
    if "and" in fname and len(nums) == 2:
        return set(range(nums[0], nums[1] + 1))
    return set(nums) or set(range(1, 30))

def instr_type(text):
    t = (text or "").lower()
    for k, v in [("listen", "listen"), ("repeat", "listen_repeat"), ("match", "match"), ("read", "read"),
                 ("translate", "translate"), ("fill", "fill_in"), ("complete", "fill_in"), ("work in", "pair_group"),
                 ("ask", "pair_group"), ("answer", "qa"), ("write", "write"), ("describe", "speak"),
                 ("look", "picture"), ("role", "role_play")]:
        if k in t:
            return v
    return "other"

lessons, items, vocab, readings, grammar, keys = [], [], [], [], [], []
seen_audio = Counter()
flags = defaultdict(list)

for n, ldir in lesson_dirs():
    order = nav_order(ldir, n)
    intro = next((os.path.join(ldir, f) for f in os.listdir(ldir) if re.match(rf"L{n} Intro\.htm$", f, re.I)), None)
    pages = ([intro] if intro else []) + [p for p in order if p != intro]
    extra = sorted(p for p in TREES if os.path.dirname(p) == ldir and p not in pages
                   and not re.search(r"(Lesson \d+(_left)?\.htm)$", p))
    for p in extra:
        flags["pages_not_in_navigation"].append(rel(p))
    pages += extra
    # activity number ranges per page: from this page's first number up to the next page's first
    starts = {}
    for p_ in pages:
        nums_ = [int(x) for x in re.findall(r"(?<=[_ ])(\d{1,2})(?=[_.])", os.path.basename(p_))[1:]]
        if page_kind(os.path.basename(p_)) == "activities" and nums_:
            starts[p_] = nums_[0]
    ordered = sorted(starts.items(), key=lambda kv: kv[1])
    ranges = {}
    for i_, (p_, st) in enumerate(ordered):
        nxt = ordered[i_ + 1][1] if i_ + 1 < len(ordered) else st + 6
        ranges[p_] = set(range(st, max(nxt, st + 1)))
    L = {"lesson": n, "id": f"L{n:02d}", "title": None, "title_jv": None, "objectives": [], "pages": []}

    for pi, page in enumerate(pages, 1):
        root = TREES.get(page) or parse_file(page)
        fname = os.path.basename(page)
        kind = page_kind(fname)
        blocks = page_blocks(root, page)
        pid = f"L{n:02d}-p{pi:02d}"
        P = {"id": pid, "kind": kind, "source": rel(page)}

        if kind == "intro":
            texts = [b["text"] for b in blocks if b["type"] == "p" and b["text"]]
            if len(texts) >= 3:
                L["title"], L["title_jv"] = texts[1], texts[2]
            L["objectives"] = [re.sub(r"^[-–•]\s*", "", t) for t in texts if re.match(r"^[-–•]\s", t)]
            # bilingual reading: long paragraphs, classified by language
            paras = [t for t in texts if len(t) > 160]
            # Some intros put the Javanese text and its English translation in ONE paragraph,
            # so classify sentence by sentence and regroup consecutive runs by language.
            jv, en = [], []
            for para in paras:
                sents = [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"(])", para) if x.strip()]
                runs = []  # [lang, [sentences]]
                for snt in sents:
                    lang = "jv" if is_javanese_para(snt) else "en"
                    if runs and runs[-1][0] == lang:
                        runs[-1][1].append(snt)
                    else:
                        runs.append([lang, [snt]])
                for lang, group in runs:
                    (jv if lang == "jv" else en).append(" ".join(group))
            captions = [t for t in texts if re.search(r"\.\s+(A|An|The)\s", t) and len(t) < 200]
            readings.append({"id": f"{L['id']}-reading", "lesson": n, "title": L["title"],
                             "jv": jv, "en": en, "captions": captions,
                             "images": sorted({i for b in blocks for i in b.get("images", [])} |
                                              {b["src"] for b in blocks if b["type"] == "image"})})
            if not jv and en:
                flags["reading_english_only"].append(f"{L['id']}: {len(en)} en paragraphs")
            elif len(jv) != len(en):
                flags["reading_paragraph_mismatch"].append(f"{L['id']}: {len(jv)} jv vs {len(en)} en")
            P["blocks"] = blocks

        elif kind == "vocabulary":
            pairs = []
            for b in blocks:
                if b["type"] != "table":
                    continue
                for row in b["rows"]:
                    cells = [c["text"] for c in row]
                    nonempty = [c for c in cells if c]
                    for i in range(0, len(nonempty) - 1, 2):
                        a_, b_ = nonempty[i], nonempty[i + 1]
                        en_, jv_ = (a_, b_) if en_score(a_) >= en_score(b_) else (b_, a_)
                        pairs.append({"en": en_, "jv": jv_})
                    if len(nonempty) % 2:
                        flags["vocab_odd_cells"].append(f"{L['id']}: {nonempty}")
            for k, pr in enumerate(pairs, 1):
                pr.update({"id": f"{L['id']}-v{k:03d}", "lesson": n})
            vocab.extend(pairs)
            P["entries"] = len(pairs)

        elif kind == "answer_key":
            cur = None
            for b in blocks:
                t = b.get("text", "")
                m = re.match(r"^(?:Exercise|Activity)\s*(\d+)", t, re.I)
                if m:
                    cur = {"lesson": n, "exercise": int(m.group(1)), "lines": []}
                    keys.append(cur)
                    continue
                if cur is None:
                    cur = {"lesson": n, "exercise": None, "lines": []}
                    keys.append(cur)
                if b["type"] == "p" and t:
                    cur["lines"].append(t)
                elif b["type"] == "table":
                    cur["lines"].extend(" | ".join(c["text"] for c in r if c["text"]) for r in b["rows"])
            P["blocks"] = blocks

        else:
            acts = segment_activities(blocks, ranges.get(page) or expected_numbers(fname)) if kind == "activities" else \
                   [{"number": None, "instruction": None, "blocks": blocks}]
            for act in acts:
                act["type"] = instr_type(act["instruction"]) if act["instruction"] else None
                bl = act["blocks"]
                for bi, b in enumerate(bl):
                    t = b.get("text", "")
                    if re.match(r"^(grammar\s+)?notes?\s*[:\-]?", t, re.I) and re.match(r"(?i)^(grammar|note)", t):
                        body = re.sub(r"^(grammar\s+)?notes?\s*[:\-]?\s*", "", t, flags=re.I)
                        if not body and bi + 1 < len(bl):
                            nb = bl[bi + 1]
                            body = nb.get("text") or " / ".join(" | ".join(c["text"] for c in r if c["text"]) for r in nb.get("rows", []))
                        if body:
                            grammar.append({"lesson": n, "page": pid, "activity": act["number"], "text": body})
            P["activities"] = acts

        # audio items, in document order
        act_lookup = {}
        if "activities" in P:
            for act in P["activities"]:
                for b in act["blocks"]:
                    for au in b.get("audio", []) + [x for r in b.get("rows", []) for c in r for x in c["audio"]]:
                        act_lookup.setdefault(au["audio"], act["number"])
        for a in audio_links(root):
            path = resolve(page, a.get("href"))
            aid = audio_id(path)
            seen_audio[aid] += 1
            jv = tidy(a.text())
            en, label, method = gloss_for(a, page)
            if en:
                lab2, en = split_label(tidy(en))
                label = label or lab2
            lab3, jv_wo = split_label(jv)
            if lab3 and jv_wo:
                label, jv = label or lab3, jv_wo
            it = {"id": f"{pid}-i{len([x for x in items if x['page'] == pid]) + 1:03d}",
                  "lesson": n, "page": pid, "page_kind": kind, "activity": act_lookup.get(aid),
                  "jv": jv, "en": en, "speaker": label,
                  "kind": "cloze" if re.search(r"_{3,}", jv) else kind_of(jv), "audio": aid,
                  "gloss_method": method}
            if not os.path.exists(path):
                it["audio_missing"] = True
                flags["audio_missing"].append(rel(path))
            if not en:
                flags["no_english_gloss"].append(it["id"])
            if re.match(r"(?i)^rp\.?\s*[\d.,]+$", jv):
                it["kind"] = "number"
                flags["numeric_transcript"].append(f"{it['id']}: {jv}")
            elif not re.search(r"[a-z]{2}", jv) or re.match(r"(?i)^(play audio|city \d+|[a-h]\.|\d+\.?)$", jv):
                it["kind"] = "untranscribed"
                flags["anchor_is_not_transcript"].append(f"{it['id']}: {jv}")
            items.append(it)

        L["pages"].append(P)
    lessons.append(L)

# ---------------------------------------------------------------- merge vocab <-> audio
by_key = defaultdict(list)
for it in items:
    by_key[norm_key(it["jv"])].append(it["audio"])
matched = 0
for v in vocab:
    aud = by_key.get(norm_key(v["jv"]))
    if aud:
        v["audio"] = aud[0]
        matched += 1

# ---------------------------------------------------------------- audio manifest
def duration(p):
    try:
        out = subprocess.run(["afinfo", p], capture_output=True, text=True, timeout=10).stdout
        m = re.search(r"estimated duration:\s*([\d.]+)", out)
        return round(float(m.group(1)), 2) if m else None
    except Exception:
        return None

manifest, ids_seen = [], {}
proc = os.path.join(COURSE, "Processed")
for dirpath, dirs, files in os.walk(proc):
    dirs[:] = [d for d in dirs if not d.startswith("_vti")]
    for f in sorted(files):
        if not f.lower().endswith(".mp3"):
            continue
        p = os.path.join(dirpath, f)
        aid = audio_id(p)
        if aid in ids_seen:
            flags["audio_id_collision"].append(f"{aid}: {rel(p)} vs {ids_seen[aid]}")
            continue
        ids_seen[aid] = rel(p)
        manifest.append({"id": aid, "source": rel(p), "duration_s": duration(p),
                         "references": seen_audio.get(aid, 0)})
unref = [m["id"] for m in manifest if not m["references"]]

# ---------------------------------------------------------------- write
def dump(name, obj):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)

dump("course.json", {"title": "Javanese Familiarization Course (200 hours)",
                     "source": "I Corps Foreign Language Training Center, Fort Lewis WA, April 2007, v2",
                     "register_note": "Source material is predominantly Krama; Ngoko not yet added.",
                     "lessons": lessons})
dump("items.json", items)
dump("vocabulary.json", vocab)
dump("readings.json", readings)
dump("grammar.json", grammar)
dump("answer_keys.json", keys)
dump("audio_manifest.json", manifest)

glossed = sum(1 for i in items if i["en"])
report = {
    "lessons": len(lessons),
    "pages": sum(len(l["pages"]) for l in lessons),
    "audio_items": len(items),
    "audio_items_with_english": glossed,
    "gloss_methods": Counter(i["gloss_method"] for i in items),
    "item_kinds": Counter(i["kind"] for i in items),
    "vocabulary_entries": len(vocab),
    "vocabulary_with_audio": matched,
    "readings": len(readings),
    "grammar_notes": len(grammar),
    "answer_key_sections": len(keys),
    "audio_files": len(manifest),
    "audio_unreferenced": len(unref),
    "audio_total_minutes": round(sum(m["duration_s"] or 0 for m in manifest) / 60, 1),
    "flags": {k: {"count": len(v), "examples": v[:15]} for k, v in flags.items()},
    "unreferenced_audio": unref,
}
dump("report.json", report)
print(json.dumps({k: v for k, v in report.items() if k not in ("flags", "unreferenced_audio")}, indent=1, default=str))
print("flags:", {k: len(v) for k, v in flags.items()})
