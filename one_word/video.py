"""Render a 60-second video of the one-word wall building itself, post by post, in the order he posted them.

    python one_word/video.py      # after render.js and collage.py; writes out/musk-one-word-<year>-video.mp4

0-3s title card. 3-48s the wall builds outward from the first post, keeping roughly the frame's shape, while the
camera pulls back to keep every post placed so far in view and posts arrive faster and faster (exponential pace),
with a running count and date. 48-56s the
finished wall, then every "True", "Yes" and "Wow" lit in turn. 56-60s closing card with the numbers.
"""
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = f"{HERE}/out"
SHOTS = f"{OUT}/shots"
FW, FH, FPS, SECONDS = 1920, 1080, 30, 60
BG, BLUE, WHITE = (11, 13, 16), (29, 155, 240), (255, 255, 255)
TITLE_END, BUILD0, BUILD1, HL0, END0 = 3.0, 3.0, 48.0, 49.4, 56.0
PACE = 7.5          # higher = slower start, faster finish
HIGHLIGHT = ["true", "yes", "wow"]
FONT = "/usr/share/fonts/opentype/inter/"
f_big = ImageFont.truetype(FONT + "InterDisplay-Bold.otf", 66)
f_mid = ImageFont.truetype(FONT + "Inter-Medium.otf", 26)
f_small = ImageFont.truetype(FONT + "Inter-Regular.otf", 20)
AP_MONTHS = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]

wall = json.load(open(f"{OUT}/site/wall.json"))
posts = [list(p) for p in wall["posts"]]   # [x, y, w, h, id, date_ct, type, word, text], oldest first; x, y replaced below
N = len(posts)


def center_out_layout(posts, gap=10, pad=40):
    """Masonry that grows from the middle: each post goes into the shortest active column, above or below the centre
    line, and two outer columns open whenever the block gets taller than 16:9."""
    cols, at = {0: [0, 0]}, []
    for p in posts:
        w, h = p[2], p[3]
        c = min(cols, key=lambda k: (cols[k][1] - cols[k][0], abs(k), k))
        top, bot = cols[c]
        if bot <= -top:
            at.append((c, bot)); cols[c][1] = bot + h + gap
        else:
            at.append((c, top - gap - h)); cols[c][0] = top - gap - h
        n = len(cols)
        if sum(b - t for t, b in cols.values()) / n * 16 / 9 > n * (w + gap):
            k = n // 2 + 1
            cols[-k], cols[k] = [0, 0], [0, 0]
    tw = posts[0][2] + gap
    cmin, ymin = min(cols), min(t for t, _ in cols.values())
    for p, (c, y) in zip(posts, at):
        p[0], p[1] = pad + (c - cmin) * tw, pad + y - ymin
    return pad * 2 + len(cols) * tw - gap, pad * 2 + max(b for _, b in cols.values()) - ymin - gap


W, H = center_out_layout(posts)
YEAR = posts[0][5][:4]
total_responses = int(sys.argv[1]) if len(sys.argv) > 1 else 11744   # replies + quotes in the period, from find.py


def ap_date(d):
    return f"{AP_MONTHS[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}"


def ap_range(a, b):
    return f"{ap_date(a)[:-6]} to {ap_date(b)}" if a[:4] == b[:4] else f"{ap_date(a)} to {ap_date(b)}"


