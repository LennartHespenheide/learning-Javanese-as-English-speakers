#!/usr/bin/env python3
"""Try respellings of a word the voices mispronounce, in the scene where it occurs, and build a listening page.

Each test is a short two-line exchange from a real scene (text-to-dialogue, same voices and model as the pilot),
generated once per candidate spelling. The ear decides; the winner goes into scripts/tts_rules.py EXCEPTIONS.
Output: media/word_candidates/<test>/<n>.mp3 and word_candidates.html (pick one per test, CSV export).
Usage: python3 -I scripts/word_candidates.py [--model eleven_v3]
"""
import html, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from dialogue_pilot import CAST, call  # noqa: E402
from tts_pilot import api_key  # noqa: E402

OUT = os.path.join(ROOT, "media", "word_candidates")

# "{w}" is replaced by the candidate. The first candidate is the current spelling (baseline).
TESTS = [
    {"id": "enjing", "problem": "stress should be on the second syllable (en-JING), not the first",
     "lines": [("Pak Harto", "Sugeng {w}!"), ("Pak Susilo", "Sugeng {w}.")],
     "candidates": ["enjing", "ənjing", "en-jing", "enjíng", "njing"]},
    {"id": "siyang", "problem": "said like \"shyang\"; should be si-yang",
     "lines": [("Nani", "Sugeng {w}."), ("Jono", "Sugeng {w}.")],
     "candidates": ["siyang", "si-yang", "si yang", "siang", "siyaang"]},
]


def main():
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "eleven_v3"
    key = api_key()
    billed = 0
    for t in TESTS:
        d = os.path.join(OUT, t["id"])
        os.makedirs(d, exist_ok=True)
        for n, w in enumerate(t["candidates"]):
            dst = os.path.join(d, f"{n}.mp3")
            if os.path.exists(dst):
                continue
            inputs = [{"text": txt.format(w=w), "voice_id": CAST["voices"][CAST["speakers"][spk]]["id"]}
                      for spk, txt in t["lines"]]
            st, data, _ = call("/v1/text-to-dialogue?output_format=mp3_44100_128", key,
                               {"inputs": inputs, "model_id": model, "language_code": "jv"})
            if st != 200:
                print(f"{t['id']} {w!r}: HTTP {st} {data[:200]!r}")
                continue
            open(dst, "wb").write(data)
            billed += sum(len(x["text"]) for x in inputs)
            print(f"ok {t['id']} {w!r}")
    print(f"~{billed} characters billed")
    sheet()


def sheet():
    rows = []
    for t in TESTS:
        opts = "".join(
            f'<label class="o"><input type="radio" name="{t["id"]}" value="{html.escape(w)}">'
            f'<code>{html.escape(w)}</code>{" (now)" if n == 0 else ""}'
            f'<audio controls preload="none" src="media/word_candidates/{t["id"]}/{n}.mp3"></audio></label>'
            for n, w in enumerate(t["candidates"]))
        said = " / ".join(f"{s}: {x.format(w=t['candidates'][0])}" for s, x in t["lines"])
        rows.append(f'<section><h2>{t["id"]}</h2><p>{html.escape(t["problem"])}<br><small>{html.escape(said)}</small></p>'
                    f'{opts}<label class="o none"><input type="radio" name="{t["id"]}" value="none">none is right</label></section>')
    page = f"""<!doctype html><meta charset="utf-8"><title>Word candidates</title>
<style>body{{font:15px system-ui;max-width:760px;margin:24px auto;padding:0 16px}}section{{border-top:1px solid #ddd;padding:12px 0}}
.o{{display:flex;gap:12px;align-items:center;margin:6px 0}}code{{min-width:90px}}audio{{height:32px}}small{{color:#666}}</style>
<h1>Which spelling sounds right?</h1><p>Each clip is the same two lines with a different spelling sent to the voice. Pick the one
that sounds right, then export.</p>{''.join(rows)}<button id="x">Export CSV</button>
<script>document.getElementById("x").onclick=()=>{{let c="test,choice\\n";document.querySelectorAll("section").forEach(s=>{{
const r=s.querySelector("input:checked");c+=s.querySelector("h2").textContent+","+(r?r.value:"")+"\\n"}});
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([c],{{type:"text/csv"}}));a.download="word_candidates.csv";a.click()}}</script>"""
    open(os.path.join(ROOT, "word_candidates.html"), "w", encoding="utf-8").write(page)
    print("wrote word_candidates.html")


if __name__ == "__main__":
    main()
