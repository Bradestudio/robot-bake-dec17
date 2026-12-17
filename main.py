"""38 degrees lopsided, 100% perfect: one tiny robot, one giant loaf.

Draws a 1024x1024 cartoon to /output/entry.png, standard library only.
Shapes are scanline-rasterised at 2x and box-downsampled for
anti-aliasing, then encoded as PNG with zlib/struct.

The gag in one glance: a tiny flour-dusted kitchen robot strains to
hold up a sourdough loaf far bigger than itself. The loaf leans a
hilarious 38 degrees -- one huge bubble dome, one flat drooping tail
-- while the robot beams, its chest screen reads 100% and its speech
bubble declares PERFECT! The proud claim and the leaning loaf are the
whole joke, readable at thumbnail size.
"""

import math
import os
import struct
import zlib

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)


def poly(pts, rgb):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        row = bytes(rgb)
        for a, b in zip(xs[::2], xs[1::2]):
            x0, x1 = max(0, int(a)), min(W, int(b) + 1)
            if x1 > x0:
                i = (y * W + x0) * 3
                buf[i:i + (x1 - x0) * 3] = row * (x1 - x0)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    pts = []
    for k in range(56):
        t = 2 * math.pi * k / 56
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    poly(pts, rgb)


def rrect(x, y, w, h, r, rgb):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for k in range(9):
            t = math.radians(a0 + 90 * k / 8)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    poly(pts, rgb)


def line(x1, y1, x2, y2, w, rgb):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1.0
    px, py = -dy / n * w / 2, dx / n * w / 2
    poly([(x1 + px, y1 + py), (x2 + px, y2 + py),
          (x2 - px, y2 - py), (x1 - px, y1 - py)], rgb)
    ellipse(x1, y1, w / 2, w / 2, rgb)
    ellipse(x2, y2, w / 2, w / 2, rgb)


def blob(cx, cy, pts, rgb):
    """Smooth closed blob through polar (angle_deg, radius) control points."""
    out = []
    m = len(pts)
    for k in range(m):
        a0, r0 = pts[k - 1]
        a1, r1 = pts[k]
        a2, r2 = pts[(k + 1) % m]
        for j in range(10):
            t = j / 10
            r = ((1 - t) ** 2 * r0 + 2 * (1 - t) * t * r1 + t * t * r2)
            a = math.radians(a1 + (a2 - a1 if a2 > a1 else a2 + 360 - a1) * t * 0.5
                             + (a1 - a0 if a1 > a0 else a1 + 360 - a0) * (t - 0.5) * 0.5)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(out, rgb)


FONT = {
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    " ": ["00000"] * 7,
}


def text(x, y, s, px, rgb):
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rrect(cx + gx * px, y + gy * px, px * 1.02, px * 1.02,
                          px * 0.18, rgb)
        cx += px * 6
    return cx - x - px


# palette
INK = (43, 52, 69)
CREAM = (255, 243, 219)
MINT = (126, 211, 196)
MINT_D = (74, 164, 156)
CORAL = (255, 122, 89)
PINK = (255, 166, 166)
GOLD = (222, 154, 74)
GOLD_L = (245, 190, 106)
GOLD_D = (176, 106, 48)
WHITE = (255, 252, 245)
TEAL = (31, 78, 86)


