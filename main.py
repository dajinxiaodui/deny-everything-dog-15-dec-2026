"""Deny Everything: golden retriever, exploded sofa cushion, stdlib only.

An editorial cartoon drawn programmatically: a small scanline rasterizer
(ellipses, rounded rectangles, polygons, capsules) renders at 2x and
box-downsamples to a 1024x1024 PNG. No PIL on the scoring machine, so the
PNG is encoded by hand with zlib. Writes /output/entry.png, or
$MAKEFUN_OUTPUT_DIR/entry.png when that is set. Deterministic: fluff
placement uses a fixed-seed LCG, never the clock or OS randomness.

The gag: the dog sits dead centre of the burst cushion, fluff still in
the air, wearing the flat, half-lidded calm of a dog who is certain
nothing happened. A crooked picture frame sells the recent violence.
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

INK = (74, 48, 38)         # warm brown outline
WALL = (246, 231, 205)
WALL_LOW = (238, 216, 182)
FLOOR = (176, 124, 84)
FLOOR_DARK = (150, 102, 66)
RUG = (178, 84, 70)
RUG_RING = (222, 168, 120)
SOFA = (62, 110, 122)      # teal upholstery
SOFA_DARK = (45, 86, 98)
SOFA_LIGHT = (88, 138, 150)
CUSHION = (76, 126, 138)
FLUFF = (255, 252, 246)
FLUFF_SHADE = (226, 220, 205)
GOLD = (222, 164, 82)      # retriever coat
GOLD_DARK = (196, 132, 58)
GOLD_LIGHT = (240, 192, 116)
CREAM = (250, 230, 196)
NOSE = (52, 38, 34)
PINK = (226, 140, 140)


def _span(y, x0, x1, col, a=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if a >= 1.0:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        ia = 1.0 - a
        r, g, b = col
        for k in range(i, i + n * 3, 3):
            buf[k] = int(buf[k] * ia + r * a)
            buf[k + 1] = int(buf[k + 1] * ia + g * a)
            buf[k + 2] = int(buf[k + 2] * ia + b * a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def rrect(x, y, w, h, r, col, a=1.0):
    for yy in range(int(y), int(y + h) + 1):
        dy = min(yy - y, y + h - yy)
        inset = 0 if dy >= r else r - math.sqrt(max(0.0, r * r - (r - dy) ** 2))
        _span(yy * S, (x + inset) * S, (x + w - inset) * S, col, a)
        for k in range(1, S):
            _span(yy * S + k, (x + inset) * S, (x + w - inset) * S, col, a)


def poly(points, col, a=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col, a)


def capsule(x1, y1, x2, y2, w, col, a=1.0):
    """Thick line with round caps: stamp circles along the segment."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, a)


def outlined_ellipse(cx, cy, rx, ry, col, outline=INK, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, outline)
    ellipse(cx, cy, rx, ry, col)


def lcg(seed):
    state = seed
    while True:
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        yield state / 0x7FFFFFFF


def background():
    for y in range(760):
        t = y / 760
        col = tuple(int(WALL[i] + (WALL_LOW[i] - WALL[i]) * t) for i in range(3))
        for k in range(S):
            _span(y * S + k, 0, W - 1, col)
    # skirting board + wooden floor with plank seams
    rrect(0, 748, 1024, 18, 0, (232, 214, 186))
    for y in range(766, 1024):
        t = (y - 766) / 258
        col = tuple(int(FLOOR[i] + (FLOOR_DARK[i] - FLOOR[i]) * t) for i in range(3))
        for k in range(S):
            _span(y * S + k, 0, W - 1, col)
    for x in range(60, 1024, 128):
        capsule(x, 772, x - 46, 1024, 3, FLOOR_DARK, 0.55)
    capsule(0, 852, 1024, 852, 3, FLOOR_DARK, 0.4)
    capsule(0, 944, 1024, 944, 3, FLOOR_DARK, 0.4)
    # rug
    ellipse(512, 918, 452, 96, RUG_RING)
    ellipse(512, 918, 428, 84, RUG)
    ellipse(512, 918, 330, 58, (190, 98, 80))
    # crooked picture frame: recent violence, no comment from the dog
    poly([(128, 96), (308, 74), (322, 216), (142, 240)], INK)
    poly([(142, 108), (296, 89), (308, 204), (154, 225)], (250, 244, 228))
    ellipse(224, 150, 44, 34, (240, 198, 110))          # little sun
    poly([(154, 225), (214, 168), (258, 202), (292, 176), (308, 204)], (120, 164, 120))
    # wall clock, also slightly askew
    outlined_ellipse(838, 150, 62, 62, (252, 248, 238), ow=6)
    capsule(838, 150, 838, 108, 7, INK)
    capsule(838, 150, 868, 162, 7, INK)
    circle(838, 150, 7, INK)


