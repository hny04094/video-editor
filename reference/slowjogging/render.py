import numpy as np, subprocess, json, math, sys, os, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
SRC = f"{D}/dl/v.mp4"
W, H, FPS = 1920, 1080, 30
END = float(os.environ.get("END", 418.6))
START = float(os.environ.get("START", 0))
OUT = os.environ.get("OUT", f"{D}/video_noaudio.mp4")
TITLEF = f"{D}/DoHyeon.ttf"
SUBF = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"

_fc = {}
def font(path, size, idx=None):
    k = (path, size)
    if k not in _fc:
        if path.endswith(".ttc"):
            _fc[k] = ImageFont.truetype(path, size, index=1)  # KR
        else:
            _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------- easing ----------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back_out(x):
    x = clamp(x); c1 = 1.9; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def env(t, t0, t1, fi=0.25, fo=0.25):
    if t < t0 or t > t1: return 0
    return min(clamp((t - t0) / fi) if fi else 1, clamp((t1 - t) / fo) if fo else 1)

# ---------- colors ----------
RED = (235, 59, 59, 255); ORANGE = (255, 122, 40, 255); YEL = (255, 214, 0, 255)
WHITE = (255, 255, 255, 255); DARK = (15, 15, 20, 215); GREEN = (40, 200, 110, 255)

