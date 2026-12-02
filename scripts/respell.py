#!/usr/bin/env python3
"""Phonetic respelling of Javanese text for TTS input only (the course text is never changed).

Rules, from the native-speaker review of the round-1 voice pilot (2026-11-27):
  1. a -> o in an open final syllable          sanga -> songo, kitha -> kitho
  2. a -> o in the penultimate syllable too,   menapa -> menopo, para -> poro
     when the final syllable is an open 'a'
  3. dh -> d  (voices pronounced the h)        Sendhok -> Sendok
Words in KEEP (loanwords, names) are left alone.
"""
import re

KEEP = {"jakarta", "indonesia", "amerika", "afrika", "asia", "eropa", "kamera", "drama", "data",
        "media", "opera", "kota", "bank", "hotel", "nomer", "pizza", "soda", "kopi", "gula"}

VOW = "aeiouéèê"


def respell_word(w, dh=True):
    low = w.lower()
    if low in KEEP or len(low) < 3:
        return w
    out = w
    # rule 1 + 2: final open 'a' (word ends in consonant(s) + a)
    m = re.match(rf"^(.*?)([^{VOW}]+)a$", out, re.I)
    if m:
        stem, cons = m.group(1), m.group(2)
        # rule 2: last vowel of stem is 'a' and is followed only by the onset consonants of the final syllable
        m2 = re.match(rf"^(.*?)a([^{VOW}]*)$", stem, re.I)
        if m2:
            stem = m2.group(1) + ("O" if stem[len(m2.group(1))] == "A" else "o") + m2.group(2)
        out = stem + cons + ("O" if out[-1] == "A" else "o")
    if dh:
        out = re.sub(r"dh", "d", out)
        out = re.sub(r"Dh", "D", out)
    return out


# Per-item experiments that the rules cannot express (round 2).
OVERRIDES = {
    "Seket": "Sĕkĕt",   # both e are the short neutral vowel (pepet), as in English "second"
}


def respell(text, dh=True):
    if text in OVERRIDES:
        return OVERRIDES[text]
    return re.sub(r"[A-Za-zéèê]+", lambda m: respell_word(m.group(0), dh), text)


if __name__ == "__main__":
    import json, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for t in json.load(open(os.path.join(root, "data", "voice_test_set.json")))["items"]:
        r = respell(t["tts_text"])
        print(f"{t['tts_text']:48} -> {r}" + ("" if r != t["tts_text"] else "   (unchanged)"))