def sofa():
    # shadow, backrest, arms, base
    ellipse(512, 884, 430, 62, (120, 80, 55), 0.35)
    rrect(118, 300, 788, 330, 70, INK)
    rrect(126, 308, 772, 314, 64, SOFA)
    rrect(150, 330, 724, 120, 50, SOFA_LIGHT, 0.55)
    # back cushions with button tufts
    for cx in (322, 512, 702):
        rrect(cx - 112, 336, 224, 238, 42, SOFA_DARK, 0.35)
        rrect(cx - 104, 344, 208, 222, 38, CUSHION)
        for bx in (cx - 52, cx, cx + 52):
            for by in (404, 472):
                circle(bx, by, 7, SOFA_DARK, 0.8)
    # seat base
    rrect(118, 596, 788, 216, 46, INK)
    rrect(126, 604, 772, 200, 40, SOFA_DARK)
    # surviving left seat cushion, slid sideways
    poly([(158, 612), (404, 588), (428, 668), (176, 696)], INK)
    poly([(166, 612), (398, 590), (418, 660), (182, 686)], CUSHION)
    capsule(190, 636, 392, 616, 5, SOFA_DARK, 0.7)
    # arms
    for x in (86, 806):
        rrect(x, 452, 132, 356, 58, INK)
        rrect(x + 8, 460, 116, 340, 52, SOFA)
        ellipse(x + 66, 486, 52, 34, SOFA_LIGHT, 0.8)
    # little wooden feet
    rrect(168, 812, 34, 52, 8, INK)
    rrect(822, 812, 34, 52, 8, INK)
    # THE exploded cushion: torn fabric shell under the dog
    poly([(400, 700), (470, 618), (560, 600), (660, 622), (716, 700),
          (690, 756), (430, 756)], INK)
    poly([(412, 698), (478, 628), (558, 612), (650, 632), (700, 698),
          (678, 744), (442, 744)], SOFA)
    # jagged burst seam flaps peeling outward
    poly([(430, 690), (392, 622), (448, 640), (470, 596), (492, 652), (520, 690)], SOFA_DARK)
    poly([(692, 690), (726, 614), (672, 638), (646, 592), (628, 650), (600, 690)], SOFA_DARK)
    poly([(470, 742), (512, 700), (556, 742), (600, 702), (636, 744)], SOFA_LIGHT)


def fluff_blob(cx, cy, r, seed):
    """One tuft of cushion stuffing: overlapping puffs, shaded underside."""
    rnd = lcg(seed)
    ellipse(cx, cy + r * 0.28, r * 1.05, r * 0.62, FLUFF_SHADE)
    for _ in range(6):
        ang = next(rnd) * 6.283
        d = next(rnd) * r * 0.55
        circle(cx + math.cos(ang) * d, cy + math.sin(ang) * d * 0.6,
               r * (0.42 + next(rnd) * 0.3), FLUFF)
    circle(cx, cy, r * 0.55, FLUFF)
    # a couple of ink wisps so it reads as stuffing, not snowballs
    capsule(cx - r * 0.4, cy + r * 0.1, cx - r * 0.05, cy - r * 0.12, 3.5,
            (196, 188, 168), 0.8)
    capsule(cx + r * 0.12, cy + r * 0.22, cx + r * 0.44, cy + r * 0.02, 3.5,
            (196, 188, 168), 0.8)