# ---------- sprites ----------
_sc = {}
def text_sprite(text, size, fill=WHITE, fontpath=TITLEF, bg=None, pad=(28, 14), radius=18,
                stroke=0, stroke_fill=(0, 0, 0, 255), shadow=True):
    k = ("t", text, size, fill, fontpath, bg, pad, radius, stroke, shadow)
    if k in _sc: return _sc[k]
    f = font(fontpath, size)
    bb = f.getbbox(text, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = pad if bg else (stroke + 6, stroke + 6)
    sw, sh = tw + 2 * px, th + 2 * py
    m = 16
    im = Image.new("RGBA", (sw + 2 * m, sh + 2 * m), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if bg:
        if shadow:
            sh_im = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh_im).rounded_rectangle([m, m + 6, m + sw, m + sh + 6], radius, fill=(0, 0, 0, 110))
            im = Image.alpha_composite(im, sh_im.filter(ImageFilter.GaussianBlur(6)))
            d = ImageDraw.Draw(im)
        d.rounded_rectangle([m, m, m + sw, m + sh], radius, fill=bg)
    elif shadow:
        sh_im = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh_im).text((m + px - bb[0] + 3, m + py - bb[1] + 4), text, font=f, fill=(0, 0, 0, 170),
                                   stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        im = Image.alpha_composite(im, sh_im.filter(ImageFilter.GaussianBlur(4)))
        d = ImageDraw.Draw(im)
    d.text((m + px - bb[0], m + py - bb[1]), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    _sc[k] = im
    return im

NOTO = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"
NB, NBO, NM, NR = NOTO.format("Black"), NOTO.format("Bold"), NOTO.format("Medium"), NOTO.format("Regular")

def label(parts, size, fp=None, shadow=True):
    """box-less text. parts: (text, color[, style]) style: 'f' fill, 'o' hollow outline, 's' fill + white stroke"""
    fp = fp or NB
    parts = [p if len(p) == 3 else (p[0], p[1], "f") for p in parts]
    k = ("lab", tuple(parts), size, fp, shadow)
    if k in _sc: return _sc[k]
    f = font(fp, size)
    asc, desc = f.getmetrics()
    sw = max(3, size // 22)
    tw = int(sum(f.getlength(p[0]) for p in parts)) + 2 * sw
    m = size // 3 + 24
    Wd, Hd = tw + 2 * m, asc + desc + 2 * m
    main = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    x = m + sw
    for text, col, st in parts:
        lay = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if st == "o":
            ow = max(3, size // 26)
            d.text((x, m), text, font=f, fill=col, stroke_width=ow, stroke_fill=col)
            inner = Image.new("L", (Wd, Hd), 0)
            ImageDraw.Draw(inner).text((x, m), text, font=f, fill=255)
            a = np.asarray(lay.getchannel("A")).astype(np.float32) * (1 - np.asarray(inner).astype(np.float32) / 255)
            lay.putalpha(Image.fromarray(a.astype(np.uint8)))
        elif st == "s":
            d.text((x, m), text, font=f, fill=col, stroke_width=sw, stroke_fill=WHITE)
        else:
            d.text((x, m), text, font=f, fill=col)
        main = Image.alpha_composite(main, lay)
        x += f.getlength(text)
    if shadow:
        al = main.getchannel("A")
        out = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
        g = al.filter(ImageFilter.GaussianBlur(max(6, size // 5))).point(lambda v: int(v * 0.45))
        out.putalpha(g)
        s1 = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
        s1.putalpha(al.filter(ImageFilter.GaussianBlur(max(2, size // 16))).point(lambda v: int(v * 0.7)))
        out = Image.alpha_composite(out, s1.transform(s1.size, Image.AFFINE, (1, 0, 0, 0, 1, -max(2, size // 28))))
        main = Image.alpha_composite(out, main)
    _sc[k] = main
    return main

def rich_sprite(parts, size, bg=None, **kw):
    return label(parts, size)

def ss(fn, w, h, key):
    """supersampled shape sprite"""
    if key in _sc: return _sc[key]
    im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), 3)
    im = im.resize((w, h), Image.LANCZOS)
    _sc[key] = im
    return im

def arrow_sprite(length, thick=26, head=70, color=RED, double=False, outline=True):
    length = max(int(length), head + 4)
    hw = head
    h = int(hw * 1.25) + 12
    def fn(d, s):
        cy = h * s / 2
        L = length * s; T = thick * s; HL = hw * s; HW = hw * 0.62 * s
        x0 = (HL if double else 6 * s)
        pts = [(x0, cy - T / 2), (L - HL, cy - T / 2), (L - HL, cy - HW), (L - 4 * s, cy), (L - HL, cy + HW), (L - HL, cy + T / 2), (x0, cy + T / 2)]
        if double:
            pts = pts + [(x0, cy + HW), (4 * s, cy), (x0, cy - HW)]
        if outline:
            d.polygon(pts, fill=color, outline=(255, 255, 255, 255), width=int(4 * s))
        else:
            d.polygon(pts, fill=color)
    return ss(fn, length + 8, h, ("arrow", length, thick, head, color, double, outline))

def ring_sprite(r, width=10, color=RED):
    def fn(d, s):
        d.ellipse([width * s, width * s, (2 * r + width) * s, (2 * r + width) * s], outline=color, width=int(width * s))
    return ss(fn, 2 * r + 2 * width, 2 * r + 2 * width, ("ring", r, width, color))

def x_sprite(sz, color=RED, width=None):
    width = width or max(8, sz // 6)
    def fn(d, s):
        p = width * s
        d.line([(p, p), (sz * s - p, sz * s - p)], fill=color, width=int(width * s))
        d.line([(sz * s - p, p), (p, sz * s - p)], fill=color, width=int(width * s))
    return ss(fn, sz, sz, ("x", sz, color))

def o_sprite(sz, color=GREEN, width=None):
    width = width or max(8, sz // 7)
    def fn(d, s):
        p = width * s / 2 + 2 * s
        d.ellipse([p, p, sz * s - p, sz * s - p], outline=color, width=int(width * s))
    return ss(fn, sz, sz, ("o", sz, color))

def check_sprite(sz, color=GREEN):
    def fn(d, s):
        d.ellipse([0, 0, sz * s, sz * s], fill=color)
        w = int(sz * 0.12 * s)
        d.line([(sz * .26 * s, sz * .52 * s), (sz * .43 * s, sz * .69 * s), (sz * .75 * s, sz * .33 * s)], fill=WHITE, width=w, joint="curve")
    return ss(fn, sz, sz, ("chk", sz, color))

def warn_sprite(sz):
    def fn(d, s):
        S = sz * s
        d.polygon([(S / 2, S * .05), (S * .97, S * .92), (S * .03, S * .92)], fill=YEL, outline=(0, 0, 0, 255), width=int(4 * s))
        d.rounded_rectangle([S * .46, S * .32, S * .54, S * .66], radius=int(3 * s), fill=(0, 0, 0, 255))
        d.ellipse([S * .455, S * .72, S * .545, S * .81], fill=(0, 0, 0, 255))
    return ss(fn, sz, sz, ("warn", sz))

def burst_sprite(sz, color=YEL, n=12):
    def fn(d, s):
        S = sz * s; c = S / 2; pts = []
        for i in range(2 * n):
            r = (c * 0.98) if i % 2 == 0 else (c * 0.62)
            a = math.pi * i / n
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=color, outline=(255, 255, 255, 255), width=int(5 * s))
    return ss(fn, sz, sz, ("burst", sz, color, n))

def numcircle_sprite(n, sz, bg=ORANGE, fg=WHITE):
    def fn(d, s):
        d.ellipse([0, 0, sz * s, sz * s], fill=bg)
        d.text((sz * s / 2, sz * s / 2 - 2 * s), str(n), font=font(NB, int(sz * 0.6 * s)), fill=fg, anchor="mm")
    return ss(fn, sz, sz, ("nc", n, sz, bg))

def place(canvas, sprite, cx, cy, scale=1.0, alpha=1.0, rot=0, anchor="c"):
    if alpha <= 0.01 or scale <= 0.01: return
    sp = sprite
    if rot:
        sp = sp.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BILINEAR)
    if alpha < 0.99:
        a = sp.getchannel("A").point(lambda v: int(v * alpha))
        sp = sp.copy(); sp.putalpha(a)
    if anchor == "c": x, y = cx - sp.width / 2, cy - sp.height / 2
    elif anchor == "l": x, y = cx, cy - sp.height / 2
    elif anchor == "r": x, y = cx - sp.width, cy - sp.height / 2
    x, y = int(round(x)), int(round(y))
    # clip
    sx0, sy0 = max(0, -x), max(0, -y)
    ex, ey = min(sp.width, W - x), min(sp.height, H - y)
    if ex <= sx0 or ey <= sy0: return
    if sx0 or sy0 or ex < sp.width or ey < sp.height:
        sp = sp.crop((sx0, sy0, ex, ey)); x += sx0; y += sy0
    canvas.alpha_composite(sp, (x, y))

def pop(t, t0, t1, dur=0.35, fo=0.25):
    """returns (scale, alpha) for pop-in / fade-out"""
    if t < t0 or t > t1: return 0, 0
    sc = back_out((t - t0) / dur)
    a = min(clamp((t - t0) / 0.12), clamp((t1 - t) / fo))
    return sc, a

# ---------- zoom ----------
# (t0, t1, scale, cx, cy, ramp)
ZOOMS = [
    (0.0, 4.2, 1.12, 960, 600, 4.0),     # slow push on shoes
    (14.1, 19.6, 1.55, 1120, 600, 0.6),  # knee
        (93.0, 97.1, 1.35, 990, 820, 0.5),   # feet - 보폭
    (97.3, 113.7, 1.3, 1000, 820, 0.5), # feet - 착지
    (116.0, 120.3, 1.45, 880, 560, 0.5), # head down
    (129.3, 133.6, 1.45, 1000, 480, 0.5),# head front
    (148.4, 154.7, 1.3, 1120, 520, 0.5),   # belly
    (159.7, 164.7, 1.35, 1000, 720, 0.5),  # handles
    (194.5, 200.5, 1.45, 970, 470, 0.6),   # speed display
]
def zoom_at(t):
    for t0, t1, s, cx, cy, r in ZOOMS:
        if t0 <= t <= t1:
            k = min(ease_io((t - t0) / r), ease_io((t1 - t) / min(r, 0.5)) if t1 < END - 0.5 else 1)
            if t0 == 0.0: k = ease_io((t - t0) / r)
            return 1 + (s - 1) * k, cx, cy
    return 1.0, 960, 540
def zoom_box(s, cx, cy):
    bw, bh = W / s, H / s
    x0 = clamp(cx - bw / 2, 0, W - bw); y0 = clamp(cy - bh / 2, 0, H - bh)
    return x0, y0, bw, bh
def to_screen(p, zb):
    x0, y0, bw, bh = zb
    return (p[0] - x0) * W / bw, (p[1] - y0) * H / bh

SHAKES = []
def shake(t):
    for t0, d, amp in SHAKES:
        if t0 <= t <= t0 + d:
            k = 1 - (t - t0) / d
            return amp * k * math.sin(t * 90), amp * k * math.cos(t * 70)
    return 0, 0

# ---------- subtitles ----------
SUBS = json.load(open(f"{D}/subs.json"))
def draw_sub(canvas, t):
    for s0, s1, txt in SUBS:
        if s0 <= t < s1:
            sp = text_sprite(txt, 50, fill=WHITE, fontpath=SUBF, bg=(0, 0, 0, 115), pad=(26, 12), radius=4, shadow=False)
            place(canvas, sp, W / 2, 1012)
            return

# ---------- title cards ----------
TITLES = [(68.85, 72.6, "슬로우조깅 자세"), (200.59, 204.9, "슬로우조깅, 처음 시작한다면?"), (237.03, 241.4, "런닝머신 슬로우조깅만의 효과는?")]
CHAR_DT = 0.11
def draw_title(img, t):
    for t0, t1, txt in TITLES:
        if t0 - 0.25 <= t <= t1:
            a = min(clamp((t - t0 + 0.25) / 0.25), clamp((t1 - t) / 0.3))
            arr = np.asarray(img).copy()
            arr[..., :3] = (arr[..., :3] * (1 - 0.62 * a)).astype(np.uint8)
            img.paste(Image.fromarray(arr))
            n = int(clamp((t - t0) / CHAR_DT, 0, len(txt)) + (1 if t >= t0 else 0))
            n = min(n, len(txt))
            TS = min(150, int(150 * 1720 / font(NB, 150).getlength(txt)))
            f = font(NB, TS)
            full_w = f.getlength(txt)
            shown = txt[:n]
            if shown:
                sp = label([(shown, WHITE)], TS, shadow=False)
                # left-align to where full text starts so typing grows to the right
                x = W / 2 - full_w / 2 - (TS // 3 + 24 + TS // 22)
                place(img, sp, x, 470, alpha=a, anchor="l")
            # cursor
            if n < len(txt) or (t - t0) % 0.6 < 0.3:
                cx = W / 2 - full_w / 2 + f.getlength(shown) + 14
                if a > 0.5 and t < t1 - 0.3:
                    ImageDraw.Draw(img).rectangle([cx, 470 - TS * 0.47, cx + 10, 470 + TS * 0.5], fill=(255, 255, 255, int(230 * a)))
            return True
    return False

# ---------- tracking ----------
TRK = json.load(open(f"{D}/track.json"))
def trk(name, t, fallback):
    d = TRK.get(name, {}); f = int(round(t * FPS)); pts = []
    for k in range(f - 5, f + 6):
        v = d.get(str(k))
        if v: pts.append(v[:2])
    if not pts: return fallback
    return float(np.mean([p[0] for p in pts])), float(np.mean([p[1] for p in pts]))

# ---------- section number badges ----------
BADGES = [(87.0, 97.2, 1, "보폭"), (97.2, 113.8, 2, "착지"), (115.9, 137.8, 3, "고개"), (137.9, 168.6, 4, "상체"),
          (168.75, 183.2, 5, "팔"), (183.23, 200.4, 6, "속도"),
          (246.85, 293.5, 1, "부상 방지"), (293.59, 317.0, 2, "일정한 속도 유지"), (317.17, 358.0, 3, "근육 증가")]
def draw_badge(img, t):
    for t0, t1, n, lab in BADGES:
        if t0 <= t < t1:
            sc, a = pop(t, t0, t1 + 0.2, 0.4, 0.2)
            place(img, numcircle_sprite(n, 78), 92, 92, scale=sc, alpha=a)
            place(img, label([(lab, WHITE)], 70), 128, 92, alpha=a * clamp((t - t0) / 0.3), anchor="l")

# ---------- list screen (attachment-1 style) ----------
def dim(img, k):
    if k <= 0: return
    arr = np.asarray(img).copy()
    arr[..., :3] = (arr[..., :3] * (1 - k)).astype(np.uint8)
    img.paste(Image.fromarray(arr))

COLX = {2: [660, 1260], 3: [360, 960, 1560], 4: [300, 740, 1180, 1620]}
def draw_list(img, t, t0, t1, heading, items):
    if not (t0 <= t <= t1): return
    a = env(t, t0, t1, 0.35, 0.35)
    dim(img, 0.58 * a)
    k = ease_out((t - t0) / 0.5)
    place(img, label([(heading, WHITE)], 84, NM, shadow=False), 960, 330 + 24 * (1 - k), alpha=a * k)
    g = ease_out((t - t0 - 0.15) / 0.6)
    if g > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        half = 720 * g
        ImageDraw.Draw(ov).rectangle([960 - half, 468, 960 + half, 469], fill=(255, 255, 255, int(70 * a)))
        img.alpha_composite(ov)
    xs = COLX[len(items)]
    for i, (ts, lines) in enumerate(items):
        if t < ts: continue
        kk = ease_out((t - ts) / 0.5); al = a * kk; dy = 30 * (1 - kk)
        place(img, label([(f"{i+1:02d}", (205, 205, 205, 255))], 38, NR, shadow=False), xs[i], 545 + dy, alpha=al)
        for j, ln in enumerate(lines):
            place(img, label([(ln, WHITE)], 76, NM, shadow=False), xs[i], 650 + j * 92 + dy, alpha=al)

LISTS = [
    (61.0, 68.5, "러닝머신 슬로우조깅의 장점", [(61.9, ["부상", "방지"]), (64.6, ["추운 날씨에도", "걱정 없음"])]),
    (107.7, 113.75, "올바른 착지 순서", [(107.75, ["발목, 종아리", "힘 빼기"]), (109.6, ["앞꿈치", "먼저 닿기"]), (111.25, ["뒤꿈치", "따라 닿기"])]),
    (120.37, 129.3, "고개가 숙여지면", [(122.0, ["등, 허리", "굽음"]), (123.85, ["엉덩이", "뒤로 빠짐"]), (125.45, ["자세", "무너짐"]), (127.2, ["관절 부하", "증가"])]),
]

# ---------- motion graphics (per-time) ----------
def countnum(t, t0, dur, a, b, fmt):
    k = ease_out((t - t0) / dur)
    return fmt(a + (b - a) * k)

def stack(img, t, t0, t1, l1, l2, x, y, size=130, t2=None, gap=None):
    """attachment-style 2-line text: line1 hollow outline, line2 solid white; slides in from the right"""
    if not (t0 <= t <= t1): return
    t2 = t0 + 0.3 if t2 is None else t2
    gap = gap or int(size * 1.13)
    a = env(t, t0, t1, 0.15, 0.3)
    k1 = ease_out((t - t0) / 0.45)
    if l1: place(img, label([(l1, WHITE, "o")], size), x + 80 * (1 - k1), y, 1, a * k1)
    if l2 and t >= t2:
        k2 = ease_out((t - t2) / 0.45)
        place(img, label([(l2, WHITE)], size), x + 80 * (1 - k2), y + (gap if l1 else 0), 1, a * k2)

def draw_fx(img, t, zb):
    P = lambda p: to_screen(p, zb)
    # 30% stat
    if 7.0 <= t <= 10.95:
        num = countnum(t, 7.2, 1.0, 0, 30, lambda v: f"{int(round(v))}%")
        stack(img, t, 7.15, 10.95, f"초보 러너 {num}", "6개월 안에 포기", 1530, 380, 96, t2=8.6)
    # cause #1 = injury
    stack(img, t, 11.0, 13.6, "포기 원인 1위", "부상", 1600, 380, 100, t2=12.25)
    # knee pain ring (tracked)
    if 14.6 <= t <= 19.6:
        a = env(t, 14.6, 19.6, 0.2, 0.3)
        kp = P(trk("knee_man", t, (1150, 650)))
        for i in range(2):
            ph = ((t - 14.6) * 0.8 + i / 2) % 1
            place(img, ring_sprite(60, 8, RED), kp[0], kp[1], 0.7 + 1.3 * ph, a * (1 - ph))
        place(img, ring_sprite(80, 10, RED), kp[0], kp[1], back_out((t - 14.6) / 0.4), a)
    # question (reference style)
    stack(img, t, 19.85, 22.5, "러닝이", "문제일까?", 1560, 360, 150, gap=170)
    # conclusion
    stack(img, t, 78.5, 82.5, "속도 ↓ + 자세 그대로", "= 충격도 그대로", 960, 200, 110, t2=80.5)
    # bend knee (tracked pointer kept)
    if 87.1 <= t <= 92.6:
        kp = trk("knee_wL", t, (1270, 845))
        sc, a = pop(t, 87.6, 92.6)
        place(img, ring_sprite(66, 9, YEL), kp[0], kp[1], sc, a)
        place(img, arrow_sprite(160, 16, 44, YEL), kp[0] - 150, kp[1] - 75, sc, a, rot=-28)
    stack(img, t, 87.6, 92.6, "무릎을", "살짝 굽히기", 560, 300, 110)
    # stride (arrow kept)
    if 93.0 <= t <= 97.15:
        a = env(t, 93.2, 97.15, 0.2, 0.25)
        y = P((0, 930))[1]
        xl, xr = P((780, 0))[0], P((1250, 0))[0]
        L = (xr - xl) * ease_out((t - 93.2) / 0.5)
        if L > 80:
            place(img, arrow_sprite(L, 20, 52, YEL, double=True), xl + L / 2, y, 1, a)
    stack(img, t, 93.4, 97.15, "보폭은", "발 길이의 ½", 960, 170, 110)
    # forefoot (freeze frame) - toes point LEFT, forefoot = lower-left tip of front shoe
    if 97.25 <= t <= 99.6:
        sc, a = pop(t, 97.3, 99.6)
        b = 25 * abs(math.sin((t - 97.3) * 5))
        fp = P((1000, 905))
        place(img, arrow_sprite(170, 24, 60, YEL), fp[0], fp[1] - 240 + b, sc, a, rot=-90)
        place(img, ring_sprite(95, 10, YEL), fp[0], fp[1], sc, a)
    stack(img, t, 97.3, 99.6, "앞꿈치로", "착지", 1500, 170, 110)
    # head down (tracked arrow kept)
    if 116.4 <= t <= 120.4:
        a = env(t, 116.4, 120.4, 0.2, 0.25)
        hp = P(trk("head_w", t, (950, 390))); hp = (hp[0] - 30, hp[1] + 30)
        cp = P((700, 700))
        ang = math.degrees(math.atan2(-(cp[1] - hp[1]), cp[0] - hp[0]))
        Ltot = math.hypot(cp[0] - hp[0], cp[1] - hp[1])
        L = ease_out((t - 116.9) / 0.5) * Ltot * 0.85
        if L > 80:
            ux, uy = (cp[0] - hp[0]) / Ltot, (cp[1] - hp[1]) / Ltot
            place(img, arrow_sprite(L, 18, 50, RED), hp[0] + ux * L / 2, hp[1] + uy * L / 2, 1, a, rot=ang)
    stack(img, t, 118.0, 120.4, "고개 숙임", "주의!", 1540, 200, 110)
    # look forward (tracked arrow kept)
    if 129.35 <= t <= 133.6:
        a = env(t, 129.4, 133.6, 0.2, 0.3)
        hp = P(trk("head_w", t, (950, 390)))
        g = ease_out((t - 130.4) / 0.45)
        if g > 0.05:
            L = 520 * g
            place(img, arrow_sprite(L, 60, 130, RED), hp[0] - 110 - L / 2, hp[1] + 10, 1, a, rot=180)
    stack(img, t, 130.5, 133.6, "시선은", "정면!", 1560, 200, 120)

# ================= part 2 (2:12 ~ end) =================
def line_seg(img, p0, p1, color, width, alpha, dash=None):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    c = color[:3] + (int(255 * alpha),)
    if dash:
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); n = max(1, int(L / dash))
        for i in range(0, n, 2):
            a0, a1 = i / n, min(1, (i + 1) / n)
            d.line([(p0[0] + (p1[0] - p0[0]) * a0, p0[1] + (p1[1] - p0[1]) * a0),
                    (p0[0] + (p1[0] - p0[0]) * a1, p0[1] + (p1[1] - p0[1]) * a1)], fill=c, width=width)
    else:
        d.line([p0, p1], fill=c, width=width)
    img.alpha_composite(ov)

def seq_stack(img, t, l1, items, t_end, x, y, size=110):
    """line1 fixed (hollow); line2 switches through items [(ts, text)]"""
    if not (items[0][0] <= t <= t_end): return
    a = env(t, items[0][0], t_end, 0.15, 0.3)
    k1 = ease_out((t - items[0][0]) / 0.45)
    if l1: place(img, label([(l1, WHITE, "o")], size), x + 80 * (1 - k1), y, 1, a * k1)
    cur = [it for it in items if it[0] <= t][-1]
    k2 = ease_out((t - cur[0]) / 0.35)
    place(img, label([(cur[1], WHITE)], size), x + 60 * (1 - k2), y + int(size * 1.13), 1, a * k2)

def subscribe_sprite(done):
    k = ("sub", done)
    if k in _sc: return _sc[k]
    txt = "구독중" if done else "구독"
    bg = (110, 110, 110, 255) if done else (230, 33, 23, 255)
    sp = text_sprite(txt, 64, fill=WHITE, fontpath=NB, bg=bg, pad=(54, 18), radius=14, shadow=True)
    _sc[k] = sp
    return sp

def draw_fx2(img, t, zb):
    P = lambda p: to_screen(p, zb)
    # ---- 4. 상체 ----
    stack(img, t, 138.0, 141.3, "허리는 높이", "등은 곧게", 1580, 200, 100)
    if 141.5 <= t <= 145.4:   # string pulling from crown
        a = env(t, 141.5, 145.4, 0.2, 0.3)
        hp = P(trk("w2_head", t, (960, 380)))
        g = ease_out((t - 141.6) / 0.5)
        top = hp[1] - 70 - 230 * g
        line_seg(img, (hp[0], hp[1] - 70), (hp[0], top + 40), YEL, 6, a, dash=18)
        if g > 0.2: place(img, arrow_sprite(90, 14, 40, YEL), hp[0], top + 20, 1, a, rot=90)
    if 145.5 <= t <= 148.3:   # head-to-foot line
        a = env(t, 145.5, 148.3, 0.2, 0.3)
        hp = P(trk("w2_head", t, (1140, 180))); fp = P(trk("w2_ankle", t, (1290, 1025)))
        g = ease_out((t - 145.6) / 0.6)
        line_seg(img, (hp[0], hp[1] - 60), (hp[0] + (fp[0] - hp[0]) * g, hp[1] - 60 + (fp[1] - hp[1] + 60) * g), YEL, 7, a)
    stack(img, t, 145.5, 148.3, "머리부터 발끝까지", "한 줄로", 560, 240, 100)
    if 148.4 <= t <= 154.6:   # belly
        sh = trk("w2_sho", t, (1120, 300)); hi = trk("w2_hip", t, (1160, 600))
        bp = P((sh[0] + (hi[0] - sh[0]) * 0.75 - 50, sh[1] + (hi[1] - sh[1]) * 0.75))
        sc, a = pop(t, 148.5, 154.6)
        place(img, ring_sprite(70, 9, YEL), bp[0], bp[1], sc, a)
    stack(img, t, 148.5, 154.6, "배에", "살짝 힘주기", 560, 240, 110)
    # handles (pillar-boxed shot)
    if 159.7 <= t <= 164.7:
        sc, a = pop(t, 159.75, 164.7)
        for nm, fb in (("m_wristL", (1100, 770)), ("m_wristR", (900, 730))):
            hp = P(trk(nm, t, fb))
            place(img, ring_sprite(58, 8, RED), hp[0], hp[1], sc, a)
    stack(img, t, 164.8, 168.4, "손잡이는", "놓고 달리기", 1660, 300, 78)
    # ---- 5. 팔 ----
    if 170.0 <= t <= 174.0:
        wp = P(trk("w3_wrist", t, (1110, 460)))
        sc, a = pop(t, 170.0, 174.0)
        place(img, ring_sprite(62, 9, YEL), wp[0], wp[1], sc, a)
    stack(img, t, 168.8, 174.0, "가볍게 주먹 쥐고", "배꼽 높이로", 540, 240, 100)
    if 180.4 <= t <= 183.1:
        a = env(t, 180.4, 183.1, 0.2, 0.3)
        ep = P(trk("w3_elbow", t, (1200, 440)))
        sw = 18 * math.sin((t - 180.4) * 7)
        place(img, arrow_sprite(220, 16, 46, YEL, double=True), ep[0] + sw, ep[1] + 70, 1, a)
    stack(img, t, 177.6, 183.1, "어깨 힘 빼고", "가볍게 팔치기", 540, 240, 100, t2=180.4)
    # ---- 6. 속도 ----
    stack(img, t, 183.3, 189.3, "러닝머신 속도", "3~4단계", 540, 240, 110)
    if 194.5 <= t <= 200.4:
        sp_ = P((970, 450))
        sc, a = pop(t, 194.6, 200.4)
        place(img, ring_sprite(120, 10, YEL), sp_[0], sp_[1], sc, a)
    stack(img, t, 194.6, 200.4, "저는", "4단계", 1580, 200, 120)
    # ---- start: interval ----
    stack(img, t, 205.6, 212.4, "처음엔", "인터벌로 시작", 540, 240, 110)
    stack(img, t, 212.7, 216.1, "1분 조깅", "30초 걷기 반복", 540, 240, 110, t2=214.4)
    seq_stack(img, t, "조깅 시간을 점차", [(216.2, "3분"), (217.69, "3분 → 5분"), (218.53, "3분 → 5분 → 10분")], 222.2, 620, 240, 100)
    stack(img, t, 225.0, 228.0, "익숙해지면", "쉬지 않고 이어서", 540, 240, 100)
    seq_stack(img, t, "조금씩 늘리기", [(231.25, "20분"), (232.21, "20 → 30분"), (233.09, "20 → 30 → 40분"),
                                         (233.97, "20 → 30 → 40 → 50분"), (234.55, "20 → 30 → 40 → 50 → 60분")], 236.8, 760, 200, 90)
    # ---- effect 1. injury prevention ----
    stack(img, t, 265.5, 269.8, "충격 흡수력", "아스팔트보다 ↑", 540, 240, 100)
    stack(img, t, 279.2, 283.5, "정강이뼈 부담", "러닝머신이 더 적어요", 600, 240, 90)
    # ---- effect 2. constant speed ----
    stack(img, t, 304.2, 308.0, "러닝머신은", "일정한 속도 유지", 960, 170, 100)
    # ---- effect 3. muscle ----
    stack(img, t, 329.4, 332.7, "가볍게 뛰기만 해도", "다리 근육 자극", 480, 600, 90)
    stack(img, t, 349.05, 354.3, "앉았다 일어서기", "12.9% 향상", 1380, 330, 110, t2=352.41)
    stack(img, t, 354.43, 357.95, "운동 안 한 그룹", "4.5%", 1380, 330, 110, t2=356.4)
    # ---- summary ----
    seq_stack(img, t, "한 번 더 정리", [(365.45, "대화 가능한 속도"), (367.31, "무릎 살짝 굽히기"), (368.75, "보폭은 좁게"),
                                        (369.95, "착지는 앞꿈치로"), (371.25, "시선은 정면"), (372.53, "허리는 펴고")], 373.9, 560, 240, 100)
    # ---- subscribe ----
    if 411.3 <= t <= 414.4:
        sc, a = pop(t, 411.3, 414.4, 0.35)
        place(img, subscribe_sprite(t >= 412.45), 960, 560, sc * (0.92 if 412.35 <= t < 412.5 else 1), a)

_draw_fx1 = draw_fx
def draw_fx(img, t, zb):
    _draw_fx1(img, t, zb)
    draw_fx2(img, t, zb)

FRZ = (97.4, 99.5, 98.0)
def grab(ts):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ts), "-i", SRC, "-frames:v", "1", "-vf", f"scale={W}:{H}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombuffer("RGB", (W, H), p)
FREEZE = grab(FRZ[2])

def main():
    nframes = int(round((END - START) * FPS))
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(START), "-i", SRC, "-t", str(END - START),
                            "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    fsz = W * H * 3
    for i in range(nframes):
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz: break
        t = START + i / FPS
        fr = Image.frombuffer("RGB", (W, H), buf)
        if FRZ[0] <= t < FRZ[1]: fr = FREEZE
        s, cx, cy = zoom_at(t)
        dx, dy = shake(t)
        zb = zoom_box(s, cx, cy)
        if s > 1.002 or dx or dy:
            x0, y0, bw, bh = zb
            if dx or dy:
                s2 = max(s, 1.03); bw, bh = W / s2, H / s2
                x0 = clamp(cx - bw / 2 + dx, 0, W - bw); y0 = clamp(cy - bh / 2 + dy, 0, H - bh)
                zb = (x0, y0, bw, bh)
            fr = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
        img = fr.convert("RGBA")
        draw_fx(img, t, zb)
        draw_badge(img, t)
        draw_title(img, t)
        draw_sub(img, t)
        # fade in/out
        fade = min(clamp((t - START) / 0.4), clamp((END - t) / 0.6))
        out = img.convert("RGB")
        if fade < 1:
            out = Image.fromarray((np.asarray(out) * fade).astype(np.uint8))
        enc.stdin.write(out.tobytes())
        if i % 300 == 0: print(f"frame {i}/{nframes} t={t:.1f}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("done")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        # render stills for check
        for ts in [float(x) for x in sys.argv[2:]]:
            p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ts), "-i", SRC, "-frames:v", "1", "-vf", f"scale={W}:{H}",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            fr = Image.frombuffer("RGB", (W, H), p)
            if FRZ[0] <= ts < FRZ[1]: fr = FREEZE
            s, cx, cy = zoom_at(ts); zb = zoom_box(s, cx, cy)
            if s > 1.002:
                x0, y0, bw, bh = zb; fr = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
            img = fr.convert("RGBA")
            draw_fx(img, ts, zb); draw_badge(img, ts); draw_title(img, ts); draw_sub(img, ts)
            img.convert("RGB").resize((960, 540)).save(f"{D}/still_{ts}.jpg", quality=85)
    else:
        main()
