#!/usr/bin/env python3
"""Draws the icons of the mods: a round blue badge (white ring, soft glowing grid, transparent corners)
with the mod's items as the game renders them, plus 2D effects (explosion, smoke, an arrow).

The item pictures (mod-icons/renders/*.png) are rendered by the game itself, with the mods' own models
and textures, on a transparent background: `./gradlew runIconRender` under Xvfb in cbc-parts-assembly
(-PwithEnhancedShells) and in create-smart-logistics. The Weather Physics icon uses the tornado of
Weather Physics' own icon (sources/weather_physics_tornado.png).

Usage: python3 mod-icons/draw_icons.py [mod ...]   (needs numpy and Pillow)
Writes mod-icons/<mod>.png (1024x1024, for the CurseForge project) and each mod's
src/main/resources/icon.png (512x512).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZE = 1024

# =============================================================================================
# badge, measured from the reference icon (256 px): ring 3..10, edge line, radial gradient,
# soft grid lines through the centre every 61 px


def badge(n: int = SIZE) -> Image.Image:
    k = n / 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    c = (n - 1) / 2
    dx, dy = (xx - c) / k, (yy - c) / k          # reference pixels from the centre
    r = np.hypot(dx, dy)
    r_out, r_in = 125.0, 118.0

    # the cells darken from the centre to the edge (fitted to the reference: (r/118)^4)
    q = np.clip(r / 118.0, 0, 1.2) ** 4
    base = np.array([77, 145, 203], dtype=np.float64)[None, None] - np.array([23.6, 38.7, 49.5])[None, None] * q[..., None]
    # soft grid lines through the centre every 61.5 px; where two cross they do not add up
    step = 61.5
    gx = np.abs(((dx + step / 2) % step) - step / 2)
    gy = np.abs(((dy + step / 2) % step) - step / 2)
    sigma = 3.3
    line = np.maximum(np.exp(-gx ** 2 / (2 * sigma ** 2)), np.exp(-gy ** 2 / (2 * sigma ** 2)))
    disc = base + np.array([30, 31, 27])[None, None] * line[..., None]
    # thin darker edge just inside the white ring
    edge = np.exp(-((r_in - r) / 1.4) ** 2) * (r <= r_in + 0.6)
    disc = disc - np.array([14, 10, 5])[None, None] * edge[..., None]

    aa = 0.75
    a_disc = np.clip((r_in - r) / aa + 0.5, 0, 1)
    a_all = np.clip((r_out - r) / aa + 0.5, 0, 1)
    ring = np.array([255, 255, 255], dtype=np.float64)[None, None] + \
        np.clip(1 - (r - r_in) / 1.2, 0, 1)[..., None] * np.array([-20, -14, -10])
    img = np.zeros((n, n, 4))
    img[..., :3] = disc * a_disc[..., None] + ring * (1 - a_disc[..., None])
    img[..., 3] = a_all * 255
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")


def disc_mask(n: int = SIZE) -> Image.Image:
    m = Image.new("L", (n, n), 0)
    rr = 118.5 * n / 256
    c = (n - 1) / 2
    ImageDraw.Draw(m).ellipse([c - rr, c - rr, c + rr, c + rr], fill=255)
    return m


# =============================================================================================
# game renders

RENDERS = os.path.join(HERE, "renders")


def item(name: str, height=None, width=None, flip=False, angle=0.0) -> Image.Image:
    """A rendered item, cropped to its edges, mirrored / turned and scaled to the given size."""
    img = Image.open(os.path.join(RENDERS, name + ".png")).convert("RGBA")
    img = img.crop(img.getbbox())
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if angle:
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
        img = img.crop(img.getbbox())
    if height:
        img = img.resize((int(img.width * height / img.height), int(height)), Image.LANCZOS)
    elif width:
        img = img.resize((int(width), int(img.height * width / img.width)), Image.LANCZOS)
    return img


def at(layer: Image.Image, img: Image.Image, cx: float, cy: float) -> None:
    layer.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def soft_shadow(img: Image.Image, dx=10, dy=16, blur=14, alpha=90) -> Image.Image:
    a = img.getchannel("A").point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", img.size, (10, 30, 70, 0))
    sh.putalpha(a)
    pad = blur * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    out.paste(sh, (pad + dx, pad + dy))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out


# =============================================================================================
# 2D effects, drawn 4x and scaled down for smooth edges

def fbm(n: int, seed: int, octaves=(4, 8, 16, 32, 64)) -> np.ndarray:
    """Smooth value noise, 0..1, n x n."""
    rng = np.random.default_rng(seed)
    total = np.zeros((n, n))
    amp, norm = 1.0, 0.0
    for o in octaves:
        g = Image.fromarray((rng.random((o, o)) * 255).astype(np.uint8))
        total += np.asarray(g.resize((n, n), Image.BICUBIC), dtype=np.float64) / 255 * amp
        norm += amp
        amp *= 0.55
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def warped_noise(n: int, scale: float, seed: int) -> np.ndarray:
    """Turbulent noise: fbm sampled at coordinates pushed around by another fbm (domain warping)."""
    base = fbm(n, seed, (3, 6, 12, 24, 48, 96))
    wx = fbm(n, seed + 1, (3, 6, 12, 24))
    wy = fbm(n, seed + 2, (3, 6, 12, 24))
    yy, xx = np.mgrid[0:n, 0:n]
    sx = np.clip(xx + (wx - 0.5) * scale, 0, n - 1).astype(int)
    sy = np.clip(yy + (wy - 0.5) * scale, 0, n - 1).astype(int)
    return base[sy, sx]


def puffs(n, c, r, count, spread, size_range, seed, squash=1.0):
    """A union of round puffs: (field 0..1, light 0..1); light is brighter on each puff's upper left."""
    rnd = random.Random(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    field = np.zeros((n, n))
    light = np.zeros((n, n))
    for _ in range(count):
        a = rnd.uniform(0, 2 * math.pi)
        dist = r * spread * math.sqrt(rnd.uniform(0.05, 1))
        px_, py_ = c + math.cos(a) * dist, c + math.sin(a) * dist * squash
        pr = r * rnd.uniform(*size_range)
        v = np.clip(1 - np.hypot(xx - px_, yy - py_) / pr, 0, 1)
        lv = np.clip(1 - np.hypot(xx - (px_ - pr * 0.35), yy - (py_ - pr * 0.4)) / (pr * 0.9), 0, 1)
        newer = v > field
        light = np.where(newer, lv, light)
        field = np.maximum(field, v)
    return field, light


def fireball(r: float, seed=5) -> Image.Image:
    """An explosion in layers: dark smoke puffs lit from below, a red-orange fireball, yellow inner
    puffs, a white-hot core with a bloom of light, streaking sparks and a soft shock ring."""
    n = int(r * 5.2)
    c = n / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    d = np.hypot(xx - c, yy - c) / r
    tex = warped_noise(n, r * 0.6, seed)                     # fine texture inside the puffs

    def layer(field, light, dark, mid, bright, edge_px=0.05, outline=None, alpha=255, texture=0.18):
        a_ = smoothstep(0.0, edge_px, field)
        lt = np.clip(light * 1.1 + (tex - 0.5) * texture * 2, 0, 1)
        col = np.where((lt < 0.5)[..., None],
                       np.array(dark) + (np.array(mid) - np.array(dark)) * (lt / 0.5)[..., None],
                       np.array(mid) + (np.array(bright) - np.array(mid)) * ((lt - 0.5) / 0.5)[..., None])
        if outline is not None:
            rim = smoothstep(0.0, edge_px * 0.5, field) - smoothstep(edge_px * 0.5, edge_px * 1.6, field)
            col = col * (1 - rim[..., None]) + np.array(outline) * rim[..., None]
        arr = np.zeros((n, n, 4))
        arr[..., :3] = col
        arr[..., 3] = a_ * alpha
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([c - r * 1.7, c - r * 1.7, c + r * 1.7, c + r * 1.7], fill=(255, 160, 70, 130))
    out = Image.alpha_composite(out, glow.filter(ImageFilter.GaussianBlur(r * 0.45)))
    ring = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rr = r * 1.9
    ImageDraw.Draw(ring).ellipse([c - rr, c - rr, c + rr, c + rr], outline=(255, 240, 210, 80), width=max(3, int(r * 0.05)))
    out = Image.alpha_composite(out, ring.filter(ImageFilter.GaussianBlur(r * 0.04)))

    # smoke, lit orange from the fire below it
    sf, sl = puffs(n, c, r, 18, 1.05, (0.3, 0.5), seed + 1)
    smoke = layer(sf, sl, (40, 34, 38), (86, 78, 82), (150, 136, 130), 0.06, (28, 22, 26), 245)
    sm = np.asarray(smoke).astype(np.float64)
    warm = np.clip(1 - (d - 0.55) / 0.7, 0, 1)[..., None] * 0.6
    sm[..., :3] = sm[..., :3] * (1 - warm) + np.array([230, 110, 40]) * warm
    out = Image.alpha_composite(out, Image.fromarray(np.clip(sm, 0, 255).astype(np.uint8), "RGBA"))

    # sparks: long glowing streaks
    k = 3
    sp = Image.new("RGBA", (n * k, n * k), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sp)
    rnd = random.Random(seed + 2)
    for i in range(18):
        a = 2 * math.pi * i / 18 + rnd.uniform(-0.12, 0.12)
        r0 = r * rnd.uniform(0.9, 1.1)
        r1 = r0 + r * rnd.uniform(0.45, 0.85)
        steps = 10
        for j in range(steps):
            t0, t1 = j / steps, (j + 1) / steps
            ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
            wdt = max(1, int((0.3 + 0.7 * t1) * r * 0.035 * k))
            colr = (255, int(200 + 55 * t1), int(90 + 150 * t1), int(60 + 195 * t1))
            sd.line([((c + math.cos(a) * ra) * k, (c + math.sin(a) * ra) * k),
                     ((c + math.cos(a) * rb) * k, (c + math.sin(a) * rb) * k)], fill=colr, width=wdt)
    sp = sp.resize((n, n), Image.LANCZOS)
    out = Image.alpha_composite(out, sp.filter(ImageFilter.GaussianBlur(r * 0.03)))
    out = Image.alpha_composite(out, sp)

    # fireball: outer red-orange puffs, inner yellow puffs, white-hot core
    of, ol = puffs(n, c, r, 20, 0.62, (0.32, 0.5), seed + 3)
    out = Image.alpha_composite(out, layer(of, ol, (170, 36, 14), (236, 96, 22), (255, 170, 60), 0.05, (110, 24, 10)))
    mf, ml = puffs(n, c, r * 0.72, 14, 0.55, (0.32, 0.5), seed + 4)
    out = Image.alpha_composite(out, layer(mf, ml, (246, 136, 30), (255, 196, 66), (255, 236, 150), 0.06))
    cf, cl = puffs(n, c, r * 0.42, 8, 0.45, (0.4, 0.6), seed + 5)
    out = Image.alpha_composite(out, layer(cf, cl, (255, 226, 130), (255, 246, 200), (255, 255, 248), 0.08, texture=0.08))
    # bloom over the core
    bloom = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(bloom).ellipse([c - r * 0.55, c - r * 0.55, c + r * 0.55, c + r * 0.55], fill=(255, 250, 220, 170))
    return Image.alpha_composite(out, bloom.filter(ImageFilter.GaussianBlur(r * 0.22)))


def light_from(img: Image.Image, lx: float, ly: float, radius: float, strength=0.55) -> Image.Image:
    """Tints an item orange where it faces a light at (lx, ly) (in the item's own pixel coordinates)."""
    arr = np.asarray(img).astype(np.float64)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    f = np.clip(1 - np.hypot(xx - lx, yy - ly) / radius, 0, 1) ** 1.6 * strength
    tint = np.array([255, 150, 60], dtype=np.float64)
    arr[..., :3] = arr[..., :3] * (1 - f[..., None]) + (arr[..., :3] * 0.4 + tint * 0.75) * f[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def smoke_puff(r: float, shade_=1.0) -> Image.Image:
    k = 4
    n = int(r * 3.0 * k)
    c = n / 2
    R = r * k
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lumps = [(0, 0, 1.0), (-0.55, 0.15, 0.7), (0.55, 0.2, 0.72), (0.1, -0.45, 0.68)]
    for (ox, oy, sc) in lumps:                                   # dark outline
        rr = R * sc * 0.62 + k * 5
        d.ellipse([c + ox * R - rr, c + oy * R - rr, c + ox * R + rr, c + oy * R + rr], fill=(46, 50, 62, 255))
    base = tuple(int(v * shade_) for v in (128, 134, 148))
    light = tuple(int(v * shade_) for v in (176, 182, 194))
    for (ox, oy, sc) in lumps:
        rr = R * sc * 0.62
        d.ellipse([c + ox * R - rr, c + oy * R - rr, c + ox * R + rr, c + oy * R + rr], fill=base + (255,))
    for (ox, oy, sc) in lumps:
        rr = R * sc * 0.45
        d.ellipse([c + ox * R - rr - R * 0.08, c + oy * R - rr - R * 0.1, c + ox * R + rr - R * 0.08,
                   c + oy * R + rr - R * 0.1], fill=light + (255,))
    return img.resize((n // k, n // k), Image.LANCZOS)


def debris(w: float, h: float, angle: float, fill) -> Image.Image:
    k = 4
    n = int(max(w, h) * 1.8 * k)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = n / 2
    d.rectangle([c - w * k / 2 - k * 4, c - h * k / 2 - k * 4, c + w * k / 2 + k * 4, c + h * k / 2 + k * 4], fill=(40, 26, 18, 255))
    d.rectangle([c - w * k / 2, c - h * k / 2, c + w * k / 2, c + h * k / 2], fill=fill + (255,))
    img = img.rotate(angle, resample=Image.BICUBIC)
    return img.resize((n // k, n // k), Image.LANCZOS)


def curved_arrow(start, control, end, width, fill=(255, 224, 90), outline=(48, 30, 12)) -> Image.Image:
    """A thick arrow along a quadratic curve with a head at the end."""
    k = 4
    img = Image.new("RGBA", (SIZE * k, SIZE * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def pt(t):
        return ((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t ** 2 * end[0],
                (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t ** 2 * end[1])

    head = width * 2.6
    pts = [pt(i / 60) for i in range(61)]
    # stop the shaft where the head begins
    ex, ey = pts[-1]
    px_, py_ = pts[-4]
    ang = math.atan2(ey - py_, ex - px_)
    shaft_end = (ex - math.cos(ang) * head * 0.8, ey - math.sin(ang) * head * 0.8)
    shaft = [p for p in pts if math.hypot(p[0] - ex, p[1] - ey) > head * 0.8] + [shaft_end]

    def tri(grow):
        hx, hy = ex + math.cos(ang) * grow, ey + math.sin(ang) * grow
        bx, by = ex - math.cos(ang) * (head + grow), ey - math.sin(ang) * (head + grow)
        wv = head * 0.75 + grow
        return [(hx * k, hy * k), (bx * k - math.sin(ang) * wv * k, by * k + math.cos(ang) * wv * k),
                (bx * k + math.sin(ang) * wv * k, by * k - math.cos(ang) * wv * k)]

    o = width * 0.28
    d.line([(x * k, y * k) for x, y in shaft], fill=outline + (255,), width=int((width + o * 2) * k), joint="curve")
    d.polygon(tri(o * 1.6), fill=outline + (255,))
    d.line([(x * k, y * k) for x, y in shaft], fill=fill + (255,), width=int(width * k), joint="curve")
    d.polygon(tri(0), fill=fill + (255,))
    # highlight along the upper side of the shaft
    hl = [(x * k, (y - width * 0.18) * k) for x, y in shaft[:-6]]
    d.line(hl, fill=(255, 248, 200, 255), width=int(width * 0.25 * k), joint="curve")
    return img.resize((SIZE, SIZE), Image.LANCZOS)


# =============================================================================================
# the cartoon wrench for the Weather Physics tornado (drawn in the style of its icon)

def cartoon_wrench(length: float, width: float, angle_deg: float) -> Image.Image:
    """A grey open-end wrench with a dark outline and a white sticker border, drawn 4x and scaled."""
    k = 4
    L, Wd = length * k, width * k
    size = int(L * 1.35)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2

    def shape(grow):
        m = Image.new("L", (size, size), 0)
        d = ImageDraw.Draw(m)
        hl = L * 0.36
        d.rounded_rectangle([c - hl, c - Wd / 2 - grow, c + hl, c + Wd / 2 + grow], radius=Wd / 2 + grow, fill=255)
        for sx in (-1, 1):
            hx = c + sx * L * 0.42
            rr = Wd * 1.25 + grow
            d.ellipse([hx - rr, c - rr, hx + rr, c + rr], fill=255)
        for sx in (-1, 1):                    # open jaws
            hx = c + sx * L * 0.42
            jw = Wd * 0.48 - grow
            if jw > 0:
                d.rectangle([hx + sx * Wd * 0.05 if sx > 0 else hx - Wd * 2, c - jw,
                             hx + Wd * 2 if sx > 0 else hx - sx * Wd * 0.05 * -1, c + jw], fill=0)
        return m

    sticker = shape(k * 9)
    outline = shape(k * 4)
    body = shape(0)
    white = Image.new("RGBA", (size, size), (240, 250, 255, 255))
    dark = Image.new("RGBA", (size, size), (52, 58, 72, 255))
    # steel with a light upper half and a highlight stripe
    steel = Image.new("RGBA", (size, size), (150, 160, 176, 255))
    sd = ImageDraw.Draw(steel)
    sd.rectangle([0, 0, size, c], fill=(186, 196, 212, 255))
    sd.rectangle([0, c - Wd * 0.32, size, c - Wd * 0.18], fill=(236, 242, 250, 255))
    img.paste(white, (0, 0), sticker)
    img.paste(dark, (0, 0), outline)
    img.paste(steel, (0, 0), body)
    img = img.rotate(angle_deg, resample=Image.BICUBIC, expand=False)
    return img.resize((size // k, size // k), Image.LANCZOS)


# =============================================================================================
# the tornado of the Weather Physics icon (sources/weather_physics_icon.png, by Killey, MIT)

def weather_physics_cloud(path):
    """The storm cloud of the Weather Physics icon, without the airship and without its own funnel."""
    src = np.array(Image.open(path).convert("RGBA")).astype(float)
    h, w, _ = src.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - 299.5, yy - 299.5)
    rgb = src[..., :3]
    blue = (rgb[..., 2] - rgb[..., 0] > 85) & (rgb[..., 2] > 200)
    ring = (rgb.min(axis=-1) > 215) & (r > 270)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon([(0, 330), (30, 300), (70, 262), (150, 240), (250, 235), (345, 255), (600, 255),
                               (600, 600), (0, 600)], fill=255)
    below = np.array(m) > 0
    vis = (r < 280) & ~blue & ~ring & ~below
    vis = np.array(Image.fromarray((vis * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
                   .filter(ImageFilter.GaussianBlur(0.7)))
    img = Image.fromarray(src.astype(np.uint8))
    img.putalpha(Image.fromarray(vis))
    return img


def funnel(w=600, h=600):
    """A tornado funnel drawn in the style of the Weather Physics icon: curved grey-blue bands, white
    streaks, a dark blue shade on the right, swirl hooks; it sways and narrows to a point."""
    y0, y1 = 222, 590
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    t = np.clip((yy - y0) / (y1 - y0), 0, 1)
    cx = 318 + 78 * np.sin(t * 2.5) - 30 * t
    hw = 132 * (1 - t) ** 1.25 + 10
    u = (xx - cx) / hw
    inside = (yy >= y0) & (yy <= y1)
    # rings seen from a little above: each band bends down in the middle
    bh = 22 - 9 * t
    v = (yy - y0 + 10 * (1 - np.clip(u * u, 0, 1)) * (1 - 0.6 * t)) / bh
    v = v + 0.18 * np.sin(u * 4.2 + v * 1.7)                    # wavy band edges
    band = np.floor(v).astype(int)
    frac = v - band
    # each ring bulges a little, so the outline is not a smooth cone
    bulge = 1 + 0.07 * np.sin(band * 2.3) + 0.05 * np.sin(frac * math.pi)
    hw = hw * bulge
    u = (xx - cx) / hw
    pal = np.array([(196, 214, 234), (150, 166, 188), (122, 136, 156), (168, 186, 208)], dtype=np.float64)
    col = pal[band % 4] * (1.06 - 0.16 * frac)[..., None]
    # light on the left, shade on the right, a dark blue edge
    col = col * (1.06 - 0.32 * np.clip(u, 0, 1) ** 1.4)[..., None]
    edge_r = np.clip((u - 0.72) / 0.28, 0, 1)[..., None]
    col = col * (1 - edge_r) + np.array([74, 92, 156]) * edge_r
    edge_l = np.clip((-u - 0.86) / 0.14, 0, 1)[..., None]
    col = col * (1 - 0.35 * edge_l)
    # white streaks across some bands, thinning to the right
    streak = (band % 3 == 0) & (np.abs(frac - 0.5) < 0.09) & (u > -0.75) & (u < 0.35 - 0.2 * np.sin(band))
    col = np.where(streak[..., None], np.array([244, 250, 255], dtype=np.float64), col)
    alpha = np.clip((1 - np.abs(u)) * hw / 1.2, 0, 1) * inside
    # bottom tip
    alpha *= np.clip((y1 - yy) / 4, 0, 1)
    arr = np.zeros((h, w, 4))
    arr[..., :3] = col
    arr[..., 3] = alpha * 255
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    # blue glow outside the right edge, as in the original
    glow = np.zeros((h, w, 4))
    g = np.clip(1 - (u - 1) / 0.28, 0, 1) * (u > 0.95) * inside
    glow[..., :3] = np.array([66, 84, 140])
    glow[..., 3] = g * 200
    out = Image.alpha_composite(Image.fromarray(glow.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(2)), img)
    # swirl hooks off the right side
    k = 4
    hooks = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hooks)
    for yy_h in (290, 360, 430, 500):
        tt = (yy_h - y0) / (y1 - y0)
        ccx = 318 + 78 * math.sin(tt * 2.5) - 30 * tt
        hhw = 132 * (1 - tt) ** 1.25 + 10
        x = ccx + hhw * 0.95
        rr = 8 + 10 * (1 - tt)
        hd.arc([(x - rr * 0.2) * k, (yy_h - rr) * k, (x + rr * 1.8) * k, (yy_h + rr) * k], 200, 450,
               fill=(92, 100, 114, 255), width=5 * k)
    out = Image.alpha_composite(out, hooks.resize((w, h), Image.LANCZOS))
    return out


def tornado_from_icon(path):
    """The Weather Physics tornado: its cloud from the original icon, over a funnel drawn in its style
    (the airship covered most of the original funnel)."""
    cloud = weather_physics_cloud(path)
    out = funnel(cloud.width, cloud.height)
    return Image.alpha_composite(out, cloud)


# =============================================================================================
# icons

def icon_logistics():
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    at(layer, soft_shadow(item("smart_frogport", height=660)), SIZE / 2 + 6, SIZE / 2 + 30)
    return layer, [], []


def icon_parts():
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    cannon = item("autocannon", width=820)
    at(layer, soft_shadow(cannon), SIZE * 0.53, SIZE * 0.62)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    wrench = item("create_wrench", height=470)
    at(over, soft_shadow(wrench, blur=10), SIZE * 0.30, SIZE * 0.33)
    arrow = curved_arrow((SIZE * 0.44, SIZE * 0.20), (SIZE * 0.68, SIZE * 0.16), (SIZE * 0.70, SIZE * 0.42), 32)
    return layer, [], [arrow, over]


def icon_interception():
    """The rocket of CBC Enchanced Shells bursting apart in the middle."""
    tilt = -38                                       # nose up and to the right
    top = item("rocket_top", height=300, angle=tilt - 9)
    bottom = item("rocket_bottom", height=300, angle=tilt + 8)
    # orange light from the blast on the ends that face it
    top = light_from(top, 0, top.height, top.height * 0.9)
    bottom = light_from(bottom, bottom.width, 0, bottom.height * 0.9)
    ax, ay = math.cos(math.radians(-90 - tilt)), math.sin(math.radians(-90 - tilt))   # along the rocket, up
    cx, cy = SIZE * 0.5, SIZE * 0.5
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    at(layer, soft_shadow(bottom), cx - ax * 225, cy - ay * 225)
    at(layer, soft_shadow(top), cx + ax * 225, cy + ay * 225)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for (x, y, w, h, a, col) in ((0.29, 0.31, 34, 18, 30, (70, 72, 80)), (0.74, 0.72, 30, 14, -40, (200, 60, 30)),
                                 (0.69, 0.22, 26, 12, 70, (214, 176, 40)), (0.21, 0.60, 24, 12, -15, (70, 72, 80)),
                                 (0.82, 0.47, 20, 10, 10, (60, 62, 70)), (0.43, 0.83, 22, 10, 50, (214, 176, 40))):
        at(over, debris(w, h, a, col), SIZE * x, SIZE * y)
    at(over, fireball(165), cx, cy)
    return layer, [], [over]


def icon_weather():
    tornado_img = tornado_from_icon(os.path.join(HERE, "sources", "weather_physics_icon.png"))
    scale = (118.0 / 256 * SIZE) / 285.0
    t = tornado_img.resize((int(600 * scale), int(600 * scale)), Image.LANCZOS)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.alpha_composite(t, (int(SIZE / 2 - t.width / 2), int(SIZE / 2 - t.height / 2)))
    wrench = cartoon_wrench(420, 54, 40)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    over.alpha_composite(wrench, (int(SIZE * 0.38 - wrench.width / 2), int(SIZE * 0.63 - wrench.height / 2)))
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)), [layer], [over]


ICONS = {
    "create-smart-logistics": icon_logistics,
    "cbc-parts-assembly": icon_parts,
    "cbc-interception": icon_interception,
    "weather-physics-sable-fix": icon_weather,
}


def draw(mod: str) -> Image.Image:
    item_layer, behind, over = ICONS[mod]()
    img = badge()
    mask = disc_mask()

    def clipped(layer):
        a = Image.composite(layer.getchannel("A"), Image.new("L", layer.size, 0), mask)
        layer = layer.copy()
        layer.putalpha(a)
        return layer

    for layer in behind:
        img = Image.alpha_composite(img, clipped(layer))
    img = Image.alpha_composite(img, item_layer)
    for layer in over:
        img = Image.alpha_composite(img, clipped(layer))
    return img


def main(mods) -> None:
    for mod in mods or ICONS:
        img = draw(mod)
        img.save(os.path.join(HERE, f"{mod}.png"))
        res = os.path.join(ROOT, mod, "src", "main", "resources")
        os.makedirs(res, exist_ok=True)
        img.resize((512, 512), Image.LANCZOS).save(os.path.join(res, "icon.png"))
        print("drawn", mod, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
