"""Lay the rendered posts out as one chronological masonry wall, then cut it up for the web page.

    python one_word/collage.py [columns]      # run from the repo root after find.py and render.js

Writes out/musk-one-word-<year>-collage.jpg (the whole wall with a title band) and out/site/ (overview.jpg,
2048px tiles and wall.json for index.html, which is the page's source).
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); SHOTS = f"{OUT}/shots"
os.makedirs(f"{OUT}/site/tiles", exist_ok=True)
TW, GAP, PAD = 300, 10, 40       # tile width, gutter, outer margin (px in the full image)
BG = (11, 13, 16)
posts = json.load(open(f"{OUT}/one_word.json"))   # oldest first
one = {r["post_id"]: r for r in posts}
ids = [r["post_id"] for r in posts]
YEAR = posts[0]["date_ct"][:4]
meta = {}
for l in open(f"{SHOTS}/meta.jsonl"):
    if l.strip():
        m = json.loads(l); meta[m["id"]] = m if m["ok"] else meta.get(m["id"], m)
have = [i for i in ids if meta.get(i, {}).get("ok") and os.path.exists(f"{SHOTS}/{i}.png")]
missing = [i for i in ids if i not in set(have)]
print("tiles", len(have), "missing", len(missing))
sizes = {}
for i in have:
    with Image.open(f"{SHOTS}/{i}.png") as im:
        sizes[i] = (TW, round(im.height * TW / im.width))
area = sum(w * h for w, h in sizes.values())
cols = max(8, round(math.sqrt(area * 1.6) / (TW + GAP)))   # aim for about 16:10
if len(sys.argv) > 1: cols = int(sys.argv[1])
colh = [0] * cols
place = []
for i in have:
    c = min(range(cols), key=lambda k: colh[k])
    x, y = c * (TW + GAP), colh[c]
    place.append((i, x, y) + sizes[i]); colh[c] += sizes[i][1] + GAP
W = PAD * 2 + cols * (TW + GAP) - GAP
HEAD = 260
H = HEAD + PAD + max(colh) - GAP + PAD
print("cols", cols, "size", W, "x", H, f"{W*H/1e6:.0f} MP")
wall = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(wall)
big = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 120)
mid = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Regular.otf", 52)
n = len(have)
fmt = lambda d: f"{['Jan.','Feb.','March','April','May','June','July','Aug.','Sept.','Oct.','Nov.','Dec.'][int(d[5:7])-1]} {int(d[8:10])}, {d[:4]}"
first, last = fmt(one[have[0]]["date_ct"]), fmt(one[have[-1]]["date_ct"])
d.text((PAD, 50), f"{n:,} times Elon Musk answered with one word in {YEAR}", font=big, fill=(255, 255, 255))
d.text((PAD, 195), f"Replies and quote posts from @elonmusk whose text is a single word, {first} to {last}, oldest at top, newest at bottom. Source: Musk Post Tracker; images are X's own embeds.", font=mid, fill=(160, 168, 176))
for k, (i, x, y, w, h) in enumerate(place):
    with Image.open(f"{SHOTS}/{i}.png") as im:
        t = im.convert("RGB").resize((w, h), Image.LANCZOS)
    wall.paste(t, (PAD + x, HEAD + PAD + y))
    if k % 500 == 0: print("pasted", k)
wall.save(f"{OUT}/musk-one-word-{YEAR}-collage.jpg", quality=82, optimize=True, progressive=True)
print("full jpg MB", os.path.getsize(f"{OUT}/musk-one-word-{YEAR}-collage.jpg") / 1e6)
# web: an overview plus full-resolution tiles
OV = 4
site = wall.crop((0, HEAD, W, H)); SH = H - HEAD
ov = site.resize((W // OV, SH // OV), Image.LANCZOS)
ov.save(f"{OUT}/site/overview.jpg", quality=78, optimize=True, progressive=True)
T = 2048
tiles = []
for ty in range(0, SH, T):
    for tx in range(0, W, T):
        box = (tx, ty, min(tx + T, W), min(ty + T, SH))
        name = f"tiles/t{ty//T}_{tx//T}.jpg"
        site.crop(box).save(f"{OUT}/site/{name}", quality=80, optimize=True, progressive=True)
        tiles.append([box[0], box[1], box[2] - box[0], box[3] - box[1], name])
recs = []
for (i, x, y, w, h) in place:
    r = one[i]
    recs.append([PAD + x, PAD + y, w, h, i, r["date_ct"], r["type"], r["word"], r["text"]])
json.dump({"W": W, "H": SH, "ov": OV, "tiles": tiles, "posts": recs, "missing": missing}, open(f"{OUT}/site/wall.json", "w"), ensure_ascii=False, separators=(",", ":"))
tot = sum(os.path.getsize(f"{OUT}/site/{t[4]}") for t in tiles)
print("overview MB", os.path.getsize(f"{OUT}/site/overview.jpg") / 1e6, "tiles", len(tiles), "MB", tot / 1e6,
      "json KB", os.path.getsize(f"{OUT}/site/wall.json") / 1e3)
