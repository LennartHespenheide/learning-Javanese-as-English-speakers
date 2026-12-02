#!/usr/bin/env python3
"""Copy course media into the new project under stable IDs and inventory images.

  media/audio/<audio-id>.mp3          copied 1:1 from Processed/ (no re-encoding yet)
  media/images/<image-id>.<ext>       one copy per unique real image (duplicates removed)
  data/image_inventory.json           where each image is used, size, caption context

Run after extract.py.   python3 -I scripts/build_media.py "<course root>" "<output root>"
"""
import hashlib, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from htmltree import parse_file, clean

COURSE, OUT = map(os.path.abspath, sys.argv[1:3])
DATA = os.path.join(OUT, "data")
AUD = os.path.join(OUT, "media", "audio")
IMG = os.path.join(OUT, "media", "images")
os.makedirs(AUD, exist_ok=True)
os.makedirs(IMG, exist_ok=True)

# ---- audio -----------------------------------------------------------------
manifest = json.load(open(os.path.join(DATA, "audio_manifest.json")))
for m in manifest:
    dst = os.path.join(AUD, m["id"] + ".mp3")
    if not os.path.exists(dst):
        shutil.copy2(os.path.join(COURSE, m["source"]), dst)
    m["file"] = os.path.relpath(dst, OUT)
json.dump(manifest, open(os.path.join(DATA, "audio_manifest.json"), "w"), ensure_ascii=False, indent=1)

# ---- images ----------------------------------------------------------------
def dims(p):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", p],
                         capture_output=True, text=True).stdout
    w = re.search(r"pixelWidth: (\d+)", out)
    h = re.search(r"pixelHeight: (\d+)", out)
    return (int(w.group(1)), int(h.group(1))) if w and h else (None, None)

html_root = os.path.join(COURSE, "Javanese SOF Fam HTML")
uses = {}  # abs image path -> list of {page, context}
for dirpath, dirs, files in os.walk(html_root):
    dirs[:] = [d for d in dirs if not d.startswith("_vti")]
    for f in files:
        if not f.lower().endswith(".htm"):
            continue
        page = os.path.join(dirpath, f)
        if re.search(r"(_left|Main left|Main top)\.htm$", f):
            continue
        root = parse_file(page)
        for img in root.find_all("img"):
            src = img.get("src")
            if not src:
                continue
            p = os.path.normpath(os.path.join(dirpath, src.replace("%20", " ")))
            # caption context: text of the enclosing cell or paragraph
            holder = img.ancestor("td") or img.ancestor("p")
            ctx = clean(holder.text())[:200] if holder is not None else ""
            uses.setdefault(p, []).append({"page": os.path.relpath(page, COURSE),
                                           "alt": clean(img.get("alt") or ""), "context": ctx})

by_hash, inventory = {}, []
for p, u in sorted(uses.items()):
    if not os.path.exists(p):
        inventory.append({"id": None, "source": os.path.relpath(p, COURSE), "missing": True, "uses": u})
        continue
    data = open(p, "rb").read()
    h = hashlib.sha1(data).hexdigest()[:12]
    w, hgt = dims(p)
    if h in by_hash:
        by_hash[h]["uses"].extend(u)
        by_hash[h]["duplicates"].append(os.path.relpath(p, COURSE))
        continue
    ext = os.path.splitext(p)[1].lower()
    m = re.search(r"Lesson (\d+)", p)
    iid = f"img-{('L%02d' % int(m.group(1))) if m else 'gen'}-{h}"
    entry = {"id": iid, "source": os.path.relpath(p, COURSE), "width": w, "height": hgt,
             "bytes": len(data), "uses": list(u), "duplicates": [],
             "tier": "photo" if (w or 0) * (hgt or 0) >= 150 * 150 and len(data) > 8000 else "icon_or_thumb"}
    if entry["tier"] == "photo":
        dst = os.path.join(IMG, iid + ext)
        shutil.copy2(p, dst)
        entry["file"] = os.path.relpath(dst, OUT)
    by_hash[h] = entry
    inventory.append(entry)

json.dump(inventory, open(os.path.join(DATA, "image_inventory.json"), "w"), ensure_ascii=False, indent=1)
photos = [e for e in inventory if e.get("tier") == "photo"]
print(f"audio copied: {len(manifest)}")
print(f"image references: {sum(len(v) for v in uses.values())}, unique files: {len(inventory)}, "
      f"photos kept: {len(photos)}, missing: {sum(1 for e in inventory if e.get('missing'))}")
