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
    h, w = len(tex), len(tex[0])
    for i in range(w):
        tex[0][i] = dark
        tex[h - 1][i] = dark
    for i in range(h):
        tex[i][0] = dark
        tex[i][w - 1] = dark
    for i in range(1, w - 1):
        tex[1][i] = light
        tex[h - 2][i] = inner or dark
    for i in range(1, h - 1):
        tex[i][1] = light
        tex[i][w - 2] = inner or dark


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

def voxel_shape(m: Model, test, colour, box_, rnd, noise=4):
    """Fills the voxels inside box_ ((x0, x1), (y0, y1), (z0, z1), ends excluded) for which
    test(x, y, z) is true; colour(x, y, z) gives their colour."""
    (x0, x1), (y0, y1), (z0, z1) = box_
    for x in range(x0, x1):
        for y in range(y0, y1):
            for z in range(z0, z1):
                if test(x, y, z):
                    m.set(x, y, z, jitter(colour(x, y, z), rnd, noise))


def smart_frogport() -> Model:
    """The Smart Frogport: a brass frog on its port, holding a package on its tongue."""
    m = Model()
    rnd = random.Random(21)
    # the port: a brass box with a dark slot and rivets
    top = tex(16, 16, BRASS)
    frame(top, BRASS_L, BRASS_D)
    side = tex(16, 6, BRASS)
    for col in range(16):
        side[0][col] = BRASS_L
        side[5][col] = BRASS_DD
    for col in range(3, 13):
        side[2][col] = BRASS_DD
        side[3][col] = DARK
    for col in (1, 14):
        side[2][col] = BRASS_L
    box(m, (16, 6, 16), (0, 0, 0), top, side, side, seed=22)

    # the frog: a rounded body, lighter belly in front, darker spots on the back
    fx0, fx1, fz0, fz1, fy0, fy1 = 2, 14, 1, 13, 6, 13

    def body(x, y, z):
        cx, cz = (fx0 + fx1 - 1) / 2, (fz0 + fz1 - 1) / 2
        ex = abs(x - cx) / ((fx1 - fx0) / 2)
        ez = abs(z - cz) / ((fz1 - fz0) / 2)
        ey = (y - fy0) / (fy1 - fy0)
        return ex ** 3 + ez ** 3 + max(0.0, ey) ** 4 * 0.9 < 1.05

    def body_col(x, y, z):
        if z >= fz1 - 2 and y < fy0 + 4:
            return (250, 222, 140)                     # belly / chin
        if (x * 7 + z * 3 + y) % 11 == 0 and z < fz1 - 3:
            return BRASS_D                             # spots
        return (236, 186, 82)

    voxel_shape(m, body, body_col, ((fx0, fx1), (fy0, fy1), (fz0, fz1)), rnd)
    # eyes: two bulges on top at the front, white with black pupils looking forward
    for ex in (3, 9):
        for x in range(ex, ex + 4):
            for y in range(12, 15):
                for z in range(fz1 - 5, fz1 - 1):
                    if (x in (ex, ex + 3) and y == 14) or (z in (fz1 - 5, fz1 - 2) and y == 14 and x in (ex, ex + 3)):
                        continue
                    m.set(x, y, z, (236, 186, 82))
        for x in range(ex + 1, ex + 3):
            for y in range(12, 15):
                m.paint(x, y, fz1 - 2, LEFT, (246, 246, 240))
        m.paint(ex + 1, 13, fz1 - 2, LEFT, (20, 20, 24))
        m.paint(ex + 2, 13, fz1 - 2, LEFT, (20, 20, 24))
        m.paint(ex + 2, 12, fz1 - 2, LEFT, (20, 20, 24))
        m.paint(ex + 1, 14, fz1 - 2, LEFT, (255, 255, 255))
    # mouth across the front
    for x in range(fx0 + 1, fx1 - 1):
        m.paint(x, 9, fz1 - 1, LEFT, (90, 40, 30))
    m.paint(fx0 + 1, 10, fz1 - 1, LEFT, (90, 40, 30))
    m.paint(fx1 - 2, 10, fz1 - 1, LEFT, (90, 40, 30))
    # tongue out of the mouth, holding a package
    for z in range(fz1, fz1 + 5):
        for x in (7, 8):
            m.set(x, 9, z, (226, 96, 110))
    ptop = tex(5, 5, (226, 178, 118))
    for i in range(5):
        ptop[i][2] = TAPE
    pside = tex(5, 5, CARD)
    for i in range(5):
        pside[i][2] = TAPE
        pside[4][i] = CARD_D
    box(m, (5, 5, 5), (5, 7, fz1 + 5), ptop, pside, pside, seed=23)
    return m


