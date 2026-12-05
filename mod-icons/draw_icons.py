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

def star(d, cx, cy, r_out, r_in, n, rot, fill):
    pts = []
    for k in range(n * 2):
        a = rot + math.pi * k / n
        rr = r_out if k % 2 == 0 else r_in
        jitter_ = 1 + 0.14 * math.sin(k * 2.3 + rot * 5)
        pts.append((cx + math.cos(a) * rr * jitter_, cy + math.sin(a) * rr * jitter_))
    d.polygon(pts, fill=fill)


def explosion(r: float) -> Image.Image:
    """A cartoon explosion: glow, orange, yellow and white bursts with a dark outline."""
    k = 4
    n = int(r * 3.6 * k)
    c = n / 2
    R = r * k
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([c - R * 1.15, c - R * 1.15, c + R * 1.15, c + R * 1.15], fill=(255, 150, 40, 150))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(R * 0.25)))
    d = ImageDraw.Draw(img)
    star(d, c, c, R * 1.04, R * 0.62, 11, 0.1, (60, 24, 10, 255))          # outline
    star(d, c, c, R * 0.98, R * 0.58, 11, 0.1, (232, 76, 32, 255))
    star(d, c, c, R * 0.78, R * 0.46, 11, 0.38, (255, 150, 40, 255))
    star(d, c, c, R * 0.56, R * 0.34, 9, 0.15, (255, 220, 90, 255))
    core = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(core).ellipse([c - R * 0.3, c - R * 0.3, c + R * 0.3, c + R * 0.3], fill=(255, 255, 230, 255))
    img = Image.alpha_composite(img, core.filter(ImageFilter.GaussianBlur(R * 0.05)))
    return img.resize((n // k, n // k), Image.LANCZOS)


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
    behind = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for (x, y, r, sh) in ((0.64, 0.24, 95, 1.0), (0.80, 0.42, 80, 0.92), (0.47, 0.30, 70, 0.95), (0.70, 0.56, 60, 0.85)):
        at(behind, smoke_puff(r, sh), SIZE * x, SIZE * y)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    missile = item("heavy_missile", width=700, flip=True, angle=33)
    at(layer, soft_shadow(missile), SIZE * 0.47, SIZE * 0.57)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for (x, y, w, h, a, col) in ((0.84, 0.25, 46, 22, 30, (170, 30, 30)), (0.86, 0.48, 38, 18, -40, (80, 84, 92)),
                                 (0.55, 0.16, 34, 16, 70, (200, 120, 60)), (0.48, 0.42, 30, 14, -15, (170, 30, 30)),
                                 (0.92, 0.36, 26, 12, 10, (60, 62, 70))):
        at(over, debris(w, h, a, col), SIZE * x, SIZE * y)
    at(over, explosion(190), SIZE * 0.69, SIZE * 0.36)
    return layer, [behind], [over]


def icon_weather():
    tornado_img = Image.open(os.path.join(HERE, "sources", "weather_physics_tornado.png")).convert("RGBA")
    scale = (118.0 / 256 * SIZE) / 285.0
    t = tornado_img.resize((int(600 * scale), int(600 * scale)), Image.LANCZOS)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.alpha_composite(t, (int(SIZE / 2 - t.width / 2), int(SIZE / 2 - t.height / 2)))
    wrench = cartoon_wrench(560, 64, 38)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    over.alpha_composite(wrench, (int(SIZE * 0.40 - wrench.width / 2), int(SIZE * 0.58 - wrench.height / 2)))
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
