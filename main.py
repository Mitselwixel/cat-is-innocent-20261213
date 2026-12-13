#!/usr/bin/env python3
"""The Cat Is Innocent — one perfectly calm cat, one suspicious rug.

Draws a flat, high-contrast picture with the Python standard library only
and writes it as a PNG. Deterministic: no randomness, no network.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for smooth edges
SW, SH = W * SS, H * SS

# Palette (flat colours, high contrast, thumbnail-readable)
INK = (38, 50, 56)
WALL = (255, 232, 184)
WALL_BAND = (255, 213, 140)
FLOOR = (42, 140, 130)
FLOOR_DARK = (33, 116, 108)
RUG = (230, 57, 70)
RUG_DARK = (193, 39, 58)
RUG_RING = (255, 209, 102)
LUMP = (205, 44, 62)
LUMP_SHADE = (168, 30, 48)
CAT = (245, 146, 32)
CAT_DARK = (217, 111, 20)
CAT_CREAM = (255, 241, 214)
PINK = (244, 143, 177)
FIN = (34, 211, 238)
FIN_DARK = (8, 145, 178)
WOOD = (146, 96, 52)
STRAW = (240, 196, 90)
STRAW_DARK = (214, 164, 62)

buf = bytearray(SW * SH * 3)


def _set(x, y, color):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(color)


def _bbox(x0, y0, x1, y1):
    return (max(0, int(math.floor(min(x0, x1) * SS))),
            max(0, int(math.floor(min(y0, y1) * SS))),
            min(SW - 1, int(math.ceil(max(x0, x1) * SS))),
            min(SH - 1, int(math.ceil(max(y0, y1) * SS))))


def rect(x0, y0, x1, y1, color):
    ax, ay, bx, by = _bbox(x0, y0, x1, y1)
    row = bytes(color) * (bx - ax + 1)
    for y in range(ay, by + 1):
        i = (y * SW + ax) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    r = max(rx, ry)
    ax, ay, bx, by = _bbox(cx - r, cy - r, cx + r, cy + r)
    cosr, sinr = math.cos(rot), math.sin(rot)
    for py in range(ay, by + 1):
        y = (py + 0.5) / SS - cy
        for px in range(ax, bx + 1):
            x = (px + 0.5) / SS - cx
            u = x * cosr + y * sinr
            v = -x * sinr + y * cosr
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                _set(px, py, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax, ay, bx, by = _bbox(min(xs), min(ys), max(xs), max(ys))
    n = len(points)
    for py in range(ay, by + 1):
        y = (py + 0.5) / SS
        for px in range(ax, bx + 1):
            x = (px + 0.5) / SS
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y):
                    if x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        inside = not inside
                j = i
            if inside:
                _set(px, py, color)


def capsule(x0, y0, x1, y1, width, color):
    """Thick line segment with round caps."""
    r = width / 2.0
    ax, ay, bx, by = _bbox(min(x0, x1) - r, min(y0, y1) - r,
                           max(x0, x1) + r, max(y0, y1) + r)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for py in range(ay, by + 1):
        y = (py + 0.5) / SS
        for px in range(ax, bx + 1):
            x = (px + 0.5) / SS
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            ex, ey = x0 + t * dx - x, y0 + t * dy - y
            if ex * ex + ey * ey <= r * r:
                _set(px, py, color)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color, steps=48):
    prev = None
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            capsule(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, fill, outline=INK, ow=7, rot=0.0):
    ellipse(cx, cy, rx + ow, ry + ow, outline, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def draw():
    # --- Room -------------------------------------------------------------
    rect(0, 0, W, 660, WALL)
    rect(0, 600, W, 660, WALL_BAND)          # skirting band
    rect(0, 660, W, H, FLOOR)
    for i in range(5):                        # floor boards
        y = 712 + i * 66
        rect(0, y, W, y + 5, FLOOR_DARK)
    # A plain picture frame, far from the action: pure innocence.
    rect(64, 64, 252, 222, INK)
    rect(79, 79, 237, 207, (255, 251, 238))
    circle(158, 130, 30, RUG_RING)
    polygon([(92, 207), (158, 138), (224, 207)], FLOOR)

    # --- Rug with one huge suspicious lump --------------------------------
    outlined_ellipse(618, 852, 408, 122, RUG, ow=8)
    ellipse(618, 852, 356, 98, RUG_RING)
    ellipse(618, 852, 330, 86, RUG)
    # The lump: a tall dome of rug, far too big and far too round.
    # Same red as the rug so it reads as something hidden underneath,
    # with contour creases following its shape.
    ellipse(738, 836, 196, 62, LUMP_SHADE)      # shadow where it meets rug
    outlined_ellipse(738, 748, 192, 128, LUMP, ow=8)
    ellipse(738, 800, 192, 76, LUMP)            # flatten the base into rug
    arc(738, 748, 152, 96, 195, 345, 10, RUG_DARK)
    # The rug's yellow ring stripe drapes right over the lump.
    arc(738, 762, 172, 112, 205, 335, 13, RUG_RING)
    arc(738, 756, 108, 66, 200, 340, 9, RUG_DARK)
    arc(738, 828, 176, 44, 18, 162, 9, LUMP_SHADE)

    # --- A single fish tail fin, still wagging, under the rug edge --------
    # Motion arcs first so the fin sits on top of them.
    arc(884, 902, 66, 66, -78, 30, 12, INK)
    arc(884, 902, 96, 96, -70, 22, 12, INK)
    # Big forked tail fin poking out from under the rug's front edge.
    fin = [(806, 876), (940, 780), (878, 884), (956, 976), (826, 946),
           (788, 912)]
    polygon(fin, INK)
    cx = sum(p[0] for p in fin) / len(fin)
    cy = sum(p[1] for p in fin) / len(fin)
    inner = [(cx + (x - cx) * 0.87, cy + (y - cy) * 0.87) for x, y in fin]
    polygon(inner, FIN)
    capsule(836, 900, 912, 838, 12, FIN_DARK)
    capsule(840, 912, 918, 942, 12, FIN_DARK)

    # --- Broom (the alibi: merely tidying up) ------------------------------
    # Drawn in front of the rug so the straw head is unmistakable.
    capsule(498, 768, 572, 428, 28, INK)       # handle outline
    capsule(498, 768, 572, 428, 18, WOOD)      # handle
    polygon([(424, 912), (478, 752), (534, 766), (566, 912)], INK)
    polygon([(440, 898), (486, 768), (524, 778), (550, 898)], STRAW)
    for dx in (-40, -14, 14, 40):
        capsule(504 + dx * 0.3, 792, 494 + dx, 892, 8, STRAW_DARK)
    capsule(462, 806, 542, 820, 16, RUG_DARK)  # binding band

    # --- The cat: prim, upright, serenely blameless ------------------------
    # Tail curled neatly along the floor at its side.
    arc(300, 820, 150, 62, 140, 300, 46, INK)
    arc(300, 820, 150, 62, 140, 300, 34, CAT)
    capsule(168, 800, 196, 846, 15, CAT_DARK)  # tail tip stripe

    # Body and cream chest.
    outlined_ellipse(368, 668, 150, 188, CAT, ow=8)
    ellipse(368, 716, 88, 122, CAT_CREAM)

    # Front legs: one pair, paws neatly together.
    capsule(330, 700, 330, 852, 62, INK)
    capsule(330, 700, 330, 852, 50, CAT)
    capsule(406, 700, 406, 852, 62, INK)
    capsule(406, 700, 406, 852, 50, CAT)
    outlined_ellipse(330, 862, 44, 26, CAT_CREAM, ow=6)
    outlined_ellipse(406, 862, 44, 26, CAT_CREAM, ow=6)
    capsule(330, 848, 330, 874, 6, CAT_DARK)   # toe lines
    capsule(406, 848, 406, 874, 6, CAT_DARK)

    # One paw raised, resting on the broom handle. Just tidying. Obviously.
    capsule(448, 628, 532, 612, 58, INK)
    capsule(448, 628, 532, 612, 46, CAT)
    outlined_ellipse(540, 610, 42, 34, CAT_CREAM, ow=6, rot=-0.2)

    # Ears, tall and perky above the head.
    polygon([(252, 404), (238, 228), (372, 322)], INK)
    polygon([(484, 404), (498, 228), (364, 322)], INK)
    polygon([(270, 378), (262, 268), (348, 330)], CAT)
    polygon([(466, 378), (474, 268), (388, 330)], CAT)
    polygon([(288, 352), (284, 298), (330, 336)], PINK)
    polygon([(448, 352), (452, 298), (406, 336)], PINK)

    # Head.
    outlined_ellipse(368, 424, 148, 132, CAT, ow=8)
    ellipse(368, 478, 86, 62, CAT_CREAM)       # muzzle patch
    for dx in (-52, 0, 52):                    # forehead stripes
        capsule(368 + dx, 306, 368 + dx, 344, 14, CAT_DARK)

    # Serenely half-closed eyes: gentle downward curves, zero guilt.
    arc(306, 414, 34, 20, 15, 165, 11, INK)
    arc(430, 414, 34, 20, 15, 165, 11, INK)
    # Tiny nose and the smallest, calmest mouth.
    polygon([(352, 462), (384, 462), (368, 480)], PINK)
    arc(352, 478, 17, 13, 10, 160, 7, INK)
    arc(384, 478, 17, 13, 20, 170, 7, INK)
    # Whiskers, perfectly still.
    for dy, tilt in ((-14, -8), (6, 0), (26, 9)):
        capsule(292, 472 + dy, 196, 472 + dy + tilt, 6, INK)
        capsule(444, 472 + dy, 540, 472 + dy + tilt, 6, INK)
    # A faint blush of pure innocence.
    ellipse(272, 468, 26, 15, (250, 183, 160))
    ellipse(464, 468, 26, 15, (250, 183, 160))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            o = (y * W + x) * 3
            for c in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * SW + x * SS) * 3 + c
                    for dx in range(SS):
                        total += buf[base + dx * 3]
                out[o + c] = total // (SS * SS)
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
