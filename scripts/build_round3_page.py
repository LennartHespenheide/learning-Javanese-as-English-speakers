#!/usr/bin/env python3
"""Build a variant rating page: for each item, the original, the current best clip (from data/tts_lexicon.json,
or the round-2 clip if no lexicon exists yet) and the new variants, each with a 1-5 rating.
Usage: python3 -I scripts/build_round3_page.py [round-number]     (default 3; reads data/voice_round<N>.json)
"""
import csv, html, json, os, sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
LEX_PATH = os.path.join(ROOT, "data", "tts_lexicon.json")
LEX = json.load(open(LEX_PATH))["items"] if os.path.exists(LEX_PATH) and N > 3 else None
e = html.escape
items = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "voice_test_set.json")))["items"]}
spec = json.load(open(os.path.join(ROOT, "data", f"voice_round{N}.json")))["variants"]
R2 = {(r["id"], r["voice"]): r for r in csv.DictReader(open(os.path.join(ROOT, "data", "voice_pilot_ratings_round2.csv")))}

groups = OrderedDict()
for sp in spec:
    groups.setdefault(sp["id"], OrderedDict()).setdefault(sp["voice"], []).append(sp)


def radios(key):
    return "".join(f'<label><input type="radio" name="{e(key)}" value="{n}">{n}</label>' for n in range(1, 6))


sections = []
for iid, voices in groups.items():
    t = items[iid]
    body = f'<div class="pl"><span class="tag orig">Original</span><audio controls preload="none" src="{e(t["original_audio"])}"></audio></div>'
    for v, sps in voices.items():
        if LEX:
            b = LEX[iid][v]
            tag, src = "Best so far", b["clip"]
            prev = f'round {b["round"]}: {e(str(b["score"]))} · sent <code>{e(b["text"])}</code>' + (f' · “{e(b["comment"])}”' if b.get("comment") else "")
        else:
            r2 = R2.get((iid, v), {})
            tag, src = "Round 2", f"media/tts_pilot/{v}_r2_trim/{iid}.m4a"
            prev = f'round 2: {e(r2.get("score") or "–")}' + (f' · “{e(r2["comment"])}”' if r2.get("comment") else "")
        body += (f'<h3>{v.capitalize()}</h3><div class="pl"><span class="tag dim">{tag}</span>'
                 f'<audio controls preload="none" src="{e(src)}"></audio>'
                 f'<span class="meta2">{prev}</span></div>')
        for sp in sps:
            key = f"{iid}|{v}|{sp['v']}"
            body += (f'<div class="pl"><span class="tag">Variant {sp["v"].upper()}</span>'
                     f'<audio controls preload="none" src="media/tts_pilot/{v}_r{N}_trim/{e(iid)}_{sp["v"]}.m4a"></audio>'
                     f'<span class="r" data-k="{e(key)}">{radios(key)}</span>'
                     f'<input class="c" data-k="{e(key)}" placeholder="comment">'
                     f'<div class="meta">sent: <code>{e(sp["text"])}</code> · speed {sp["speed"]} · {e(sp["why"])}</div></div>')
    sections.append(f'<section><h2>{e(t["jv"])}</h2><p class="en">{e(t["en"])}</p>{body}</section>')

page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voice Pilot Round {N}</title><style>
:root{{--bg:#faf7f2;--fg:#2b2118;--mut:#7a6a5a;--card:#fff;--line:#e8dfd3;--acc:#8a4b1f}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1c1712;--fg:#f1e8dc;--mut:#b3a28f;--card:#261f18;--line:#3a3027;--acc:#e0a46b}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,system-ui,sans-serif}}
main{{max-width:880px;margin:0 auto;padding:24px 16px 80px}}h1{{margin:0 0 4px}}.lead{{color:var(--mut)}}
section{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:14px 0}}
h2{{margin:0;font-size:19px}}h3{{margin:12px 0 2px;font-size:14px;color:var(--mut)}}.en{{margin:2px 0 8px;color:var(--mut)}}
.pl{{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:6px 0}}audio{{height:32px;width:220px;max-width:100%}}
.tag{{display:inline-block;min-width:78px;font-weight:600;color:var(--acc)}}.tag.orig{{color:var(--fg)}}.tag.dim{{color:var(--mut)}}
.meta{{flex-basis:100%;font-size:12px;color:var(--mut);margin:-2px 0 4px 86px}}.meta2{{font-size:12px;color:var(--mut)}}code{{font-size:12px}}
.r label{{margin-right:6px;font-size:13px}}.c{{flex:1;min-width:140px;padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:transparent;color:var(--fg)}}
button{{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:15px;cursor:pointer}}
</style></head><body><main>
<h1>Javanese voice pilot · round {N}</h1>
<p class="lead">{"Only the items that scored 3 or lower in round 2, or got a 'slower' comment. Each voice has two new variants;" if N == 3 else "Only <i>Seket</i>, target /sɛ.kət/ (like English “second”), compared with the best clip so far."}
The text actually sent is shown under each. Spellings follow standard Javanese with accents (<i>è</i> = open e, <i>ê</i> = short neutral e).
Note: ElevenLabs' speed setting barely changes <code>eleven_v3</code>; the pauses come from punctuation.</p>
{"".join(sections)}
<button id="x">Export CSV</button></main>
<script>
const K="voice-pilot-ratings-r{N}";let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}};
document.querySelectorAll(".r").forEach(g=>{{const k=g.dataset.k;
 g.querySelectorAll("input").forEach(i=>{{if(S[k]&&S[k].score==i.value)i.checked=true;i.onchange=()=>{{S[k]={{...(S[k]||{{}}),score:i.value}};save()}}}})}});
document.querySelectorAll(".c").forEach(i=>{{const k=i.dataset.k;if(S[k])i.value=S[k].comment||"";
 i.oninput=()=>{{S[k]={{...(S[k]||{{}}),comment:i.value}};save()}}}});
document.getElementById("x").onclick=()=>{{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
 let csv="id,voice,variant,score,comment\\n";document.querySelectorAll(".r").forEach(g=>{{const [id,v,va]=g.dataset.k.split("|"),r=S[g.dataset.k]||{{}};
 csv+=[id,v,va,r.score||"",r.comment||""].map(q).join(",")+"\\n"}});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{{type:"text/csv"}}));a.download="voice_pilot_ratings_round{N}.csv";a.click()}};
</script></body></html>'''
open(os.path.join(ROOT, f"voice_pilot_round{N}.html"), "w", encoding="utf-8").write(page)
print(f"wrote voice_pilot_round{N}.html,", len(sections), "items")
