#!/usr/bin/env python3
"""Build voice_sample100.html: rating page for the 100-item sample (original + Ujang + Putri per item).
Usage: python3 -I scripts/build_sample_page.py
"""
import html, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = html.escape
S = json.load(open(os.path.join(ROOT, "data", "sample100.json")))["items"]
CHECK = {}
qa = os.path.join(ROOT, "data", "sample100_qa.json")
if os.path.exists(qa):
    for q in json.load(open(qa)):
        CHECK[(q["id"], q["voice"])] = q["flag"]


def radios(key):
    return "".join(f'<label><input type="radio" name="{e(key)}" value="{n}">{n}</label>' for n in range(1, 6))


rows = []
for n, s in enumerate(S, 1):
    badge = '<span class="badge">respelled</span>' if s["rule_changed"] else ""
    body = f'<div class="pl"><span class="tag orig">Original</span><audio controls preload="none" src="{e(s["original_audio"])}"></audio></div>'
    for v in ("ujang", "putri"):
        key = f'{s["id"]}|{v}'
        flag = CHECK.get((s["id"], v))
        warn = f'<span class="warn">{e(flag)}</span>' if flag else ""
        body += (f'<div class="pl"><span class="tag">{v.capitalize()}</span>'
                 f'<audio controls preload="none" src="media/tts_pilot/{v}_s100_trim/{e(s["id"])}_s.m4a"></audio>'
                 f'<span class="r" data-k="{e(key)}">{radios(key)}</span>{warn}'
                 f'<input class="c" data-k="{e(key)}" placeholder="comment">'
                 f'<div class="meta">sent: <code>{e(s["tts_text_" + v])}</code></div></div>')
    rows.append(f'<section data-rc="{int(s["rule_changed"])}"><h2><span class="n">{n}</span> {e(s["jv"])} {badge}</h2>'
                f'<p class="en">L{s["lesson"]:02d} · {e(s["kind"])} · {e(s["en"])}</p>{body}</section>')

page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voice Sample 100</title><style>
:root{{--bg:#faf7f2;--fg:#2b2118;--mut:#7a6a5a;--card:#fff;--line:#e8dfd3;--acc:#8a4b1f;--warn:#b45309}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1c1712;--fg:#f1e8dc;--mut:#b3a28f;--card:#261f18;--line:#3a3027;--acc:#e0a46b;--warn:#f59e0b}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,system-ui,sans-serif}}
main{{max-width:880px;margin:0 auto;padding:24px 16px 80px}}h1{{margin:0 0 4px}}.lead{{color:var(--mut)}}
.bar{{position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:2}}
section{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin:12px 0}}
h2{{margin:0;font-size:18px}}.n{{color:var(--mut);font-weight:400;font-size:14px;margin-right:4px}}.en{{margin:2px 0 6px;color:var(--mut)}}
.badge{{font-size:11px;font-weight:600;color:var(--acc);border:1px solid var(--acc);border-radius:10px;padding:0 6px;vertical-align:middle}}
.warn{{font-size:11px;color:var(--warn);border:1px solid var(--warn);border-radius:10px;padding:0 6px}}
.pl{{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:5px 0}}audio{{height:32px;width:220px;max-width:100%}}
.tag{{display:inline-block;min-width:64px;font-weight:600;color:var(--acc)}}.tag.orig{{color:var(--fg)}}
.meta{{flex-basis:100%;font-size:12px;color:var(--mut);margin:-2px 0 2px 72px}}code{{font-size:12px}}
.r label{{margin-right:6px;font-size:13px}}.c{{flex:1;min-width:140px;padding:4px 6px;border:1px solid var(--line);border-radius:6px;background:transparent;color:var(--fg)}}
button{{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:8px 14px;font-size:14px;cursor:pointer}}
.hide{{display:none}}
</style></head><body><main>
<h1>Javanese voice sample · 100 items</h1>
<p class="lead">5 items per lesson, not used in the pilot. The text sent to each voice comes from the pilot rules
(a→o respelling, per-voice exceptions, dh→d for Putri, commas between numbers for Ujang). Items marked
<span class="badge">respelled</span> are where the rules changed the text. Rate 1–5; a comment helps most where a rule went wrong.</p>
<div class="bar"><span id="prog">0 / {2 * len(S)} rated</span>
<label><input type="checkbox" id="rc"> only respelled items</label><button id="x">Export CSV</button></div>
{"".join(rows)}
</main><script>
const K="voice-sample100";let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const save=()=>{{try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}};prog()}};
const prog=()=>{{document.getElementById("prog").textContent=Object.values(S).filter(r=>r.score).length+" / {2 * len(S)} rated"}};
document.querySelectorAll(".r").forEach(g=>{{const k=g.dataset.k;
 g.querySelectorAll("input").forEach(i=>{{if(S[k]&&S[k].score==i.value)i.checked=true;i.onchange=()=>{{S[k]={{...(S[k]||{{}}),score:i.value}};save()}}}})}});
document.querySelectorAll(".c").forEach(i=>{{const k=i.dataset.k;if(S[k])i.value=S[k].comment||"";
 i.oninput=()=>{{S[k]={{...(S[k]||{{}}),comment:i.value}};save()}}}});
document.getElementById("rc").onchange=ev=>document.querySelectorAll("section").forEach(s=>s.classList.toggle("hide",ev.target.checked&&s.dataset.rc==="0"));
document.getElementById("x").onclick=()=>{{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
 let csv="id,voice,score,comment\\n";document.querySelectorAll(".r").forEach(g=>{{const [id,v]=g.dataset.k.split("|"),r=S[g.dataset.k]||{{}};
 csv+=[id,v,r.score||"",r.comment||""].map(q).join(",")+"\\n"}});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{{type:"text/csv"}}));a.download="voice_sample100_ratings.csv";a.click()}};
prog();
</script></body></html>'''
open(os.path.join(ROOT, "voice_sample100.html"), "w", encoding="utf-8").write(page)
print("wrote voice_sample100.html,", len(S), "items")
