#!/usr/bin/env python3
"""Draws the icons of the mods: a round blue badge (white ring, soft glowing grid, transparent corners)
with a pixel-art item of the mod in Minecraft's isometric inventory view.

The items are voxel models: every voxel shows its top, left and right faces, shaded like Minecraft
shades blocks in the inventory (top 100%, left 80%, right 60%), with a dark outline around the whole
item. All textures are drawn here, pixel by pixel.

Usage: python3 mod-icons/draw_icons.py [mod ...]   (needs numpy and Pillow, a few seconds per icon)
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
# voxel models

TOP, LEFT, RIGHT = "top", "left", "right"          # +y, +z, +x
SHADE = {TOP: 1.0, LEFT: 0.8, RIGHT: 0.6}


class Model:
    def __init__(self):
        self.v = {}          # (x, y, z) -> {face: rgb} or rgb

    def set(self, x, y, z, col, faces=None):
        if faces is None:
            self.v[(x, y, z)] = {TOP: col, LEFT: col, RIGHT: col}
        else:
            d = self.v.setdefault((x, y, z), {TOP: col, LEFT: col, RIGHT: col})
            for f in faces:
                d[f] = col

    def paint(self, x, y, z, face, col):
        if (x, y, z) in self.v:
            self.v[(x, y, z)][face] = col


def iso(x, y, z, s, ox, oy):
    c = s * math.cos(math.radians(30))
    return ox + (x - z) * c, oy + (x + z) * s * 0.5 - y * s


def render(model: Model, s: float, centre=(SIZE / 2, SIZE / 2), outline=(28, 16, 8)) -> Image.Image:
    """Isometric render of the model, centred on its bounding box, with a dark outline."""
    xs = [k[0] for k in model.v]
    ys = [k[1] for k in model.v]
    zs = [k[2] for k in model.v]
    # centre of the projected bounding box
    pts = [iso(x, y, z, s, 0, 0) for x in (min(xs), max(xs) + 1) for y in (min(ys), max(ys) + 1)
           for z in (min(zs), max(zs) + 1)]
    px = [p[0] for p in pts]
    py = [p[1] for p in pts]
    ox = centre[0] - (min(px) + max(px)) / 2
    oy = centre[1] - (min(py) + max(py)) / 2

    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    occupied = set(model.v)
    for (x, y, z) in sorted(model.v, key=lambda k: (k[0] + k[1] + k[2], k[1])):
        faces = model.v[(x, y, z)]
        if (x, y + 1, z) not in occupied:
            quad = [iso(x, y + 1, z, s, ox, oy), iso(x + 1, y + 1, z, s, ox, oy),
                    iso(x + 1, y + 1, z + 1, s, ox, oy), iso(x, y + 1, z + 1, s, ox, oy)]
            d.polygon(quad, fill=shade(faces[TOP], TOP))
        if (x, y, z + 1) not in occupied:
            quad = [iso(x, y, z + 1, s, ox, oy), iso(x + 1, y, z + 1, s, ox, oy),
                    iso(x + 1, y + 1, z + 1, s, ox, oy), iso(x, y + 1, z + 1, s, ox, oy)]
            d.polygon(quad, fill=shade(faces[LEFT], LEFT))
        if (x + 1, y, z) not in occupied:
            quad = [iso(x + 1, y, z, s, ox, oy), iso(x + 1, y, z + 1, s, ox, oy),
                    iso(x + 1, y + 1, z + 1, s, ox, oy), iso(x + 1, y + 1, z, s, ox, oy)]
            d.polygon(quad, fill=shade(faces[RIGHT], RIGHT))
    # outline: the silhouette grown by a third of a pixel, in a dark colour, behind the item
    a = img.getchannel("A")
    grow = int(round(s * 0.22)) * 2 + 1
    ring = a.filter(ImageFilter.MaxFilter(grow))
    out = Image.new("RGBA", img.size, outline + (0,))
    out.putalpha(ring)
    return Image.alpha_composite(out, img)


def shade(col, face):
    f = SHADE[face]
    return tuple(max(0, min(255, int(v * f))) for v in col) + (255,)


def jitter(col, rnd, amount=7):
    j = rnd.randint(-amount, amount)
    return tuple(max(0, min(255, v + j)) for v in col)


# =============================================================================================
# textures for blocks: a 16x16 picture per face, drawn from a few colours

def face_canvas(fill):
    return [[fill] * 16 for _ in range(16)]


def frame(tex, light, dark, inner=None):
    """Bevelled 1-2 px frame: light top/left, dark bottom/right."""
    for i in range(16):
        tex[0][i] = dark
        tex[15][i] = dark
        tex[i][0] = dark
        tex[i][15] = dark
    for i in range(1, 15):
        tex[1][i] = light
        tex[i][1] = light
        tex[14][i] = inner or dark
        tex[i][14] = inner or dark


def block(model: Model, tex_top, tex_left, tex_right, size=16, at=(0, 0, 0), noise=6, seed=1):
    """A cube whose top/left/right faces show the given 16x16 textures (rows top to bottom)."""
    rnd = random.Random(seed)
    x0, y0, z0 = at
    n = size
    for x in range(n):
        for y in range(n):
            for z in range(n):
                if 0 < x < n - 1 and 0 < y < n - 1 and 0 < z < n - 1:
                    continue
                model.set(x0 + x, y0 + y, z0 + z, (60, 60, 60))
    def lit(col, u, v):
        """u, v: 0..1 across the face from its top left corner."""
        f = 1.08 - 0.16 * (u + v) / 2
        return tuple(max(0, min(255, int(c * f))) for c in col)

    for x in range(n):
        for z in range(n):
            # top: row = z (back to front), column = x
            model.paint(x0 + x, y0 + n - 1, z0 + z, TOP, jitter(lit(tex_top[z][x], x / n, z / n), rnd, noise))
    for x in range(n):
        for y in range(n):
            # left (+z) face: column = x, row = top..bottom
            model.paint(x0 + x, y0 + y, z0 + n - 1, LEFT,
                        jitter(lit(tex_left[n - 1 - y][x], x / n, (n - 1 - y) / n), rnd, noise))
    for z in range(n):
        for y in range(n):
            # right (+x) face: column = z reversed (front edge on the left), row = top..bottom
            model.paint(x0 + n - 1, y0 + y, z0 + z, RIGHT,
                        jitter(lit(tex_right[n - 1 - y][n - 1 - z], (n - 1 - z) / n, (n - 1 - y) / n), rnd, noise))


def box(model: Model, dims, at, tex_top, tex_left, tex_right, noise=5, seed=1):
    """A cuboid nx x ny x nz with textures: top [z][x], left (+z) [row][x], right (+x) [row][z from the
    front edge]; rows go from the top down."""
    rnd = random.Random(seed)
    nx, ny, nz = dims
    x0, y0, z0 = at
    for x in range(nx):
        for y in range(ny):
            for z in range(nz):
                if 0 < x < nx - 1 and 0 < y < ny - 1 and 0 < z < nz - 1:
                    continue
                model.set(x0 + x, y0 + y, z0 + z, (60, 60, 60))

    def lit(col, u, v):
        f = 1.08 - 0.16 * (u + v) / 2
        return tuple(max(0, min(255, int(c * f))) for c in col)

    for x in range(nx):
        for z in range(nz):
            model.paint(x0 + x, y0 + ny - 1, z0 + z, TOP, jitter(lit(tex_top[z][x], x / nx, z / nz), rnd, noise))
    for x in range(nx):
        for y in range(ny):
            r = ny - 1 - y
            model.paint(x0 + x, y0 + y, z0 + nz - 1, LEFT, jitter(lit(tex_left[r][x], x / nx, r / ny), rnd, noise))
    for z in range(nz):
        for y in range(ny):
            r, cidx = ny - 1 - y, nz - 1 - z
            model.paint(x0 + nx - 1, y0 + y, z0 + z, RIGHT, jitter(lit(tex_right[r][cidx], cidx / nz, r / ny), rnd, noise))


def tex(w, h, fill):
    return [[fill] * w for _ in range(h)]


# =============================================================================================
# palettes

BRASS_L = (252, 214, 120)
BRASS = (226, 172, 74)
BRASS_D = (168, 112, 40)
BRASS_DD = (110, 66, 22)
STEEL_L = (196, 202, 212)
STEEL = (150, 157, 170)
STEEL_D = (100, 106, 118)
STEEL_DD = (60, 64, 74)
CARD = (196, 146, 88)
CARD_D = (150, 104, 58)
TAPE = (232, 200, 120)
DARK = (26, 24, 28)


# =============================================================================================
# items

def smart_packager() -> Model:
    """The Smart Packager: a brass casing with a package behind its window."""
    m = Model()
    top = face_canvas(BRASS)
    frame(top, BRASS_L, BRASS_D)
    for r in range(4, 12):               # hatch with the package inside
        for col in range(4, 12):
            top[r][col] = DARK
    for r in range(5, 11):
        for col in range(5, 11):
            top[r][col] = CARD
    for r in range(5, 11):
        top[r][7] = TAPE
        top[r][8] = TAPE
    for col in range(4, 12):
        top[3][col] = BRASS_D
        top[12][col] = BRASS_L

    left = face_canvas(BRASS)
    frame(left, BRASS_L, BRASS_D)
    for r in (4, 6, 8, 10, 12):          # vents
        for col in range(3, 13):
            left[r][col] = BRASS_DD
    for (r, col) in ((2, 2), (2, 13), (13, 2), (13, 13)):
        left[r][col] = BRASS_L

    right = face_canvas(BRASS)
    frame(right, BRASS_L, BRASS_D)
    for r in range(3, 11):               # window
        for col in range(3, 13):
            right[r][col] = DARK
    for r in range(5, 10):               # the package inside
        for col in range(5, 11):
            right[r][col] = CARD if r > 5 else (220, 170, 110)
    for r in range(5, 10):
        right[r][7] = TAPE
        right[r][8] = TAPE
    for r in range(7, 9):                # address label
        for col in range(9, 11):
            right[r][col] = (240, 236, 222)
    for col, colr in ((4, (90, 210, 90)), (6, (240, 200, 60)), (8, (220, 70, 60))):
        right[12][col] = colr            # status lights
    for col in (10, 11, 12):
        right[12][col] = (150, 160, 190)
    block(m, top, left, right, seed=3)
    return m


def cannon_part() -> Model:
    """A steel cannon part with its bore, and a medium cannon cartridge leaning on it."""
    m = Model()
    top = face_canvas(STEEL)
    frame(top, STEEL_L, STEEL_D)
    for r in range(3, 13):               # a raised plate with a brass bolt
        for col in range(3, 13):
            top[r][col] = STEEL_L if r == 3 or col == 3 else (STEEL_D if r == 12 or col == 12 else STEEL)
    for r in (7, 8):
        for col in (7, 8):
            top[r][col] = BRASS
    for (r, col) in ((4, 4), (4, 11), (11, 4), (11, 11)):
        top[r][col] = BRASS_L
    cx = cy = 7.5

    left = face_canvas(STEEL)
    frame(left, STEEL_L, STEEL_D)
    for r in (6, 7, 8, 9):               # brass band
        for col in range(1, 15):
            left[r][col] = BRASS if r in (7, 8) else BRASS_D
    for (r, col) in ((3, 3), (3, 12), (12, 3), (12, 12)):
        left[r][col] = BRASS_L

    right = face_canvas(STEEL)
    frame(right, STEEL_L, STEEL_D)
    for r in range(16):                  # the bore
        for col in range(16):
            dd = math.hypot(col - cx, r - cy)
            if dd < 6.3:
                right[r][col] = BRASS_D if dd > 5.2 else (STEEL_DD if dd > 4.2 else DARK)
            if 3.0 < dd < 4.2 and col + r < 15:
                right[r][col] = (40, 40, 46)
    block(m, top, left, right, seed=5)

    # medium cannon cartridge standing at the front left: brass case, olive HE round, brass fuze
    case_side = tex(6, 11, BRASS)
    for r in range(11):
        case_side[r][0] = BRASS_L
        case_side[r][5] = BRASS_D
    for col in range(6):
        case_side[0][col] = BRASS_L
        case_side[9][col] = BRASS_D
        case_side[10][col] = BRASS_DD
    case_top = tex(6, 6, BRASS_D)
    box(m, (6, 11, 6), (-9, 0, 11), case_top, case_side, case_side, seed=8)
    olive, olive_d = (122, 136, 78), (92, 104, 58)
    rs = tex(4, 7, olive)
    for r in range(7):
        rs[r][0] = (150, 166, 98)
        rs[r][3] = olive_d
    for col in range(4):
        rs[5][col] = (206, 116, 58)       # copper driving band
        rs[0][col] = (160, 172, 104)
    rt = tex(4, 4, (150, 166, 98))
    box(m, (4, 7, 4), (-8, 11, 12), rt, rs, rs, seed=9)
    fs = tex(2, 2, BRASS_L)
    box(m, (2, 2, 2), (-7, 18, 13), fs, fs, fs, seed=10)
    return m


def shell() -> Model:
    """A big cannon HE shell as a block, standing on its base, like Create Big Cannons shows it."""
    m = Model()
    red, red_l, red_d = (196, 52, 42), (232, 86, 70), (140, 30, 26)
    side = tex(10, 16, red)
    for r in range(16):
        side[r][0] = red_l
        side[r][1] = red_l if r > 4 else side[r][1]
        side[r][9] = red_d
    for r in range(0, 4):                # nose and fuze
        for col in range(10):
            side[r][col] = STEEL_L if col < 2 else (STEEL if col < 8 else STEEL_D)
    for col in range(10):
        side[4][col] = STEEL_DD          # seam
        side[11][col] = (226, 136, 70) if col < 2 else (206, 116, 58)   # copper band
        side[12][col] = (150, 80, 40)
        side[14][col] = STEEL_D
        side[15][col] = STEEL_DD         # base
    for (r, col) in ((7, 3), (7, 6), (9, 4)):
        side[r][col] = (255, 214, 90)    # stencil marks
    top = tex(10, 10, STEEL)
    for z in range(10):
        for x in range(10):
            dd = math.hypot(x - 4.5, z - 4.5)
            if dd < 2.2:
                top[z][x] = BRASS if dd > 1.0 else BRASS_L
            elif x in (0, 9) or z in (0, 9):
                top[z][x] = STEEL_D
    box(m, (10, 16, 10), (0, 0, 0), top, side, side, seed=12)
    return m


def tornado() -> Model:
    """A voxel tornado of swirling bands with flying debris."""
    m = Model()
    rnd = random.Random(13)
    H = 30
    for y in range(H):
        t = y / (H - 1)
        rad = 1.6 + 9.2 * t ** 1.35
        sway = 2.2 * math.sin(t * 3.3 + 0.4)
        band = (y // 2) % 3
        base = [(232, 238, 246), (200, 210, 224), (170, 182, 200)][band]
        for x in range(-13, 14):
            for z in range(-13, 14):
                rr = math.hypot(x - sway, z)
                if rad - 2.6 < rr <= rad:
                    ang = math.atan2(z, x - sway)
                    swirl = math.sin(ang * 2 + y * 0.55)
                    col = tuple(int(v * (0.92 + 0.08 * swirl)) for v in base)
                    m.set(x, y, z, jitter(col, rnd, 4))
    # debris
    for (x, y, z, col) in ((-11, 8, 6, (120, 86, 52)), (12, 15, -4, (110, 140, 60)), (9, 4, 9, (120, 86, 52)),
                           (-9, 20, -8, (90, 90, 96)), (13, 24, 5, (120, 86, 52))):
        m.set(x, y, z, col)
        m.set(x + 1, y, z, col)
        m.set(x, y + 1, z, tuple(int(v * 1.1) for v in col))
    return m


# =============================================================================================
# 2D pixel effects (drawn on the same pixel grid as the items)

def pixel_burst(px: float, size=22) -> Image.Image:
    """A pixel-art explosion, size x size art pixels, each px screen pixels."""
    art = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = (size - 1) / 2
    rnd = random.Random(17)
    spikes = 9
    for y in range(size):
        for x in range(size):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            reach = c * (0.62 + 0.38 * max(0.0, math.cos(a * spikes)) ** 3) * (0.9 + 0.1 * rnd.random())
            if r > reach:
                continue
            f = r / reach
            if f < 0.28:
                col = (255, 255, 236)
            elif f < 0.5:
                col = (255, 236, 130)
            elif f < 0.75:
                col = (255, 176, 52)
            else:
                col = (232, 92, 36)
            art.putpixel((x, y), col + (255,))
    return art.resize((int(size * px), int(size * px)), Image.NEAREST)


# =============================================================================================
# icons

def icon_logistics():
    return render(smart_packager(), s=20.0, centre=(SIZE / 2, SIZE / 2 + 8)), [], []


def icon_parts():
    return render(cannon_part(), s=19.0, centre=(SIZE / 2 + 10, SIZE / 2 + 6)), [], []


def icon_interception():
    s = 21.0
    item = render(shell(), s=s, centre=(SIZE / 2 - 60, SIZE / 2 + 80))
    step = int(s)
    # tracer of an autocannon round flying in from the upper right, brightest at its head
    tracer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(tracer)
    hx, hy = int(SIZE * 0.60), int(SIZE * 0.36)
    for i in range(11):
        x = hx + i * step
        y = hy - (i * step) // 2
        f = 1 - i / 11
        col = (255, int(150 + 90 * f), int(40 + 120 * f), int(110 + 145 * f))
        d.rectangle([x, y, x + step - 1, y + 2 * step - 1], fill=col)
    # the burst where the round meets the shell's nose, in front of the shell
    burst = pixel_burst(s, 20)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    bx, by = int(SIZE * 0.55), int(SIZE * 0.385)
    over.paste(burst, (bx - burst.width // 2, by - burst.height // 2), burst)
    return item, [tracer], [over]


def icon_weather():
    return render(tornado(), s=18.0, centre=(SIZE / 2, SIZE / 2 + 4), outline=(40, 44, 56)), [], []


ICONS = {
    "create-smart-logistics": icon_logistics,
    "cbc-parts-assembly": icon_parts,
    "cbc-interception": icon_interception,
    "weather-physics-sable-fix": icon_weather,
}


def draw(mod: str) -> Image.Image:
    item, behind, over = ICONS[mod]()
    img = badge()
    mask = disc_mask()

    def clipped(layer):
        a = Image.composite(layer.getchannel("A"), Image.new("L", layer.size, 0), mask)
        layer = layer.copy()
        layer.putalpha(a)
        return layer

    for layer in behind:
        img = Image.alpha_composite(img, clipped(layer))
    img = Image.alpha_composite(img, item)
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