def fluff_field():
    # the great mound the dog is enthroned on
    for cx, cy, r, seed in [
        (420, 700, 62, 11), (500, 726, 74, 12), (596, 722, 72, 13),
        (676, 694, 58, 14), (462, 664, 52, 15), (640, 656, 50, 16),
        (552, 758, 66, 17), (380, 742, 48, 18), (720, 742, 46, 19),
    ]:
        fluff_blob(cx, cy, r, seed)
    # drifts on the floor and rug
    for cx, cy, r, seed in [
        (238, 884, 44, 21), (356, 930, 52, 22), (660, 936, 56, 23),
        (796, 888, 42, 24), (512, 962, 48, 25), (150, 812, 34, 26),
        (884, 818, 36, 27), (452, 862, 36, 28), (606, 858, 34, 29),
    ]:
        fluff_blob(cx, cy, r, seed)
    # on the sofa arms and the surviving cushion
    fluff_blob(150, 470, 34, 31)
    fluff_blob(874, 462, 36, 32)
    fluff_blob(272, 626, 38, 33)
    fluff_blob(760, 560, 30, 34)


def dog():
    cx = 548  # planted dead centre of the wreckage
    # tail curled round the right side, feathered, utterly relaxed
    capsule(cx + 128, 716, cx + 228, 748, 52, INK)
    capsule(cx + 128, 716, cx + 228, 748, 40, GOLD)
    capsule(cx + 196, 742, cx + 252, 724, 34, GOLD_LIGHT)
    # haunches either side of the fluff throne
    outlined_ellipse(cx - 128, 690, 78, 92, GOLD)
    outlined_ellipse(cx + 128, 690, 78, 92, GOLD)
    # hind paws poking out of the stuffing
    outlined_ellipse(cx - 168, 770, 52, 30, GOLD_LIGHT, ow=4)
    outlined_ellipse(cx + 168, 770, 52, 30, GOLD_LIGHT, ow=4)
    for px in (cx - 186, cx - 164, cx + 150, cx + 172):
        capsule(px, 752, px, 776, 4, INK, 0.75)
    # upright, proud torso
    poly([(cx - 118, 730), (cx - 96, 470), (cx - 40, 408), (cx + 40, 408),
          (cx + 96, 470), (cx + 118, 730)], INK)
    poly([(cx - 108, 722), (cx - 87, 476), (cx - 36, 420), (cx + 36, 420),
          (cx + 87, 476), (cx + 108, 722)], GOLD)
    # cream chest bib
    poly([(cx - 52, 716), (cx - 44, 500), (cx, 452), (cx + 44, 500),
          (cx + 52, 716)], CREAM)
    for i, yy in enumerate(range(520, 700, 36)):  # chest feathering
        capsule(cx - 34, yy, cx, yy + 20, 5, GOLD_LIGHT, 0.9)
        capsule(cx + 34, yy, cx, yy + 20, 5, GOLD_LIGHT, 0.9)
    # front legs straight down, paws planted in the fluff like a statue
    for lx in (cx - 62, cx + 62):
        rrect(lx - 27, 560, 54, 196, 24, INK)
        rrect(lx - 20, 560, 40, 192, 19, GOLD_LIGHT)
        outlined_ellipse(lx, 762, 40, 26, CREAM, ow=4)
        for tx in (lx - 14, lx + 12):
            capsule(tx, 748, tx, 770, 4, INK, 0.75)
    # ---- head: the denial itself --------------------------------------
    hy = 330
    # floppy ears, darker gold, one with fluff stuck to it
    poly([(cx - 96, hy - 78), (cx - 158, hy - 30), (cx - 150, hy + 108),
          (cx - 104, hy + 138), (cx - 76, hy + 40)], INK)
    poly([(cx - 92, hy - 66), (cx - 144, hy - 24), (cx - 136, hy + 100),
          (cx - 104, hy + 124), (cx - 82, hy + 36)], GOLD_DARK)
    poly([(cx + 96, hy - 78), (cx + 158, hy - 30), (cx + 150, hy + 108),
          (cx + 104, hy + 138), (cx + 76, hy + 40)], INK)
    poly([(cx + 92, hy - 66), (cx + 144, hy - 24), (cx + 136, hy + 100),
          (cx + 104, hy + 124), (cx + 82, hy + 36)], GOLD_DARK)
    capsule(cx - 122, hy + 10, cx - 116, hy + 96, 6, GOLD, 0.8)
    capsule(cx + 122, hy + 10, cx + 116, hy + 96, 6, GOLD, 0.8)
    # skull
    outlined_ellipse(cx, hy, 118, 108, GOLD, ow=6)
    ellipse(cx, hy - 52, 84, 52, GOLD_LIGHT, 0.85)     # forehead sheen
    # cheek ruffs
    ellipse(cx - 88, hy + 58, 44, 52, GOLD_LIGHT)
    ellipse(cx + 88, hy + 58, 44, 52, GOLD_LIGHT)
    # muzzle
    outlined_ellipse(cx, hy + 62, 62, 46, CREAM, ow=4)
    outlined_ellipse(cx, hy + 34, 30, 21, NOSE, ow=3)
    ellipse(cx - 10, hy + 27, 10, 6, (140, 118, 110))  # nose shine
    # mouth: one flat, unbothered line. Nothing happened.
    capsule(cx, hy + 54, cx, hy + 72, 5, INK)
    capsule(cx - 30, hy + 76, cx + 30, hy + 76, 6, INK)
    # faint blush of innocence
    ellipse(cx - 74, hy + 44, 22, 13, PINK, 0.45)
    ellipse(cx + 74, hy + 44, 22, 13, PINK, 0.45)
    # eyes: half-lidded, pupils slid sideways -- not looking at the mess,
    # not looking at you. Looking at nothing. Certainly not at a cushion.
    for ex in (cx - 52, cx + 52):
        outlined_ellipse(ex, hy - 16, 21, 24, (255, 255, 255), ow=4)
        circle(ex + 9, hy - 12, 11, INK)               # pupil, off to the side
        circle(ex + 13, hy - 17, 4, (255, 255, 255))
        # heavy upper lid = serenity
        poly([(ex - 23, hy - 42), (ex + 23, hy - 42), (ex + 21, hy - 24),
              (ex - 21, hy - 24)], GOLD)
        capsule(ex - 22, hy - 25, ex + 22, hy - 25, 6, INK)
    # flat, level brows: zero concern detected
    capsule(cx - 78, hy - 62, cx - 28, hy - 58, 8, GOLD_DARK)
    capsule(cx + 28, hy - 58, cx + 78, hy - 62, 8, GOLD_DARK)
    # one tuft of evidence on top of the head, unacknowledged
    fluff_blob(cx + 34, hy - 112, 30, 41)
    fluff_blob(cx - 128, hy + 84, 24, 42)              # and on the ear