# Two copies of the wall, built up as posts are placed: full size for mid zoom, quarter size for wide shots.
# Close-ups draw straight from the 2x screenshots so text stays sharp.
L1 = Image.new("RGB", (W, H), BG)
L4 = Image.new("RGB", (W // 4 + 1, H // 4 + 1), BG)
src_cache, placed = {}, 0
bbox = [math.inf, math.inf, -math.inf, -math.inf]


def place_next():
    global placed
    x, y, w, h, pid = posts[placed][:5]
    im = Image.open(f"{SHOTS}/{pid}.png").convert("RGB")
    t1 = im.resize((w, h), Image.LANCZOS)
    L1.paste(t1, (x, y))
    L4.paste(t1.resize((max(1, round(w / 4)), max(1, round(h / 4))), Image.LANCZOS), (round(x / 4), round(y / 4)))
    if placed < 60:
        src_cache[pid] = im
    bbox[0], bbox[1] = min(bbox[0], x), min(bbox[1], y)
    bbox[2], bbox[3] = max(bbox[2], x + w), max(bbox[3], y + h)
    placed += 1


def target_camera():
    """Frame every post placed so far."""
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    vw = max(560, bw * 1.08 + 160, (bh * 1.08 + 160) * 16 / 9)
    return (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2, vw


def render(cx, cy, vw):
    vh = vw * 9 / 16
    z = FW / vw
    x0, y0 = cx - vw / 2, cy - vh / 2
    img = Image.new("RGB", (FW, FH), BG)
    if z >= 1 and placed <= 60:
        for x, y, w, h, pid in (p[:5] for p in posts[:placed]):
            if x > x0 + vw or x + w < x0 or y > y0 + vh or y + h < y0:
                continue
            img.paste(src_cache[pid].resize((round(w * z), round(h * z)), Image.LANCZOS),
                      (round((x - x0) * z), round((y - y0) * z)))
        return img
    lvl, s = (L1, 1) if z >= 0.25 else (L4, 4)
    ix0, iy0, ix1, iy1 = max(0, x0), max(0, y0), min(W, x0 + vw), min(H, y0 + vh)
    if ix1 <= ix0 or iy1 <= iy0:
        return img
    sx0, sy0 = int(ix0 / s), int(iy0 / s)
    crop = lvl.crop((sx0, sy0, min(lvl.width, math.ceil(ix1 / s)), min(lvl.height, math.ceil(iy1 / s))))
    size = (max(1, round(crop.width * s * z)), max(1, round(crop.height * s * z)))
    img.paste(crop.resize(size, Image.LANCZOS, reducing_gap=2.0), (round((sx0 * s - x0) * z), round((sy0 * s - y0) * z)))
    return img


def label(img, big, mid, small):
    d = ImageDraw.Draw(img, "RGBA")
    pad, gap = 22, 6
    rows = [(big, f_big, WHITE), (mid, f_mid, WHITE), (small, f_small, (160, 168, 176))]
    sizes = [d.textbbox((0, 0), t, font=f) for t, f, _ in rows]
    bw = max(b[2] - b[0] for b in sizes) + pad * 2
    bh = sum(b[3] for b in sizes) + gap * 2 + pad * 2
    x, y = 28, FH - 28 - bh
    d.rounded_rectangle((x, y, x + bw, y + bh), 14, fill=(11, 13, 16, 225), outline=(55, 62, 72, 255), width=2)
    cy = y + pad
    for (t, f, c), b in zip(rows, sizes):
        d.text((x + pad, cy), t, font=f, fill=c)
        cy += b[3] + gap
    return img


def card(lines, x=150):
    """lines: (text, font, colour, space_after); wraps to 1620px and centres the block vertically."""
    img = Image.new("RGB", (FW, FH), BG)
    d = ImageDraw.Draw(img)
    laid = []
    for text, font, colour, after in lines:
        words, cur = text.split(), ""
        for w in words:
            trial = (cur + " " + w).strip()
            if d.textlength(trial, font=font) > 1620 and cur:
                laid.append((cur, font, colour, 0))
                cur = w
            else:
                cur = trial
        laid.append((cur, font, colour, after))
    heights = [font.getbbox("Hg")[3] * 1.2 for _, font, _, _ in laid]
    total = sum(heights) + sum(a for *_, a in laid)
    y = (FH - total) / 2
    for (text, font, colour, after), h in zip(laid, heights):
        d.text((x, y), text, font=font, fill=colour)
        y += h + after
    return img


title = card([
    ("Elon Musk's one-word replies", ImageFont.truetype(FONT + "InterDisplay-Bold.otf", 104), WHITE, 34),
    (f"Each reply and quote post logged from {ap_range(posts[0][5], posts[-1][5])} that was a single word, "
     "in the order he posted them", ImageFont.truetype(FONT + "Inter-Regular.otf", 42), (190, 197, 204), 0),
])
share = round(100 * N / total_responses)
end = card([
    (f"{N:,}", ImageFont.truetype(FONT + "InterDisplay-Bold.otf", 200), WHITE, 10),
    (f"one-word replies and quote posts by Elon Musk, {ap_range(posts[0][5], posts[-1][5])}",
     ImageFont.truetype(FONT + "Inter-Medium.otf", 46), WHITE, 18),
    (f"{share}% of his {total_responses:,} replies and quote posts in that span",
     ImageFont.truetype(FONT + "Inter-Regular.otf", 42), (190, 197, 204), 60),
    ("Source: Musk Post Tracker. Each image is X's own embed of the post.",
     ImageFont.truetype(FONT + "Inter-Regular.otf", 28), (130, 138, 146), 0),
])

path = f"{OUT}/musk-one-word-{YEAR}-video.mp4"
# PREVIEW="2,6,12" saves stills at those seconds to out/preview/ instead of encoding
PREVIEW = {round(float(x) * FPS) for x in os.environ.get("PREVIEW", "").split(",") if x}
if PREVIEW:
    os.makedirs(f"{OUT}/preview", exist_ok=True)
ff = None if PREVIEW else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "9M",
                       "-bufsize", "18M", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)

place_next()
cx, cy, vw = target_camera()
lv = math.log(vw)
frozen = hl_base = None
hl_imgs = {}
seg = (END0 - HL0) / len(HIGHLIGHT)
for f in range(FPS * SECONDS):
    t = f / FPS
    if t < BUILD1 + (HL0 - BUILD1):   # title, build and hold all advance the camera
        u = min(1, max(0, (t - BUILD0) / (BUILD1 - BUILD0)))
        n = min(N, max(1, math.ceil(N * (math.exp(PACE * u) - 1) / (math.exp(PACE) - 1))))
        while placed < n:
            place_next()
        tx, ty, tw = target_camera()
        a = 0.1 if t < BUILD1 else 0.15
        cx += (tx - cx) * a
        cy += (ty - cy) * a
        lv += (math.log(tw) - lv) * a
        frozen = (cx, cy, math.exp(lv))
        if PREVIEW and f not in PREVIEW:
            continue
        frame = label(render(cx, cy, math.exp(lv)), f"{placed:,}", ap_date(posts[placed - 1][5]),
                      "one-word replies and quotes")
        if t < TITLE_END:
            frame = title if t < TITLE_END - 0.4 else Image.blend(title, frame, (t - (TITLE_END - 0.4)) / 0.4)
            if t < 0.4:
                frame = Image.blend(Image.new("RGB", (FW, FH), BG), frame, t / 0.4)
    else:
        if PREVIEW and f not in PREVIEW:
            continue
        if hl_base is None:
            hl_base = render(*frozen)
            dim = Image.eval(hl_base, lambda v: int(v * 0.18))
            z = FW / frozen[2]
            x0, y0 = frozen[0] - frozen[2] / 2, frozen[1] - frozen[2] * 9 / 32
            for w in HIGHLIGHT:
                hits = [p for p in posts if p[7].lower() == w]
                mask = Image.new("L", (FW, FH), 0)
                md = ImageDraw.Draw(mask)
                boxes = [((p[0] - x0) * z, (p[1] - y0) * z, (p[0] + p[2] - x0) * z, (p[1] + p[3] - y0) * z) for p in hits]
                for b in boxes:
                    md.rectangle(b, fill=255)
                im = Image.composite(hl_base, dim, mask)
                od = ImageDraw.Draw(im)
                for b in boxes:
                    od.rectangle((b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1), outline=BLUE, width=2)
                forms = {}
                for p in hits:
                    forms[p[7]] = forms.get(p[7], 0) + 1
                shown = max(forms, key=forms.get)
                hl_imgs[w] = label(im, f"“{shown}”", f"{len(hits):,} times", f"of {N:,} one-word posts")
            plain = label(hl_base.copy(), f"{N:,}", ap_date(posts[-1][5]), "one-word replies and quotes")
        if t < END0:
            i = min(len(HIGHLIGHT) - 1, int((t - HL0) / seg))
            prev = plain if i == 0 else hl_imgs[HIGHLIGHT[i - 1]]
            k = min(1, (t - HL0 - i * seg) / 0.35)
            frame = Image.blend(prev, hl_imgs[HIGHLIGHT[i]], k) if k < 1 else hl_imgs[HIGHLIGHT[i]]
        else:
            k = min(1, (t - END0) / 0.5)
            frame = Image.blend(hl_imgs[HIGHLIGHT[-1]], end, k) if k < 1 else end
    if PREVIEW:
        frame.save(f"{OUT}/preview/{t:05.1f}s.png")
        continue
    ff.stdin.write(frame.tobytes())
    if f % 150 == 0:
        print(f"{t:4.1f}s frame {f} placed {placed}", flush=True)
if ff:
    ff.stdin.close()
    ff.wait()
    print("wrote", path, os.path.getsize(path) / 1e6, "MB")
