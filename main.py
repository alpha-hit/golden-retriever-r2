#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest (round 2).

Three original variants were drafted for this polish:
  1. Courtroom oath -- the dog in a fluff wig, one paw raised, swearing
     "I NEVER TOUCHED IT."  Rejected: the wig reads as hair, not evidence,
     and courtroom denials are a well-worn gag.
  2. Crime scene -- police tape, paw prints in the fluff, "THE CAT DID IT."
     Rejected: it blames an absent animal, so the denial is about the cat,
     and tape across the frame fights the dog for attention.
  3. Indoor weather -- the dog sits proudly in a drift of cushion fluff,
     wearing a cap of it like snow, holding an umbrella indoors, and calmly
     reports "IT SNOWED INDOORS. AT 3:04."  Chosen: the fluff itself becomes
     the alibi, the umbrella and the wall clock sell the absurd specificity,
     and the burst cushion under the dog tells the true story at a glance.

Pure standard library: the grader image has no imaging packages, so this
draws into an RGB buffer at 2x and box-downsamples to a 1024x1024 PNG.
Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
IW, IH = W * SS, H * SS
buf = bytearray(IW * IH * 3)

# palette
INK = (38, 44, 54)
WALL = (247, 231, 199)
WALL_LO = (240, 214, 170)
FLOOR = (176, 118, 78)
FLOOR_D = (150, 97, 62)
RUG = (201, 84, 74)
RUG_D = (170, 64, 58)
SOFA = (20, 112, 122)
SOFA_D = (13, 82, 92)
SOFA_L = (38, 140, 150)
LINING = (238, 220, 180)
GOLD = (233, 168, 58)
GOLD_D = (185, 111, 34)
GOLD_L = (246, 196, 102)
CREAM = (255, 241, 214)
FLUFF = (255, 255, 255)
FLUFF_SH = (203, 220, 231)
RED = (214, 69, 65)
RED_D = (176, 48, 48)
PINK = (244, 160, 140)
WHITE = (255, 255, 255)


def px(x, y, c):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    x0, x1 = max(0, x0), min(IW, x1)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(IH, y1)):
        i = (y * IW + x0) * 3
        buf[i:i + len(row)] = row


