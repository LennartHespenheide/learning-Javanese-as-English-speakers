#!/usr/bin/env python3
"""Build an Anki deck (.apkg) from the extracted course data and the ORIGINAL native recordings.

  - One note per unique Javanese item (audio items first, then vocabulary-list entries without audio).
  - Note type "Javanese Krama (course)" with two cards:
      Listen  : recording -> meaning (only for notes with audio)
      Recall  : English -> Javanese + recording
  - Subdeck per lesson, tags for lesson / kind / audio, IPA on the back where data/ipa_lexicon.csv has it.
  - IDs and GUIDs are derived from stable item ids, so re-importing a rebuilt deck updates notes instead of duplicating.

Writes the Anki 2.1 legacy package format (collection.anki2 schema 11 + media map) with the standard library only.
Usage: python3 -I scripts/build_anki.py            -> exports/Javanese_Krama_Course.apkg
"""
import csv, hashlib, json, os, re, sqlite3, tempfile, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "exports")
OUT = os.path.join(OUT_DIR, "Javanese_Krama_Course.apkg")
DECK_ROOT = "Javanese Krama (course)"


def stable_int(s, bits=52):
    """Deterministic positive id from a string (fits Anki's 53-bit JS-safe ids)."""
    return int(hashlib.sha1(s.encode()).hexdigest()[:13], 16) & ((1 << bits) - 1) | (1 << 40)