def foreground_wreckage():
    """Torn flaps and stuffing spilling over the seat edge, in front of
    the dog: the cushion did not just deflate, it detonated."""
    # stuffing cascading over the front edge of the seat
    for cx, cy, r, seed in [
        (430, 768, 46, 51), (512, 792, 54, 52), (596, 790, 52, 53),
        (668, 764, 44, 54), (472, 822, 40, 55), (556, 830, 44, 56),
        (632, 818, 38, 57), (392, 806, 34, 58), (706, 800, 34, 59),
    ]:
        fluff_blob(cx, cy, r, seed)


def air_fluff():
    """Stuffing still drifting down; the explosion was recent."""
    rnd = lcg(97)
    spots = [(300, 300), (392, 210), (700, 240), (790, 360), (240, 470),
             (820, 520), (452, 150), (640, 140), (348, 420), (726, 452),
             (180, 620), (876, 640), (520, 96), (286, 150)]
    for i, (x, y) in enumerate(spots):
        fluff_blob(x, y, 20 + next(rnd) * 16, 100 + i)
    for _ in range(46):  # fine motes
        x = 90 + next(rnd) * 844
        y = 70 + next(rnd) * 640
        circle(x, y, 3 + next(rnd) * 5, FLUFF, 0.85)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    sofa()
    fluff_field()
    dog()
    foreground_wreckage()
    air_fluff()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print(f"entry.png 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