def polygon(pts, c):
    """Scanline even-odd fill; pts in logical coordinates."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y_lo, y_hi = max(0, int(min(ys))), min(IH - 1, int(max(ys)))
    n = len(p)
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            a, b = max(0, int(xs[i])), min(IW, int(xs[i + 1]) + 1)
            if b > a:
                j = (y * IW + a) * 3
                buf[j:j + (b - a) * 3] = bytes(c) * (b - a)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(72):
        t = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    polygon(pts, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def thick_line(x1, y1, x2, y2, w, c):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c)
    circle(x2, y2, w / 2, c)


def polyline(pts, w, c):
    for a, b in zip(pts, pts[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, c)


def bez(p0, p1, p2, p3, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def arc(cx, cy, rx, ry, a0, a1, w, c, steps=36):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, w, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for i in range(13):
            a = a0 + (math.pi / 2) * i / 12
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polygon(pts, c)


def outlined_rounded(x0, y0, x1, y1, r, fill, line, w=7):
    rounded_rect(x0 - w, y0 - w, x1 + w, y1 + w, r + w, line)
    rounded_rect(x0, y0, x1, y1, r, fill)


def fluff(cx, cy, r, seed=0):
    """A cloud of cushion stuffing: shadow lobes behind, white lobes front."""
    lobes = [(-0.75, 0.18, 0.55), (-0.38, -0.30, 0.62), (0.05, -0.45, 0.70),
             (0.48, -0.28, 0.60), (0.80, 0.15, 0.52), (0.35, 0.28, 0.58),
             (-0.30, 0.30, 0.60), (0.0, 0.05, 0.72)]
    for dx, dy, s in lobes:
        circle(cx + dx * r, cy + dy * r + r * 0.10, r * s, FLUFF_SH)
    for dx, dy, s in lobes:
        circle(cx + dx * r, cy + dy * r, r * s * 0.94, FLUFF)


# --- stroke lettering (grid 0..4 wide, 0..6 tall) -------------------------
GLYPH = {
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "S": [[(3.7, 1.0), (2.6, 0.1), (1.2, 0.1), (0.3, 1.1), (0.6, 2.4),
           (2.0, 3.0), (3.4, 3.6), (3.7, 4.9), (2.8, 5.9), (1.2, 5.9),
           (0.3, 5.0)]],
    "N": [[(0.2, 6), (0.2, 0), (3.8, 6), (3.8, 0)]],
    "O": [[(2, 0), (3.6, 0.7), (4, 3), (3.6, 5.3), (2, 6), (0.4, 5.3),
           (0, 3), (0.4, 0.7), (2, 0)]],
    "W": [[(0, 0), (0.9, 6), (2, 2.2), (3.1, 6), (4, 0)]],
    "E": [[(3.8, 0), (0.2, 0), (0.2, 6), (3.8, 6)], [(0.2, 3), (3.1, 3)]],
    "D": [[(0.2, 0), (0.2, 6)], [(0.2, 0), (2.2, 0), (3.8, 1.6), (3.8, 4.4),
           (2.2, 6), (0.2, 6)]],
    "R": [[(0.2, 6), (0.2, 0), (2.4, 0), (3.8, 1.0), (3.8, 2.4),
           (2.4, 3.2), (0.2, 3.2)], [(2.2, 3.2), (3.9, 6)]],
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 3.8), (3.1, 3.8)]],
    "3": [[(0.5, 0.6), (2.0, 0), (3.5, 0.8), (3.4, 2.2), (2.0, 3.0),
           (3.5, 3.8), (3.5, 5.2), (2.0, 6), (0.5, 5.4)]],
    "0": [[(2, 0), (3.6, 0.7), (4, 3), (3.6, 5.3), (2, 6), (0.4, 5.3),
           (0, 3), (0.4, 0.7), (2, 0)]],
    "4": [[(2.8, 6), (2.8, 0), (0.2, 4.2), (4, 4.2)]],
    ".": [[(2, 5.9), (2, 6)]],
    ":": [[(2, 1.6), (2, 1.7)], [(2, 4.6), (2, 4.7)]],
    " ": [],
}


def text(s, cx, cy, size, c, w=None):
    """Centred stroke text; size = cap height in logical px."""
    unit = size / 6.0
    adv = 4.7 * unit
    x = cx - adv * len(s) / 2 + 0.55 * unit
    w = w or size * 0.16
    for ch in s:
        for stroke in GLYPH[ch]:
            pts = [(x + gx * unit, cy - size / 2 + gy * unit)
                   for gx, gy in stroke]
            if len(pts) == 1:
                circle(pts[0][0], pts[0][1], w / 2, c)
            else:
                polyline(pts, w, c)
        x += adv


def draw():
    # room
    fill_rect(0, 0, W, 812, WALL)
    fill_rect(0, 700, W, 812, WALL_LO)
    fill_rect(0, 812, W, H, FLOOR)
    for i in range(6):
        thick_line(0, 846 + i * 34, W, 846 + i * 34, 4, FLOOR_D)
    ellipse(512, 950, 470, 86, RUG_D)
    ellipse(512, 942, 452, 78, RUG)

    # wall clock, stopped at the alleged snowfall: 3:04
    circle(918, 112, 66, INK)
    circle(918, 112, 57, WHITE)
    for k in range(12):
        a = k * math.pi / 6
        thick_line(918 + 46 * math.sin(a), 112 - 46 * math.cos(a),
                   918 + 53 * math.sin(a), 112 - 53 * math.cos(a), 5, INK)
    thick_line(918, 112, 918 + 30 * math.sin(math.radians(92)),
               112 - 30 * math.cos(math.radians(92)), 9, INK)      # hour ~3
    thick_line(918, 112, 918 + 44 * math.sin(math.radians(24)),
               112 - 44 * math.cos(math.radians(24)), 6, RED)      # minute 04
    circle(918, 112, 7, INK)

    # sofa: back, cushions, arms, seat
    outlined_rounded(96, 428, 928, 790, 54, SOFA, INK, 8)
    for x0 in (128, 392, 656):
        outlined_rounded(x0, 458, x0 + 240, 690, 40, SOFA_L, SOFA_D, 5)
    outlined_rounded(70, 560, 196, 812, 48, SOFA, INK, 8)          # left arm
    outlined_rounded(828, 560, 954, 812, 48, SOFA, INK, 8)         # right arm
    ellipse(133, 566, 63, 34, SOFA_L)
    ellipse(891, 566, 63, 34, SOFA_L)
    outlined_rounded(150, 688, 874, 806, 36, SOFA_D, INK, 7)       # seat base
    fill_rect(190, 806, 226, 848, INK)
    fill_rect(798, 806, 834, 848, INK)

    # burst centre cushion: torn flaps peeling back either side of the dog,
    # pale lining out, white stuffing erupting along the zigzag seam
    polygon([(238, 700), (404, 612), (452, 716), (392, 800), (262, 800)], LINING)
    polygon([(786, 700), (620, 612), (572, 716), (632, 800), (762, 800)], LINING)
    polyline([(238, 700), (404, 612), (452, 716)], 9, INK)
    polyline([(786, 700), (620, 612), (572, 716)], 9, INK)
    seam = [(262 + i * 28, 742 + (30 if i % 2 else -8)) for i in range(7)]
    polyline(seam, 7, WHITE)
    seam = [(762 - i * 28, 742 + (30 if i % 2 else -8)) for i in range(7)]
    polyline(seam, 7, WHITE)
    fluff(330, 668, 52)
    fluff(694, 668, 52)
    # tail sweeping out over the right arm, dusted with fluff
    polyline(bez((648, 756), (806, 772), (892, 700), (876, 606)), 56, GOLD_D)
    polyline(bez((648, 756), (806, 772), (892, 700), (876, 606)), 42, GOLD)
    fluff(878, 598, 32)

    # body, sitting proudly upright and broad, planted in the wreckage
    ellipse(338, 748, 126, 100, GOLD_D)                            # haunches
    ellipse(686, 748, 126, 100, GOLD_D)
    polygon(bez((356, 812), (336, 604), (392, 486), (512, 470)) +
            bez((512, 470), (632, 486), (688, 604), (668, 812))[1:], GOLD)
    ellipse(512, 664, 96, 146, CREAM)                              # chest
    polyline(bez((356, 812), (336, 604), (392, 486), (512, 470)), 8, INK)
    polyline(bez((668, 812), (688, 604), (632, 486), (512, 470)), 8, INK)
    # left front leg planted in the fluff; right leg raised to the umbrella
    outlined_rounded(402, 640, 468, 814, 32, GOLD, INK, 7)
    ellipse(435, 818, 54, 30, CREAM)
    polyline([(435, 800), (435, 830)], 5, GOLD_D)
    polyline([(604, 646), (702, 544)], 64, INK)
    polyline([(604, 646), (702, 544)], 50, GOLD)

    # the two torn halves of the cushion, slumped on the seat either side
    for sgn, x0 in ((1, 150), (-1, 874)):
        half = [(x0, 776), (x0 + sgn * 26, 652), (x0 + sgn * 128, 618),
                (x0 + sgn * 168, 700), (x0 + sgn * 150, 776)]
        polygon(half, SOFA_L)
        polyline(half + [half[0]], 8, INK)
        inner = [(x0 + sgn * 34, 756), (x0 + sgn * 52, 668),
                 (x0 + sgn * 122, 644), (x0 + sgn * 146, 706),
                 (x0 + sgn * 134, 756)]
        polygon(inner, LINING)
        zig = [(x0 + sgn * (44 + i * 24), 700 + (26 if i % 2 else -10))
               for i in range(5)]
        polyline(zig, 7, INK)
        fluff(x0 + sgn * 96, 676, 44)


    # umbrella canopy, opened indoors against the indoor snow
    canopy = []
    for i in range(25):
        a = math.pi + math.pi * i / 24
        canopy.append((792 + 214 * math.cos(a), 322 + 142 * math.sin(a)))
    for i in range(6, -1, -1):                                     # scalloped rim
        cx = 792 - 214 + i * 71.3
        for j in range(7):
            a = math.pi * j / 6
            canopy.append((cx + 35.7 * math.cos(a), 322 + 24 * math.sin(a)))
    polygon(canopy, RED)
    polyline(canopy[:25], 9, INK)
    for dx in (-140, -70, 0, 70, 140):
        polyline(bez((792, 188), (792 + dx * 0.7, 248),
                     (792 + dx, 296), (792 + dx * 1.02, 334)), 5, RED_D)
    circle(792, 180, 13, INK)
    fluff(668, 224, 38)                                            # snow on canopy
    fluff(896, 244, 32)

    # head
    ellipse(352, 408, 66, 138, GOLD_D, rot=0.22)                   # ears
    ellipse(672, 408, 66, 138, GOLD_D, rot=-0.22)
    ellipse(512, 392, 188, 172, GOLD)
    arc(512, 392, 188, 172, math.pi * 0.95, math.pi * 2.05, 8, INK)
    ellipse(512, 300, 120, 66, GOLD_L)                             # brow sheen
    ellipse(512, 478, 112, 76, CREAM)                              # muzzle
    ellipse(512, 448, 44, 30, INK)                                 # nose
    ellipse(496, 438, 15, 9, (110, 118, 128))
    polyline([(512, 476), (512, 496)], 7, INK)
    arc(478, 492, 36, 26, 0.15 * math.pi, 0.95 * math.pi, 8, INK)  # smug smile
    arc(546, 492, 36, 26, 0.05 * math.pi, 0.85 * math.pi, 8, INK)
    # calm, half-lidded side-eye: looking away from the evidence
    for ex in (436, 588):
        ellipse(ex, 386, 34, 38, WHITE)
        circle(ex - 14, 392, 16, INK)
        circle(ex - 20, 384, 6, WHITE)
        polygon([(ex - 36, 386), (ex - 30, 352), (ex + 30, 352),
                 (ex + 36, 386), (ex + 18, 372), (ex - 18, 372)], GOLD)
        polyline(bez((ex - 36, 384), (ex - 12, 366), (ex + 14, 366),
                     (ex + 36, 384)), 8, INK)                      # heavy lid line
        polyline(bez((ex - 40, 330), (ex - 14, 312), (ex + 20, 312),
                     (ex + 42, 328)), 10, GOLD_D)                  # raised brows
    ellipse(382, 462, 34, 20, PINK)
    ellipse(642, 462, 34, 20, PINK)
    fluff(512, 238, 74)                                            # snow cap
    fluff(600, 500, 30)                                            # fluff moustache
    fluff(438, 528, 24)

    # umbrella shaft in front of the ear, gripped by the raised paw
    thick_line(702, 544, 784, 316, 11, INK)
    arc(730, 548, 26, 30, 0.1 * math.pi, 1.15 * math.pi, 10, INK)
    ellipse(706, 536, 42, 36, CREAM)
    polyline([(692, 516), (700, 548)], 5, GOLD_D)
    polyline([(716, 514), (720, 546)], 5, GOLD_D)

    # speech bubble: the official statement
    polygon([(262, 262), (356, 262), (440, 344)], WHITE)
    polyline([(274, 264), (436, 340)], 7, INK)
    polyline([(356, 262), (440, 344)], 7, INK)
    outlined_rounded(36, 24, 604, 272, 42, WHITE, INK, 8)
    text("IT SNOWED", 320, 76, 56, INK)
    text("INDOORS.", 320, 150, 50, INK)
    text("AT 3:04.", 320, 222, 46, RED_D)

    # fluff everywhere: seat drifts, floor drifts, mid-air puffs
    for cx, cy, r in [(212, 724, 50), (816, 728, 48), (196, 620, 38),
                      (842, 624, 40), (300, 848, 62), (716, 852, 64),
                      (512, 878, 66), (138, 896, 58), (892, 898, 60),
                      (252, 958, 66), (766, 960, 68),
                      (120, 470, 34), (920, 452, 36), (238, 352, 28),
                      (150, 318, 22), (700, 112, 24)]:
        fluff(cx, cy, r)
    # paw prints in the drift, leading away and back again
    for cx, cy, s in [(268, 896, 1.0), (330, 922, 0.9), (700, 900, 1.0),
                      (640, 928, 0.9)]:
        ellipse(cx, cy, 17 * s, 13 * s, FLUFF_SH)
        for dx in (-16, 0, 16):
            circle(cx + dx * s, cy - 18 * s, 6.5 * s, FLUFF_SH)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * IW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
