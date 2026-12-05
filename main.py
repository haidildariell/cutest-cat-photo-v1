"""Cutest Cat Photo Contest - procedural kitten illustration.

Pure stdlib Python (no PIL). Renders a 1024x1024 PNG of a cream/ginger
kitten curled in a woven basket with a yarn ball, one paw draped over the
basket rim, big amber eyes looking up, warm morning light.

Deterministic: no randomness, no time, no network, no file reads.
Only writes /output/entry.png.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---- palette ---------------------------------------------------------
CREAM = (246, 227, 194)
CREAM_DARK = (238, 210, 168)
GINGER = (224, 150, 84)
GINGER_DARK = (198, 122, 58)
TAN = (196, 148, 92)
TAN_DARK = (168, 120, 66)
TAN_LIGHT = (216, 172, 116)
BASKET_DARK = (146, 102, 54)
AMBER = (214, 138, 32)
AMBER_DARK = (150, 88, 16)
PUPIL = (42, 28, 18)
PINK = (232, 150, 160)
PINK_DARK = (214, 120, 132)
BROWN = (96, 66, 40)
WOOD = (188, 138, 88)
WOOD_DARK = (164, 114, 68)
YARN = (226, 96, 84)
YARN_DARK = (196, 66, 58)
WHITE = (255, 252, 246)
SHADOW = (120, 84, 52)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.rows = [bytearray(w * 3) for _ in range(h)]

    def span(self, y, x0, x1, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w, int(x1))
        if x1 <= x0:
            return
        row = self.rows[y]
        row[x0 * 3:x1 * 3] = bytes(rgb) * (x1 - x0)

    def blend_span(self, y, x0, x1, rgb, alpha):
        if y < 0 or y >= self.h or alpha <= 0.0:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w, int(x1))
        if x1 <= x0:
            return
        row = self.rows[y]
        a = alpha
        r, g, b = rgb
        for x in range(x0, x1):
            i = x * 3
            row[i] = int(row[i] * (1.0 - a) + r * a)
            row[i + 1] = int(row[i + 1] * (1.0 - a) + g * a)
            row[i + 2] = int(row[i + 2] * (1.0 - a) + b * a)

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            rgb = tuple(int(top[i] * (1.0 - t) + bottom[i] * t) for i in range(3))
            self.span(y, 0, self.w, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            d = 1.0 - dy * dy
            if d <= 0.0:
                continue
            dx = rx * math.sqrt(d)
            self.span(y, cx - dx, cx + dx + 1, rgb)

    def ellipse_band(self, cx, cy, rx, ry, y0, y1, rgb):
        y0 = max(0, int(y0))
        y1 = min(self.h - 1, int(y1))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            d = 1.0 - dy * dy
            if d <= 0.0:
                continue
            dx = rx * math.sqrt(d)
            self.span(y, cx - dx, cx + dx + 1, rgb)

    def blend_ellipse(self, cx, cy, rx, ry, rgb, alpha):
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            d = 1.0 - dy * dy
            if d <= 0.0:
                continue
            dx = rx * math.sqrt(d)
            self.blend_span(y, cx - dx, cx + dx + 1, rgb, alpha)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def poly(self, pts, rgb):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y_a = pts[i]
                x1, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    t = (y - y_a) / (y_b - y_a)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                self.span(y, xs[0], xs[-1] + 1, rgb)

    def blend_poly(self, pts, rgb, alpha):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y_a = pts[i]
                x1, y_b = pts[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    t = (y - y_a) / (y_b - y_a)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                self.blend_span(y, xs[0], xs[-1] + 1, rgb, alpha)

    def line(self, x0, y0, x1, y1, rgb, thick=1):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = max(1, thick // 2)
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            self.circle(int(x), int(y), r, rgb)

    def arc(self, cx, cy, rx, ry, a0, a1, rgb, thick=2):
        steps = int(abs(a1 - a0) * max(rx, ry) / 6.0) + 8
        r = max(1, thick // 2)
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = cx + rx * math.cos(a)
            y = cy + ry * math.sin(a)
            self.circle(int(x), int(y), r, rgb)


def draw_scene(cv):
    # ---- warm morning background -------------------------------------
    cv.vgrad((250, 232, 188), (242, 198, 138))
    # sun glow, top left
    for i in range(6, 0, -1):
        cv.blend_ellipse(180, 150, 120 * i, 120 * i, (255, 244, 200), 0.05)
    # soft light beams (translucent, low alpha)
    cv.blend_poly([(60, 0), (300, 0), (640, 1024), (380, 1024)],
                  (255, 246, 214), 0.10)
    cv.blend_poly([(330, 0), (430, 0), (760, 1024), (640, 1024)],
                  (255, 246, 214), 0.07)
    # ---- wooden table ----------------------------------------------
    cv.ellipse_band(512, 1080, 900, 260, 830, 1024, WOOD)
    cv.span(830, 0, 1024, WOOD_DARK)
    for y in (872, 920, 968):
        cv.span(y, 0, 1024, WOOD_DARK)
    # plank seams
    for x in (240, 512, 784):
        cv.span(900, x, x + 3, WOOD_DARK)
    # ---- shadow under basket ----------------------------------------
    cv.blend_ellipse(512, 880, 400, 46, SHADOW, 0.28)
    cv.blend_ellipse(512, 872, 340, 34, SHADOW, 0.22)

    # ---- basket back + interior -------------------------------------
    cv.ellipse(512, 640, 392, 210, TAN_DARK)
    cv.ellipse(512, 628, 352, 168, (110, 74, 38))

    # ---- kitten body curled inside ----------------------------------
    cv.ellipse(520, 560, 250, 175, CREAM)
    # ginger patches on body
    cv.ellipse(400, 600, 90, 60, GINGER)
    cv.ellipse(660, 520, 80, 55, GINGER)
    cv.ellipse(560, 660, 110, 50, CREAM_DARK)
    # tail curling over the right rim
    cv.arc(820, 600, 90, 70, -1.2, 1.4, GINGER, 34)
    cv.arc(820, 600, 90, 70, -1.2, 1.4, CREAM, 22)
    cv.ellipse(872, 660, 34, 26, GINGER)

    # ---- head --------------------------------------------------------
    # ears
    cv.poly([(430, 420), (470, 300), (540, 390)], GINGER)
    cv.poly([(452, 400), (472, 330), (516, 382)], PINK)
    cv.poly([(640, 400), (700, 310), (730, 430)], GINGER)
    cv.poly([(656, 392), (688, 332), (706, 408)], PINK)
    # head
    cv.ellipse(580, 470, 168, 152, CREAM)
    # forehead ginger stripes
    cv.ellipse(540, 350, 26, 12, GINGER)
    cv.ellipse(590, 340, 26, 12, GINGER)
    cv.ellipse(640, 352, 24, 11, GINGER)
    # cheeks
    cv.blend_ellipse(470, 540, 52, 34, PINK, 0.25)
    cv.blend_ellipse(690, 540, 52, 34, PINK, 0.25)

    # ---- eyes: big amber, looking up --------------------------------
    for ex, ey in ((510, 452), (650, 452)):
        cv.circle(ex, ey, 46, WHITE)
        cv.circle(ex, ey - 4, 38, AMBER)
        cv.circle(ex, ey - 8, 30, AMBER_DARK)
        cv.circle(ex, ey - 10, 17, PUPIL)
        cv.circle(ex - 12, ey - 22, 10, WHITE)
        cv.circle(ex + 8, ey + 6, 5, WHITE)
    # eye rims
    cv.arc(510, 452, 47, 47, 0.15, 2.99, BROWN, 3)
    cv.arc(650, 452, 47, 47, 0.15, 2.99, BROWN, 3)
    # nose + mouth
    cv.poly([(572, 528), (596, 528), (584, 546)], PINK_DARK)
    cv.arc(584, 548, 16, 12, 0.3, 2.8, BROWN, 3)
    # whiskers
    for (x0, y0, x1, y1) in (
        (470, 520, 350, 500), (472, 540, 356, 542), (474, 558, 362, 584),
        (694, 520, 814, 500), (692, 540, 808, 542), (690, 558, 802, 584),
    ):
        cv.line(x0, y0, x1, y1, (120, 96, 70), 2)

    # ---- basket front -------------------------------------------------
    cv.ellipse(512, 800, 388, 176, TAN)
    # weave: horizontal bands
    bands = [(700, 724, TAN_LIGHT), (748, 772, TAN_DARK), (796, 820, TAN_LIGHT),
             (844, 868, TAN_DARK), (892, 916, TAN_LIGHT)]
    for y0, y1, col in bands:
        cv.ellipse_band(512, 800, 388, 176, y0, y1, col)
    # vertical weave stitches
    for x in range(180, 850, 56):
        for y in range(706, 940, 48):
            cv.line(x, y, x + 8, y + 20, TAN_DARK, 3)
    # rim lip along the top edge of the front
    cv.ellipse_band(512, 800, 388, 176, 636, 668, TAN_DARK)
    cv.ellipse_band(512, 800, 372, 160, 640, 660, TAN_LIGHT)
    # rim weave ticks
    for x in range(160, 870, 44):
        cv.line(x, 640, x + 10, 662, TAN_DARK, 3)

    # ---- paw draped over the rim --------------------------------------
    cv.ellipse(392, 648, 62, 44, CREAM)
    cv.ellipse(392, 648, 62, 44, CREAM)
    cv.line(372, 672, 372, 692, GINGER_DARK, 2)
    cv.line(392, 676, 392, 696, GINGER_DARK, 2)
    cv.line(412, 672, 412, 692, GINGER_DARK, 2)
    cv.ellipse(360, 622, 26, 18, GINGER)

    # ---- yarn ball ------------------------------------------------------
    cv.circle(742, 782, 92, YARN)
    cv.circle(742, 782, 92, YARN)
    cv.arc(742, 782, 88, 88, 0.4, 2.4, YARN_DARK, 5)
    cv.arc(742, 782, 70, 70, 2.8, 5.2, YARN_DARK, 5)
    cv.arc(742, 782, 50, 50, 4.6, 6.9, YARN_DARK, 5)
    cv.arc(742, 782, 30, 30, 1.2, 3.6, YARN_DARK, 4)
    cv.blend_ellipse(712, 748, 34, 22, WHITE, 0.35)
    # loose strand from ball to paw
    cv.arc(560, 760, 190, 60, 3.4, 5.6, YARN_DARK, 4)

    # ---- warm light wash over the whole scene -------------------------
    cv.blend_ellipse(200, 160, 420, 300, (255, 240, 190), 0.10)


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.rows[y])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        c += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    cv = Canvas(W, H)
    draw_scene(cv)
    write_png(cv, OUT)


if __name__ == "__main__":
    main()