def autocannon() -> Model:
    """A Create Big Cannons autocannon lying along +x (muzzle towards the viewer, lower right):
    breech with a crank, recoil spring, barrel and muzzle brake."""
    m = Model()
    rnd = random.Random(31)
    # breech
    bt = tex(8, 8, STEEL)
    frame(bt, STEEL_L, STEEL_D)
    bt[3][3] = bt[3][4] = bt[4][3] = bt[4][4] = BRASS
    bs = tex(8, 8, STEEL)
    for i in range(8):
        bs[0][i] = STEEL_L
        bs[7][i] = STEEL_DD
        bs[i][0] = STEEL_L
        bs[i][7] = STEEL_D
    for col in range(2, 6):
        bs[3][col] = STEEL_DD
        bs[4][col] = DARK
    bs[1][1] = bs[1][6] = bs[6][1] = bs[6][6] = BRASS_L
    box(m, (8, 8, 8), (0, 0, 0), bt, bs, bs, seed=32)
    # crank on the breech's side (+z)
    for y in range(3, 6):
        m.set(3, y, 8, STEEL_D)
    for x in range(3, 6):
        m.set(x, 6, 8, BRASS)
    m.set(5, 6, 9, (120, 70, 40))
    m.set(5, 7, 9, (120, 70, 40))
    # recoil spring: rings of light and dark steel
    for x in range(8, 13):
        col = STEEL_L if x % 2 == 0 else STEEL_DD
        for y in range(2, 7):
            for z in range(2, 7):
                if (y in (2, 6)) and (z in (2, 6)):
                    continue
                m.set(x, y, z, jitter(col, rnd, 3))
    # barrel
    for x in range(13, 28):
        for y in range(3, 6):
            for z in range(3, 6):
                col = STEEL if y < 5 else STEEL_L
                if x % 6 == 0:
                    col = BRASS_D
                m.set(x, y, z, jitter(col, rnd, 3))
    # muzzle brake with slots
    for x in range(28, 32):
        for y in range(2, 7):
            for z in range(2, 7):
                if (y in (2, 6)) and (z in (2, 6)):
                    continue
                col = DARK if (x == 29 and (y == 4 or z == 4)) else STEEL_D
                if x == 31 and 3 <= y <= 5 and 3 <= z <= 5:
                    col = DARK
                m.set(x, y, z, jitter(col, rnd, 3))
    m.paint(31, 4, 4, RIGHT, (10, 10, 12))
    return m


def rocket() -> Model:
    """A rocket bursting apart in flight: white body with red stripes and fins, its nose blown off."""
    m = Model()
    rnd = random.Random(41)
    R = 4.4
    white, white_d = (236, 238, 242), (196, 200, 210)
    red, red_d = (214, 48, 40), (160, 30, 26)

    def body(x, y, z):
        return math.hypot(x, z) <= R and y < top_of(x, z)

    def top_of(x, z):
        return 17 + ((x * 5 + z * 3) % 4) - (2 if (x + z) % 3 == 0 else 0)   # torn, jagged top

    def body_col(x, y, z):
        if y < 1:
            return (70, 70, 78)
        if 3 <= y <= 4 or 12 <= y <= 13:
            return red if x <= 0 else red_d
        if y >= top_of(x, z) - 1:
            return (60, 52, 50)                         # scorched edge
        return white if x + z <= 1 else white_d

    voxel_shape(m, body, body_col, ((-5, 6), (0, 24), (-5, 6)), rnd, 3)
    # fins
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(5, 8):
            for y in range(0, 7 - (k - 5) * 2):
                m.set(dx * k, y, dz * k, jitter(red if dx + dz > 0 else red_d, rnd, 3))
    # nozzle
    for x in range(-3, 4):
        for z in range(-3, 4):
            if abs(x) + abs(z) < 5:
                m.set(x, -1, z, (50, 50, 56))
    # fragments flying off the torn top
    for (x, y, z, col) in ((6, 23, -3, white), (-7, 22, 2, red), (4, 26, 4, white_d), (-3, 27, -5, white),
                           (8, 19, 3, red_d), (-6, 25, -6, (60, 52, 50)), (2, 29, 1, white)):
        m.set(x, y, z, col)
        m.set(x + 1, y, z, col)
    return m


# =============================================================================================
# 2D pixel art drawn on the same pixel grid as the items

def pixel_sprite(rows, palette, px):
    """rows: strings, one character per pixel ('.' = empty); palette: char -> rgb."""
    h, w = len(rows), max(len(r) for r in rows)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), palette[ch] + (255,))
    return img.resize((int(w * px), int(h * px)), Image.NEAREST)


def outlined(sprite: Image.Image, px: float, colour=(28, 16, 8)) -> Image.Image:
    grow = int(round(px * 0.22)) * 2 + 1
    a = sprite.getchannel("A").filter(ImageFilter.MaxFilter(grow))
    out = Image.new("RGBA", sprite.size, colour + (0,))
    out.putalpha(a)
    return Image.alpha_composite(out, sprite)


