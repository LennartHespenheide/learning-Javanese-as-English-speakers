#!/usr/bin/env python3
"""Rebuild the course dialogues that the 2007 HTML layout flattened into loose table rows.

In dialogue activities, each Javanese line (with its recording) follows an English line, and the speaker is
given either as a prefix ("A.", "B.") or in the first cell ("Soldier:", "Ticket Seller:"). This script walks
those rows in order and writes data/dialogues.json:

  [{id, lesson, page, activity, instruction, speakers, lines: [{speaker, jv, en, audio, itemId}]}]

Only activities whose instruction mentions a dialogue/conversation and that have recordings are included.
Usage: python3 -I scripts/build_dialogues.py
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
course = json.load(open(os.path.join(DATA, "course.json")))
items = json.load(open(os.path.join(DATA, "items.json")))
corr = json.load(open(os.path.join(DATA, "corrections.json")))["items"]
item_by_audio = {}
for i in items:
    item_by_audio.setdefault((i["page"], i["audio"]), i)

LABEL = re.compile(r"^\s*(?:\d{1,2}\.\s*)?(?:([A-H])\.|([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)?)\s*:)\s*")


def split_label(text):
    m = LABEL.match(text or "")
    if not m:
        return None, (text or "").strip()
    return (m.group(1) or m.group(2)).strip(), text[m.end():].strip()


def rows_of(activity):
    """Flatten an activity into rows of (cells_text, audio_list) in document order."""
    for b in activity["blocks"]:
        if b["type"] == "table":
            for r in b["rows"]:
                yield [c["text"] for c in r], [a for c in r for a in c["audio"]]
        elif b["type"] == "p":
            yield [b["text"]], b.get("audio", [])


dialogues = []
for L in course["lessons"]:
    for P in L["pages"]:
        for act in P.get("activities", []):
            ins = act.get("instruction") or ""
            if not re.search(r"dialog|conversation", ins, re.I):
                continue
            lines, speaker, pending_en = [], None, None
            for cells, audio in rows_of(act):
                texts = [t for t in cells if t]
                if not audio:
                    if not texts:
                        continue
                    # English line, maybe with the speaker in the first cell or as a prefix
                    lab, rest = split_label(texts[0])
                    if lab and not rest and len(texts) > 1:      # "Soldier:" || "Excuse me"
                        speaker, pending_en = lab, texts[1]
                    elif lab:                                      # "A. Hello, sir."
                        speaker, pending_en = lab, rest
                    else:
                        pending_en = texts[-1]
                    continue
                for a in audio:
                    it = item_by_audio.get((P["id"], a["audio"]))
                    lab, jv = split_label(a["jv"])
                    row_lab, _ = split_label(texts[0]) if texts else (None, "")
                    spk = lab or row_lab or speaker
                    if it and it["id"] in corr:
                        jv = corr[it["id"]]["jv"]
                    en = pending_en or (it["en"] if it else None)
                    if en:
                        en = split_label(en)[1]
                    lines.append({"speaker": spk, "jv": jv, "en": en, "audio": a["audio"],
                                  "itemId": it["id"] if it else None})
                    pending_en = None
            lines = [l for l in lines if l["jv"] and re.search(r"[a-z]{2}", l["jv"])]
            if len(lines) >= 2:
                spk = []
                for l in lines:
                    if l["speaker"] and l["speaker"] not in spk:
                        spk.append(l["speaker"])
                dialogues.append({"id": f"{P['id']}-a{act['number']:02d}", "lesson": L["lesson"], "page": P["id"],
                                  "activity": act["number"], "instruction": ins, "speakers": spk, "lines": lines})

json.dump(dialogues, open(os.path.join(DATA, "dialogues.json"), "w"), ensure_ascii=False, indent=1)
print(f"{len(dialogues)} dialogues, {sum(len(d['lines']) for d in dialogues)} lines, "
      f"{sum(1 for d in dialogues for l in d['lines'] if l['speaker'])} with speaker, "
      f"{sum(1 for d in dialogues for l in d['lines'] if l['en'])} with English")
for d in dialogues:
    print(f"  {d['id']:14} lines {len(d['lines']):2d} speakers {d['speakers'][:5]}")
