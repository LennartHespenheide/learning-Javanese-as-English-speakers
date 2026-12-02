#!/usr/bin/env python3
"""Turn course Javanese text into TTS input for a given voice, using what the native-rated pilot established.

Order of operations
  1. Notation clean-up: drop "(...)" notes such as "(=asal)", keep only the first of "A = B" alternatives,
     turn "A/ B" into "A, B".
  2. Word exceptions per voice (EXCEPTIONS), approved one by one in the pilot. These win over all rules.
  3. a -> o respelling (both voices): open final a, and the a before it (scripts/respell.py).
  4. dh -> d for Putri only (she pronounces the h; Ujang does not).
  5. Ujang only: comma between consecutive number words ("Enem, likur").

Not applied generally (pilot evidence was mixed): hyphenating two-syllable words; speed settings; ê for schwa.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from respell import respell_word, KEEP  # noqa: E402

# Approved in the pilot (data/tts_lexicon.json). Keys are lowercase course spellings.
EXCEPTIONS = {
    "ujang": {"seket": "Secket", "sendhok": "Sèndhok", "setu": "Se-tu", "tigan": "ti-gan", "sanga": "songo", "surabaya": "Suroboyo", "jogja": "Jogja", "piyambakipun": "piyambaipun"},
    "putri": {"seket": "Sèkət", "sendhok": "Sendok", "setu": "Se-tu", "tigan": "ti-gan", "sanga": "songo", "surabaya": "Suroboyo", "jogja": "Jogja", "piyambakipun": "piyambaipun"},
}

NUMBER_WORDS = {"setunggal", "kalih", "tiga", "sekawan", "gangsal", "enem", "pitu", "wolu", "sanga", "sedasa",
                "sewelas", "welas", "likur", "dasa", "atus", "ewu", "yuta", "selikur", "selangkung", "seket",
                "satus", "sewu", "kawan", "tigang", "kalihwelas", "wolung", "sangang", "pitung", "nem"}


def clean_notation(text):
    t = re.sub(r"\s*\([^)]*\)", "", text)            # notes and (=alternatives)
    t = re.split(r"\s+=\s+", t)[0]                    # "A = B" -> "A"
    t = re.sub(r"\s*/\s*", ", ", t)                   # "A/ B" -> "A, B"
    t = re.sub(r"\s+", " ", t).strip(" ,")
    return t


def _case_like(src, repl):
    return repl[0].upper() + repl[1:] if src[:1].isupper() else repl


def tts_input(text, voice):
    exc = EXCEPTIONS[voice]
    t = clean_notation(text)

    def word(m):
        w = m.group(0)
        low = w.lower()
        if low in exc:
            return _case_like(w, exc[low])
        if low in KEEP:
            return w
        return respell_word(w, dh=(voice == "putri"))

    t = re.sub(r"[A-Za-zÀ-ÿə]+", word, t)
    if voice == "ujang":
        toks = re.split(r"(\s+)", t)
        out = []
        for i, tok in enumerate(toks):
            out.append(tok)
            nxt = toks[i + 2] if i + 2 < len(toks) else ""
            base = lambda s: re.sub(r"[^a-zəè-]", "", s.lower()).replace("-", "")  # noqa: E731
            if tok.strip() and nxt and base(tok) in NUMBER_WORDS | {"songo", "secket"} and base(nxt) in NUMBER_WORDS | {"songo", "secket"} \
                    and not re.search(r"[,.!?]$", tok):
                out[-1] = tok + ","
        t = "".join(out)
    return t


if __name__ == "__main__":
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lex = json.load(open(os.path.join(root, "data", "tts_lexicon.json")))["items"]
    items = {t["id"]: t for t in json.load(open(os.path.join(root, "data", "voice_test_set.json")))["items"]}
    norm = lambda s: re.sub(r"[.\s]+$", "", s)  # noqa: E731  (trailing period differences don't matter)
    bad = 0
    for iid, d in lex.items():
        for v in ("ujang", "putri"):
            got, want = tts_input(items[iid]["tts_text"], v), d[v]["text"]
            ok = norm(got) == norm(want)
            bad += not ok
            if not ok:
                print(f"MISMATCH {iid} {v}: rules give {got!r}, approved {want!r}")
    print(f"{40 - bad}/40 approved inputs reproduced by the rules")