def pixel_burst(px: float, size=22, seed=17) -> Image.Image:
    """A pixel-art explosion, size x size art pixels, each px screen pixels."""
    art = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = (size - 1) / 2
    rnd = random.Random(seed)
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


def pixel_smoke(px: float, size=9, seed=1) -> Image.Image:
    art = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - c, y - c)
            if r <= c:
                shade_ = 0.75 + 0.25 * (1 - (x + y) / (2 * size))
                g = int(150 * shade_ + (20 if r < c * 0.5 else 0))
                art.putpixel((x, y), (g, g, g + 8, 235))
    return art.resize((int(size * px), int(size * px)), Image.NEAREST)


def create_wrench(px: float, n=20) -> Image.Image:
    """A wrench like Create's: brass head with an open jaw at the top right, dark andesite handle with
    a brass collar, drawn on an n x n pixel grid."""
    art = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    hx, hy, hr = n - 5.5, 4.5, 3.9                    # head centre and radius
    ax, ay = 2.5, n - 3.5                             # end of the handle
    jaw = (1 / math.sqrt(2), -1 / math.sqrt(2))        # the jaw opens towards the top right
    for y in range(n):
        for x in range(n):
            px_, py_ = x + 0.5, y + 0.5
            # distance to the handle segment
            vx, vy = hx - ax, hy - ay
            t = max(0.0, min(1.0, ((px_ - ax) * vx + (py_ - ay) * vy) / (vx * vx + vy * vy)))
            dh = math.hypot(px_ - (ax + t * vx), py_ - (ay + t * vy))
            dhead = math.hypot(px_ - hx, py_ - hy)
            along = (px_ - hx) * jaw[0] + (py_ - hy) * jaw[1]
            across = abs(-(px_ - hx) * jaw[1] + (py_ - hy) * jaw[0])
            in_jaw = along > -0.6 and across < 1.45
            col = None
            if dhead <= hr and not in_jaw:
                light = (px_ - hx) * -0.6 + (py_ - hy) * -0.8
                col = (252, 222, 132) if light > 1.2 else ((226, 172, 74) if light > -1.5 else (168, 112, 40))
            elif dh <= 1.55 and t < 0.78:
                light = (px_ - (ax + t * vx)) * -0.7 + (py_ - (ay + t * vy)) * -0.7
                if 0.42 < t < 0.55:
                    col = (226, 172, 74) if light > 0 else (168, 112, 40)      # brass collar
                else:
                    col = (150, 146, 140) if light > 0.3 else ((112, 108, 104) if light > -0.6 else (78, 74, 72))
            if col:
                art.putpixel((x, y), col + (255,))
    return art.resize((int(n * px), int(n * px)), Image.NEAREST)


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
    return render(smart_frogport(), s=23.0, centre=(SIZE / 2 + 6, SIZE / 2 + 16)), [], []


ARROW_DOWN_LEFT = [
    "..........###",
    ".........####",
    "........####.",
    ".......####..",
    "##....####...",
    "##...####....",
    "##..####.....",
    "##.####......",
    "######.......",
    "#####........",
    "########.....",
    "########.....",
]


def icon_parts():
    s = 20.0
    cannon = render(autocannon(), s=s, centre=(SIZE / 2 - 70, SIZE / 2 + 120))
    wrench = outlined(create_wrench(s * 0.8), s * 0.8)
    arrow = outlined(pixel_sprite(ARROW_DOWN_LEFT, {"#": (255, 232, 110)}, s * 0.8), s * 0.8)
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    over.alpha_composite(wrench, (int(SIZE * 0.57), int(SIZE * 0.15)))
    over.alpha_composite(arrow, (int(SIZE * 0.44), int(SIZE * 0.36)))
    return cannon, [], [over]


def icon_interception():
    s = 18.0
    item = render(rocket(), s=s, centre=(SIZE / 2 - 10, SIZE / 2 + 70), outline=(30, 20, 20))
    behind = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    for (x, y, sz, seed) in ((0.30, 0.30, 10, 1), (0.62, 0.24, 9, 2), (0.70, 0.42, 8, 3), (0.28, 0.48, 7, 4)):
        puff = pixel_smoke(s, sz, seed)
        behind.alpha_composite(puff, (int(SIZE * x - puff.width / 2), int(SIZE * y - puff.height / 2)))
    over = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    burst = pixel_burst(s, 26, 5)
    over.alpha_composite(burst, (int(SIZE * 0.49 - burst.width / 2), int(SIZE * 0.31 - burst.height / 2)))
    flame = pixel_sprite(["..yy..", ".yWWy.", ".oyyo.", "..oo..", "..r...", "...r.."],
                         {"y": (255, 220, 90), "W": (255, 255, 230), "o": (255, 150, 40), "r": (220, 70, 30)}, s)
    over.alpha_composite(flame, (int(SIZE * 0.49 - flame.width / 2), int(SIZE * 0.79)))
    return item, [behind], [over]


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