def scene():
    # warm kitchen wall + floor + halo so the pair pops at thumbnail size
    for i in range(16):
        y = i * 56
        poly([(0, y), (1024, y), (1024, y + 57), (0, y + 57)],
             (255 - i * 2, 224 - i * 3, 188 - i * 3))
    ellipse(540, 480, 455, 435, (255, 238, 205))
    poly([(0, 838), (1024, 838), (1024, 1024), (0, 1024)], (64, 145, 143))
    poly([(0, 838), (1024, 838), (1024, 858), (0, 858)], (47, 116, 117))
    ellipse(520, 905, 430, 52, (52, 126, 126))

    # bunting, kept to the very top edge
    for i, c in enumerate([CORAL, MINT, GOLD_L, PINK, MINT, CORAL]):
        x = 600 + i * 72
        poly([(x, 0), (x + 58, 0), (x + 29, 52)], c)

    # tray first so the loaf sits ON it
    line(448, 694, 938, 634, 30, INK)
    line(448, 688, 938, 628, 18, (196, 210, 218))

    # ---- the loaf: huge, golden, leaning a hilarious 38 degrees ----
    # dark outline pass, then body, bubble dome and drooping flat tail
    ellipse(700, 462, 282, 208, GOLD_D, rot=0.62)
    ellipse(578, 330, 158, 126, GOLD_D, rot=0.5)
    ellipse(892, 592, 118, 76, GOLD_D, rot=0.72)
    ellipse(700, 455, 268, 195, GOLD, rot=0.62)
    ellipse(578, 325, 146, 114, GOLD_L, rot=0.5)
    ellipse(888, 586, 106, 65, GOLD, rot=0.72)
    # pale scoring slashes across the dome
    for (x, y) in [(555, 345), (640, 310), (722, 350), (812, 428)]:
        ellipse(x, y, 58, 17, (255, 226, 170), rot=0.85)
        ellipse(x, y, 44, 9, (255, 244, 205), rot=0.85)
    # flour patches + toasted freckles on the crust
    for (x, y, r) in [(520, 415, 34), (650, 520, 28), (800, 520, 24),
                      (610, 300, 22), (905, 560, 18)]:
        ellipse(x, y, r, r * 0.55, (255, 240, 210), rot=0.5)
    for (x, y) in [(560, 470), (700, 430), (760, 560), (640, 585),
                   (845, 470), (505, 360)]:
        ellipse(x, y, 9, 6, GOLD_D, rot=0.6)
    # steam curls + sparkles: fresh from the oven, allegedly perfect
    for (x, y) in [(520, 190), (665, 150), (805, 205)]:
        line(x, y + 55, x - 16, y + 20, 11, (255, 205, 160))
        line(x - 16, y + 20, x + 10, y - 18, 11, (255, 205, 160))
    for (x, y, r) in [(455, 235, 20), (935, 330, 24), (955, 500, 16)]:
        poly([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y),
              (x + r * 0.28, y + r * 0.28), (x, y + r),
              (x - r * 0.28, y + r * 0.28), (x - r, y),
              (x - r * 0.28, y - r * 0.28)], (255, 196, 64))

    # ---- the robot: tiny, earnest, leaning back against the weight ----
    # arms first (behind body edge, hands gripping the tray)
    line(432, 628, 552, 656, 52, INK)
    line(432, 628, 552, 656, 38, MINT)
    line(438, 700, 648, 648, 52, INK)
    line(438, 700, 648, 648, 38, MINT_D)
    ellipse(558, 655, 34, 30, WHITE)
    ellipse(654, 647, 34, 30, WHITE)
    # legs + shoes, knees bent under the load
    line(300, 800, 282, 868, 46, INK)
    line(300, 800, 282, 868, 32, MINT_D)
    line(398, 800, 424, 868, 46, INK)
    line(398, 800, 424, 868, 32, MINT_D)
    ellipse(278, 888, 58, 26, CORAL)
    ellipse(432, 888, 58, 26, CORAL)
    # body
    rrect(218, 540, 238, 278, 72, INK)
    rrect(228, 550, 218, 258, 64, MINT)
    ellipse(337, 735, 82, 62, CREAM)
    # chest screen: the proud claim the loaf contradicts
    rrect(272, 592, 132, 84, 20, TEAL)
    text(284, 612, "100%", 5.2, (140, 255, 205))
    for i, c in enumerate([CORAL, GOLD_L, PINK]):
        ellipse(300 + i * 38, 700, 11, 11, c)
    # head, tilted up toward the loaf in pure pride
    ellipse(335, 438, 158, 132, INK)
    ellipse(335, 432, 148, 122, (232, 248, 240))
    ellipse(182, 445, 30, 42, CORAL)
    ellipse(488, 445, 30, 42, CORAL)
    ellipse(182, 445, 15, 24, GOLD_L)
    ellipse(488, 445, 15, 24, GOLD_L)
    rrect(222, 352, 226, 168, 62, TEAL)
    # big shining eyes looking up-right at the masterpiece
    ellipse(288, 430, 34, 44, WHITE)
    ellipse(388, 430, 34, 44, WHITE)
    ellipse(300, 416, 17, 23, INK)
    ellipse(400, 416, 17, 23, INK)
    ellipse(306, 407, 6, 8, WHITE)
    ellipse(406, 407, 6, 8, WHITE)
    # raised proud brows + open delighted smile
    line(258, 372, 316, 360, 11, WHITE)
    line(362, 360, 420, 372, 11, WHITE)
    ellipse(340, 482, 34, 24, (255, 214, 190))
    ellipse(340, 476, 34, 20, TEAL)
    ellipse(340, 492, 20, 10, PINK)
    ellipse(248, 478, 24, 15, PINK)
    ellipse(432, 478, 24, 15, PINK)
    # floppy chef hat, sliding sideways with the effort
    ellipse(262, 318, 78, 58, INK, rot=-0.25)
    ellipse(355, 288, 92, 66, INK, rot=-0.15)
    ellipse(445, 322, 70, 52, INK, rot=0.2)
    ellipse(262, 312, 70, 50, WHITE, rot=-0.25)
    ellipse(355, 282, 84, 58, WHITE, rot=-0.15)
    ellipse(445, 316, 62, 44, WHITE, rot=0.2)
    poly([(238, 338), (452, 318), (458, 362), (244, 384)], WHITE)
    poly([(238, 338), (452, 318), (454, 336), (240, 356)], (226, 238, 232))

    # flour everywhere: hat, cheek, body, floor -- he really baked this
    for (x, y, r) in [(320, 268, 26), (420, 300, 18), (250, 500, 20),
                      (262, 640, 24), (420, 760, 28), (330, 800, 20)]:
        ellipse(x, y, r, r * 0.6, WHITE, rot=0.4)
    for (x, y, r) in [(150, 900, 70), (560, 930, 90), (830, 905, 76),
                      (350, 950, 60), (700, 960, 54)]:
        ellipse(x, y, r, r * 0.32, (255, 248, 232))
    # one flour handprint on the floor, fingers and all
    ellipse(640, 918, 24, 26, WHITE)
    for dx in (-30, -11, 9, 28):
        ellipse(640 + dx, 880, 9, 17, WHITE)
    # effort sweat drops flying off
    for (x, y) in [(150, 330), (120, 420), (520, 300)]:
        poly([(x, y - 30), (x + 17, y + 12), (x - 17, y + 12)],
             (110, 195, 235))
        ellipse(x, y + 12, 17, 15, (110, 195, 235))

    # speech bubble: the verdict, delivered with total confidence
    poly([(300, 168), (368, 168), (330, 252)], INK)
    poly([(308, 160), (362, 160), (332, 238)], WHITE)
    rrect(38, 42, 428, 128, 44, INK)
    rrect(48, 52, 408, 108, 38, WHITE)
    text(78, 80, "PERFECT!", 7.6, INK)


def main():
    scene()
    # box-downsample 2x -> 1024x1024, then PNG-encode (stdlib only)
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        for x in range(1024):
            i = r0 + 6 * x
            j = r1 + 6 * x
            raw += bytes(((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2,
                          (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2,
                          (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print("wrote", out, len(png), "bytes, 1024x1024")


if __name__ == "__main__":
    main()