def key(s):
    return re.sub(r"[^\w\s-]", "", re.sub(r"\(.*?\)", "", s.lower())).strip()


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- content
course = json.load(open(os.path.join(DATA, "course.json")))
titles = {L["lesson"]: L["title"] or f"Lesson {L['lesson']}" for L in course["lessons"]}
items = json.load(open(os.path.join(DATA, "items.json")))
vocab = json.load(open(os.path.join(DATA, "vocabulary.json")))
corr = json.load(open(os.path.join(DATA, "corrections.json")))["items"]
ipa = {}
with open(os.path.join(DATA, "ipa_lexicon.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        ipa[r["word"]] = r["ipa"]

notes, seen = [], set()
for i in items:
    if i["kind"] not in ("word", "phrase", "sentence") or not i["en"]:
        continue
    jv = corr.get(i["id"], {}).get("jv", i["jv"])
    k = key(jv)
    if k in seen:
        continue
    seen.add(k)
    notes.append({"src": i["id"], "lesson": i["lesson"], "kind": i["kind"], "jv": jv, "en": i["en"],
                  "audio": i["audio"] + ".mp3", "check_gloss": i["gloss_method"] == "row-above",
                  "corrected": i["id"] in corr})
for v in vocab:
    k = key(v["jv"])
    if k in seen or not v["jv"] or not v["en"]:
        continue
    seen.add(k)
    kind = "word" if len(v["jv"].split()) == 1 else "phrase"
    notes.append({"src": v["id"], "lesson": v["lesson"], "kind": kind, "jv": v["jv"], "en": v["en"],
                  "audio": None, "check_gloss": False, "corrected": False})


def ipa_for(jv):
    words = re.findall(r"[a-zA-Z]+", jv.lower())
    found = [f"{w} {ipa[w]}" for w in words if w in ipa]
    return " · ".join(found)


# ---------------------------------------------------------------- note type
now = int(time.time())
MID = stable_int("model:javanese-krama-course:v1")
FIELDS = ["Javanese", "English", "Audio", "Lesson", "Kind", "IPA", "Notes", "SourceID"]
CSS = """
.card { font-family: -apple-system, "Segoe UI", Roboto, sans-serif; font-size: 22px; text-align: center;
        color: #2b2118; background: #faf7f2; padding: 24px 16px; line-height: 1.4; }
.nightMode.card, .night_mode .card { color: #f1e8dc; background: #1c1712; }
.jv { font-size: 32px; font-weight: 600; margin: 8px 0; }
.en { font-size: 22px; color: #5c4a3a; margin: 6px 0; }
.nightMode .en, .night_mode .en { color: #d6c6b3; }
.prompt { font-size: 15px; color: #8a7a6a; margin-top: 14px; text-transform: uppercase; letter-spacing: .06em; }
.meta { font-size: 13px; color: #8a7a6a; margin-top: 16px; }
.ipa { font-family: "Charis SIL", "Doulos SIL", "Gentium Plus", serif; font-size: 17px; color: #8a4b1f; margin-top: 8px; }
.nightMode .ipa, .night_mode .ipa { color: #e0a46b; }
.note { font-size: 14px; color: #b45309; margin-top: 10px; }
hr#answer { border: 0; border-top: 1px solid #e8dfd3; margin: 18px 0; }
"""
BACK_COMMON = """<div class="jv">{{Javanese}}</div><div class="en">{{English}}</div>
{{#IPA}}<div class="ipa">{{IPA}}</div>{{/IPA}}
{{#Notes}}<div class="note">{{Notes}}</div>{{/Notes}}
<div class="meta">{{Lesson}} · {{Kind}}</div>"""
TEMPLATES = [
    {"name": "Listen", "ord": 0,
     "qfmt": '{{#Audio}}{{Audio}}<div class="prompt">Listen · what does it mean?</div>{{/Audio}}',
     "afmt": '{{#Audio}}{{Audio}}{{/Audio}}<hr id="answer">' + BACK_COMMON,
     "did": None, "bqfmt": "", "bafmt": ""},
    {"name": "Recall", "ord": 1,
     "qfmt": '<div class="en">{{English}}</div><div class="prompt">Say it in Javanese (Krama)</div>',
     "afmt": '{{FrontSide}}<hr id="answer">{{#Audio}}{{Audio}}{{/Audio}}' + BACK_COMMON.replace(
         '<div class="en">{{English}}</div>', ""),
     "did": None, "bqfmt": "", "bafmt": ""},
]
model = {
    "id": MID, "name": "Javanese Krama (course)", "type": 0, "mod": now, "usn": -1, "sortf": 0, "did": None,
    "tmpls": TEMPLATES,
    "flds": [{"name": n, "ord": i, "sticky": False, "rtl": False, "font": "Arial", "size": 20, "media": []}
             for i, n in enumerate(FIELDS)],
    "css": CSS, "latexPre": "\\documentclass[12pt]{article}\n\\begin{document}\n", "latexPost": "\\end{document}",
    "latexsvg": False, "req": [[0, "all", [2]], [1, "any", [1]]], "tags": [], "vers": [],
}

# ---------------------------------------------------------------- decks
deck_ids = {n: stable_int(f"deck:{n}") for n in sorted(titles)}
ROOT_DID = stable_int("deck:root")


def deck(did, name, desc=""):
    return {"id": did, "name": name, "mod": now, "usn": -1, "lrnToday": [0, 0], "revToday": [0, 0],
            "newToday": [0, 0], "timeToday": [0, 0], "collapsed": False, "browserCollapsed": False,
            "desc": desc, "dyn": 0, "conf": 1, "extendNew": 0, "extendRev": 0}


ROOT_DESC = ("Javanese from the 2007 Javanese Familiarization Course (200 hrs), with the original native recordings. "
             "Almost everything is <b>Krama</b> (polite Javanese). Pronunciation tip: an <i>a</i> at the end of a word "
             "(and the <i>a</i> before it) is said like <i>å/o</i>: <i>sanga</i> = [sɔŋɔ], <i>menapa</i> = [mənɔpɔ].")
decks = {"1": deck(1, "Default"), str(ROOT_DID): deck(ROOT_DID, DECK_ROOT, ROOT_DESC)}
for n, did in deck_ids.items():
    decks[str(did)] = deck(did, f"{DECK_ROOT}::L{n:02d} {titles[n]}")

DCONF = {"1": {"id": 1, "name": "Default", "mod": 0, "usn": 0, "maxTaken": 60, "autoplay": True, "timer": 0,
               "replayq": True, "dyn": False,
               "new": {"bury": False, "delays": [1.0, 10.0], "initialFactor": 2500, "ints": [1, 4, 0],
                       "order": 1, "perDay": 20},
               "rev": {"bury": False, "ease4": 1.3, "ivlFct": 1.0, "maxIvl": 36500, "perDay": 200, "hardFactor": 1.2},
               "lapse": {"delays": [10.0], "leechAction": 1, "leechFails": 8, "minInt": 1, "mult": 0.0}}}
CONF = {"activeDecks": [1], "curDeck": 1, "newSpread": 0, "collapseTime": 1200, "timeLim": 0,
        "estTimes": True, "dueCounts": True, "curModel": MID, "nextPos": len(notes) + 1, "sortType": "noteFld",
        "sortBackwards": False, "addToCur": True}

# ---------------------------------------------------------------- build sqlite
SCHEMA = """
CREATE TABLE col (id integer primary key, crt integer not null, mod integer not null, scm integer not null,
  ver integer not null, dty integer not null, usn integer not null, ls integer not null, conf text not null,
  models text not null, decks text not null, dconf text not null, tags text not null);
CREATE TABLE notes (id integer primary key, guid text not null, mid integer not null, mod integer not null,
  usn integer not null, tags text not null, flds text not null, sfld integer not null, csum integer not null,
  flags integer not null, data text not null);
CREATE TABLE cards (id integer primary key, nid integer not null, did integer not null, ord integer not null,
  mod integer not null, usn integer not null, type integer not null, queue integer not null, due integer not null,
  ivl integer not null, factor integer not null, reps integer not null, lapses integer not null, left integer not null,
  odue integer not null, odid integer not null, flags integer not null, data text not null);
CREATE TABLE revlog (id integer primary key, cid integer not null, usn integer not null, ease integer not null,
  ivl integer not null, lastIvl integer not null, factor integer not null, time integer not null, type integer not null);
CREATE TABLE graves (usn integer not null, oid integer not null, type integer not null);
CREATE INDEX ix_notes_usn on notes (usn);
CREATE INDEX ix_cards_usn on cards (usn);
CREATE INDEX ix_revlog_usn on revlog (usn);
CREATE INDEX ix_cards_nid on cards (nid);
CREATE INDEX ix_cards_sched on cards (did, queue, due);
CREATE INDEX ix_revlog_cid on revlog (cid);
CREATE INDEX ix_notes_csum on notes (csum);
"""

os.makedirs(OUT_DIR, exist_ok=True)
with tempfile.TemporaryDirectory() as td:
    db_path = os.path.join(td, "collection.anki2")
    db = sqlite3.connect(db_path)
    db.executescript(SCHEMA)
    db.execute("INSERT INTO col VALUES (1,?,?,?,11,0,0,0,?,?,?,?,?)",
               (now - now % 86400, now * 1000, now * 1000, json.dumps(CONF), json.dumps({str(MID): model}),
                json.dumps(decks), json.dumps(DCONF), "{}"))
    media_files, pos, n_cards = [], 0, 0
    for n in notes:
        pos += 1
        nid = stable_int("note:" + n["src"])
        audio_field = f"[sound:{n['audio']}]" if n["audio"] else ""
        if n["audio"]:
            media_files.append(n["audio"])
        note_bits = []
        # check_gloss is kept as a tag only (not shown on the card)
        if n["corrected"]:
            note_bits.append(corr[n["src"]]["reason"])
        flds = [esc(n["jv"]), esc(n["en"]), audio_field, f"L{n['lesson']:02d} {esc(titles[n['lesson']])}",
                n["kind"], esc(ipa_for(n["jv"])), esc(" ".join(note_bits)), n["src"]]
        tags = [f"L{n['lesson']:02d}", n["kind"], "krama", "audio" if n["audio"] else "no-audio"]
        if n["check_gloss"]:
            tags.append("check-gloss")
        sfld = re.sub(r"<[^>]+>", "", flds[0])
        csum = int(hashlib.sha1(sfld.encode()).hexdigest()[:8], 16)
        db.execute("INSERT INTO notes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (nid, "jvk:" + n["src"], MID, now, -1, " " + " ".join(tags) + " ", "\x1f".join(flds),
                    sfld, csum, 0, ""))
        did = deck_ids[n["lesson"]]
        ords = [0, 1] if n["audio"] else [1]
        for o in ords:
            cid = stable_int(f"card:{n['src']}:{o}")
            db.execute("INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (cid, nid, did, o, now, -1, 0, 0, pos, 0, 0, 0, 0, 0, 0, 0, 0, ""))
            n_cards += 1
    db.commit()
    db.close()

    media_map, seen_media = {}, set()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(db_path, "collection.anki2")
        idx = 0
        for f in media_files:
            if f in seen_media:
                continue
            seen_media.add(f)
            src = os.path.join(ROOT, "media", "audio", f)
            if not os.path.exists(src):
                raise SystemExit(f"missing audio {src}")
            z.write(src, str(idx), compress_type=zipfile.ZIP_STORED)
            media_map[str(idx)] = f
            idx += 1
        z.writestr("media", json.dumps(media_map))

with_audio = sum(1 for n in notes if n["audio"])
print(f"notes {len(notes)} ({with_audio} with audio, {len(notes) - with_audio} text-only) | cards {n_cards} | "
      f"media {len(media_map)} | {os.path.getsize(OUT) / 1e6:.1f} MB -> {os.path.relpath(OUT, ROOT)}")
