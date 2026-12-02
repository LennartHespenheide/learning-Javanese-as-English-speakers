#!/usr/bin/env python3
"""Build voice_pilot.html (round 2): original recording vs respelled + trimmed synthetic voices,
with round-1 scores shown, 1-5 ratings and CSV export.
Usage: python3 -I scripts/build_pilot_page.py
"""
import csv, html, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICES = [("ujang", "Ujang (male) · eleven_v3 · jv · a→o respelling · silence trimmed"),
          ("putri", "Putri Maharani (female) · eleven_v3 · jv · a→o and dh→d respelling · silence trimmed")]
CHECK = set()

T = json.load(open(os.path.join(ROOT, "data", "voice_test_set.json")))["items"]
R1 = {(r["id"], r["voice"]): r for r in csv.DictReader(open(os.path.join(ROOT, "data", "voice_pilot_ratings_round1.csv")))}
e = html.escape


def row(t):
    out = f'<div class="pl"><span class="tag orig">Original</span><audio controls preload="none" src="{e(t["original_audio"])}"></audio></div>'
    for v, _ in VOICES:
        warn = '<span class="warn" title="Unusually long clip: listen for pauses or extra sounds">check length</span>' if (v, t["id"]) in CHECK else ""
        radios = "".join(f'<label><input type="radio" name="{e(t["id"])}-{v}" value="{n}">{n}</label>' for n in range(1, 6))
        r1 = R1.get((t["id"], v), {})
        sent = t.get(f"tts_text_r2_{v}", t["tts_text"])
        prev = f'round 1: {e(r1.get("score", "–"))}' + (f' · “{e(r1["comment"])}”' if r1.get("comment") else "")
        out += (f'<div class="pl"><span class="tag">{v.capitalize()}</span>'
                f'<audio controls preload="none" src="media/tts_pilot/{v}_r2_trim/{e(t["id"])}.m4a"></audio>'
                f'<span class="r" data-id="{e(t["id"])}" data-v="{v}">{radios}</span>{warn}'
                f'<input class="c" data-id="{e(t["id"])}" data-v="{v}" placeholder="wrong sounds / comment">'
                f'<div class="meta">sent: <code>{e(sent)}</code> · {prev}</div></div>')
    return (f'<section><h2>{e(t["jv"])}</h2><p class="en">{e(t["en"])} '
            f'<span class="focus">· {e(t["test_focus"])}</span></p>{out}</section>')


legend = "".join(f"<li>{e(l)}</li>" for _, l in VOICES)
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Javanese Voice Pilot</title><style>
:root{{--bg:#faf7f2;--fg:#2b2118;--mut:#7a6a5a;--card:#fff;--line:#e8dfd3;--acc:#8a4b1f;--warn:#b45309}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1c1712;--fg:#f1e8dc;--mut:#b3a28f;--card:#261f18;--line:#3a3027;--acc:#e0a46b;--warn:#f59e0b}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,system-ui,sans-serif}}
main{{max-width:880px;margin:0 auto;padding:24px 16px 80px}}h1{{margin:0 0 4px}}
.lead{{color:var(--mut)}}section{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:14px 0}}
h2{{margin:0;font-size:19px}}.en{{margin:2px 0 10px;color:var(--mut)}}.focus{{font-size:13px}}
.pl{{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:6px 0}}audio{{height:32px;width:220px;max-width:100%}}
.tag{{display:inline-block;min-width:64px;font-weight:600;color:var(--acc)}}.tag.orig{{color:var(--fg)}}
.meta{{flex-basis:100%;font-size:12px;color:var(--mut);margin:-2px 0 4px 72px}}code{{font-size:12px}}
.warn{{font-size:12px;color:var(--warn);border:1px solid var(--warn);border-radius:10px;padding:0 6px}}
.r label{{margin-right:6px;font-size:13px}}.c{{flex:1;min-width:160px;padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:transparent;color:var(--fg)}}
button{{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:15px;cursor:pointer}}
</style></head><body><main>
<h1>Javanese voice pilot · round 2</h1>
<p class="lead">Changes since round 1: the text sent to the voices is respelled so open final <i>a</i> is read as <i>å</i>
(<i>songo, kitho, menopo, poro</i>); Putri gets <i>dh</i> → <i>d</i>; <i>Seket</i> is sent as <i>Sĕkĕt</i> (experiment);
L20 now says <i>menapa</i> like the original; silence is trimmed. Rate each 1–5 again; your round-1 score is shown under each clip.</p>
<ul>{legend}</ul>
{"".join(row(t) for t in T)}
<button id="x">Export CSV</button></main>
<script>
const K="voice-pilot-ratings-r2";let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}}};
document.querySelectorAll(".r").forEach(g=>{{const k=g.dataset.id+"|"+g.dataset.v;
 g.querySelectorAll("input").forEach(i=>{{if(S[k]&&S[k].score==i.value)i.checked=true;i.onchange=()=>{{S[k]={{...(S[k]||{{}}),score:i.value}};save()}}}})}});
document.querySelectorAll(".c").forEach(i=>{{const k=i.dataset.id+"|"+i.dataset.v;if(S[k])i.value=S[k].comment||"";
 i.oninput=()=>{{S[k]={{...(S[k]||{{}}),comment:i.value}};save()}}}});
document.getElementById("x").onclick=()=>{{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
 let csv="id,voice,score,comment\\n";document.querySelectorAll(".r").forEach(g=>{{const k=g.dataset.id+"|"+g.dataset.v,r=S[k]||{{}};
 csv+=[g.dataset.id,g.dataset.v,r.score||"",r.comment||""].map(q).join(",")+"\\n"}});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{{type:"text/csv"}}));a.download="voice_pilot_ratings_round2.csv";a.click()}};
</script></body></html>'''
open(os.path.join(ROOT, "voice_pilot.html"), "w", encoding="utf-8").write(page)
print("wrote voice_pilot.html")
