#!/usr/bin/env python3
"""One 1024x1024 picture: a cat working the night shift as the cashier
of a convenience store. Pure standard library, fully deterministic:
the scene is drawn procedurally (supersampled 2x, then box-downsampled)
and written as a PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).

The joke in one glance: a small orange cat, name tag reading MANAGER,
sits behind the till at 3 a.m. with one paw on the scanner, half asleep,
deadpanning "next." at nobody. Shelves of snacks, a dark window with a
neon OPEN sign and a wall clock stuck on 3:00 sell the setting.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor for smooth edges
CW, CH = W * SS, H * SS     # canvas size

# ---------------------------------------------------------------- palette
NAVY    = (18, 28, 54)
WALL    = (27, 58, 74)
WALL_D  = (20, 44, 58)
TEAL    = (16, 122, 122)
TEAL_D  = (11, 88, 92)
CREAM   = (250, 238, 205)
AMBER   = (255, 183, 71)
RED     = (226, 72, 61)
PINK    = (244, 143, 160)
ORANGE  = (240, 144, 52)
ORANGE_D = (199, 104, 32)
ORANGE_L = (252, 190, 110)
INK     = (26, 24, 38)
WHITE   = (252, 250, 244)
GREY    = (148, 158, 168)
GREY_D  = (84, 94, 108)
GREEN   = (86, 178, 110)
BLUE    = (72, 140, 220)
PURPLE  = (146, 108, 206)
YELLOW  = (250, 205, 70)

canvas = bytearray(CW * CH * 3)


def _span(y, x1, x2, color):
    """Fill one horizontal run of canvas pixels (canvas coordinates)."""
    if y < 0 or y >= CH:
        return
    x1 = max(0, x1)
    x2 = min(CW - 1, x2)
    if x2 < x1:
        return
    i = (y * CW + x1) * 3
    canvas[i:i + (x2 - x1 + 1) * 3] = bytes(color) * (x2 - x1 + 1)


def rect(x, y, w, h, color):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, color)


def rrect(x, y, w, h, r, color):
    """Rounded rectangle (image coordinates)."""
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
    r = int(r * SS)
    for yy in range(y0, y1 + 1):
        dy = 0
        if yy < y0 + r:
            dy = y0 + r - yy
        elif yy > y1 - r:
            dy = yy - (y1 - r)
        inset = 0
        if dy:
            inset = r - int(math.sqrt(max(0, r * r - dy * dy)))
        _span(yy, x0 + inset, x1 - inset, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def poly(points, color):
    """Filled polygon via scanline edge intersections."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), color)


def line(x1, y1, x2, y2, width, color):
    """Thick line: a quad plus round caps."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, width / 2, color)
    circle(x2, y2, width / 2, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    """Elliptical arc stroke, angles in degrees (0 = east, clockwise)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


# ------------------------------------------------------------------- font
# Tiny 5x7 bitmap font, one string per row, '#' = ink.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    " ": ["....."] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def text(x, y, s, scale, color, align="left"):
    """Draw bitmap text; (x, y) is the top-left unless align centers it."""
    s = s.upper()
    if align == "center":
        x -= text_width(s, scale) / 2
    elif align == "right":
        x -= text_width(s, scale)
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, px in enumerate(row):
                if px == "#":
                    rect(cx + col_i * scale, y + row_i * scale,
                         scale, scale, color)
        cx += 6 * scale


# ------------------------------------------------------------------ scene
SNACK_COLORS = [RED, YELLOW, GREEN, BLUE, PURPLE, PINK, AMBER, TEAL]


def snack_packet(x, y, w, h, color, seed):
    """One crinkly snack bag / box on a shelf."""
    rrect(x, y, w, h, 5, color)
    rect(x, y, w, 7, INK)                    # sealed top edge
    ellipse(x + w / 2, y + h * 0.52, w * 0.30, h * 0.24, WHITE)
    circle(x + w / 2, y + h * 0.52, min(w, h) * 0.13,
           SNACK_COLORS[(seed + 3) % len(SNACK_COLORS)])
    rect(x + 5, y + h - 12, w - 10, 4, WHITE)


def bottle(x, y, w, h, color):
    rrect(x, y + 14, w, h - 14, 7, color)
    rect(x + w * 0.32, y + 4, w * 0.36, 14, color)
    rect(x + w * 0.28, y, w * 0.44, 7, RED)
    rect(x + 3, y + h * 0.45, w - 6, h * 0.30, WHITE)


def can(x, y, w, h, color):
    rrect(x, y, w, h, 5, color)
    ellipse(x + w / 2, y + 5, w / 2, 6, GREY)
    rect(x + 3, y + h * 0.38, w - 6, h * 0.26, WHITE)


def shelf_unit(x, y, w, rows, kind, seed0):
    """A stocked shelving unit: frame, boards, rows of goods, price tags."""
    row_h = 118
    rrect(x - 8, y - 10, w + 16, rows * row_h + 26, 10, WALL_D)
    for r in range(rows):
        top = y + r * row_h
        n = max(3, int(w // 62))
        for i in range(n):
            ix = x + 8 + i * (w - 16) / n
            iw = (w - 16) / n - 10
            color = SNACK_COLORS[(seed0 + r * 3 + i) % len(SNACK_COLORS)]
            if kind == "snacks":
                snack_packet(ix, top + 16, iw, 78, color, seed0 + i + r)
            elif kind == "drinks":
                bottle(ix + 4, top + 8, iw - 8, 88, color)
            else:
                can(ix + 3, top + 26, iw - 6, 68, color)
        rect(x - 4, top + 96, w + 8, 12, (122, 84, 52))   # wooden board
        for i in range(3):                                # price tags
            tx = x + 16 + i * (w - 60) / 2
            rrect(tx, top + 108, 44, 16, 3, YELLOW)
            rect(tx + 7, top + 114, 30, 4, INK)


def draw_background():
    # Wall with a soft vertical falloff, warm pool of light in the middle.
    for yy in range(0, 1024, 8):
        t = yy / 1024
        rect(0, yy, 1024, 8,
             tuple(int(WALL[i] * (1 - 0.35 * t)) for i in range(3)))
    ellipse(512, 470, 470, 420, (44, 88, 96))
    ellipse(512, 470, 350, 320, (56, 104, 108))

    # Hanging store sign across the top.
    rect(0, 0, 1024, 104, NAVY)
    rect(0, 104, 1024, 8, AMBER)
    circle(70, 52, 30, AMBER)
    circle(70, 52, 24, NAVY)                 # crescent moon logo
    circle(84, 44, 20, NAVY)
    text(122, 26, "NIGHT MART", 7, AMBER)
    text(990, 34, "24H", 6, PINK, align="right")

    # Stocked shelves left and right; a low snack shelf behind the cat.
    shelf_unit(36, 150, 300, 3, "snacks", 0)
    shelf_unit(700, 438, 288, 2, "drinks", 2)

    # Dark window, top right: night sky, moon, stars, neon OPEN.
    rrect(706, 132, 282, 272, 14, INK)
    rrect(718, 144, 258, 248, 10, (13, 22, 52))
    for sx, sy in [(750, 180), (820, 165), (905, 190), (780, 235),
                   (940, 250), (860, 300), (745, 320), (920, 345)]:
        circle(sx, sy, 3, WHITE)
    circle(928, 196, 30, CREAM)              # moon
    circle(914, 186, 26, (13, 22, 52))
    rect(841, 144, 8, 248, INK)              # window mullion
    # Neon OPEN sign hanging in the window, with a soft glow.
    for grow, col in [(16, (90, 30, 60)), (9, (150, 44, 84))]:
        rrect(748 - grow, 258 - grow, 196 + 2 * grow, 84 + 2 * grow,
              22, col)
    rrect(748, 258, 196, 84, 18, (30, 16, 44))
    text(846, 276, "OPEN", 7, (255, 110, 170), align="center")
    line(770, 258, 752, 226, 4, GREY_D)
    line(922, 258, 940, 226, 4, GREY_D)

    # Wall clock reading exactly 3:00.
    circle(512, 212, 56, INK)
    circle(512, 212, 48, WHITE)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        circle(512 + 39 * math.sin(rad), 212 - 39 * math.cos(rad), 3, INK)
    line(512, 212, 512, 178, 7, INK)         # minute hand up
    line(512, 212, 542, 212, 9, RED)         # hour hand on 3
    circle(512, 212, 6, INK)



def draw_cat():
    cx = 500
    # Body in a teal uniform shirt behind the counter.
    poly([(cx - 158, 720), (cx - 136, 572), (cx - 62, 536),
          (cx + 62, 536), (cx + 136, 572), (cx + 158, 720)], TEAL)
    poly([(cx - 158, 720), (cx - 136, 572), (cx - 110, 560),
          (cx - 110, 720)], TEAL_D)
    # Collar.
    poly([(cx - 54, 540), (cx, 596), (cx + 54, 540),
          (cx + 32, 530), (cx, 566), (cx - 32, 530)], CREAM)
    # Name tag front and centre: the tiny cat is, of course, the MANAGER.
    rrect(cx - 92, 608, 184, 54, 8, INK)
    rrect(cx - 88, 612, 176, 46, 6, WHITE)
    circle(cx - 66, 635, 11, ORANGE)
    poly([(cx - 75, 629), (cx - 73, 618), (cx - 66, 626)], ORANGE)
    poly([(cx - 57, 629), (cx - 59, 618), (cx - 64, 626)], ORANGE)
    text(cx - 46, 624, "MANAGER", 3, INK)
    circle(cx, 688, 7, AMBER)

    # Ears with pink inners.
    for sgn in (-1, 1):
        ex = cx + sgn * 128
        poly([(ex - 62, 372), (ex + sgn * 34, 238), (ex + 66, 354)], INK)
        poly([(ex - 52, 366), (ex + sgn * 30, 258), (ex + 54, 350)], ORANGE)
        poly([(ex - 26, 354), (ex + sgn * 22, 288), (ex + 30, 342)], PINK)

    # Head: big, round, unimpressed.
    ellipse(cx, 434, 192, 158, INK)
    ellipse(cx, 434, 182, 148, ORANGE)
    # Forehead and cheek stripes.
    for dx, tilt in [(-58, -14), (0, 0), (58, 14)]:
        line(cx + dx, 292, cx + dx + tilt, 334, 15, ORANGE_D)
    for sgn in (-1, 1):
        line(cx + sgn * 164, 442, cx + sgn * 124, 454, 13, ORANGE_D)
        line(cx + sgn * 160, 486, cx + sgn * 122, 490, 13, ORANGE_D)
    # Cream muzzle and chin.
    ellipse(cx, 512, 100, 68, ORANGE_L)
    ellipse(cx, 500, 80, 52, CREAM)

    # Half-closed sleepy eyes under heavy lids, flat brows.
    for sgn in (-1, 1):
        ex = cx + sgn * 78
        ellipse(ex, 424, 34, 30, WHITE)
        ellipse(ex, 432, 15, 20, INK)        # pupil sinking down
        circle(ex + 5, 424, 5, WHITE)
        # Heavy eyelid covering the top half.
        poly([(ex - 38, 390), (ex + 38, 390), (ex + 38, 424),
              (ex - 38, 424)], ORANGE)
        arc(ex, 424, 36, 30, 180, 360, 7, INK)
        line(ex - 40, 386, ex + 40, 386, 10, ORANGE_D)   # flat brow
        # Under-eye tiredness lines.
        arc(ex, 442, 30, 22, 25, 155, 5, ORANGE_D)

    # Nose and a small deadpan mouth.
    poly([(cx - 18, 484), (cx + 18, 484), (cx, 506)], PINK)
    arc(cx - 17, 504, 18, 14, 10, 160, 6, INK)
    arc(cx + 17, 504, 18, 14, 20, 170, 6, INK)
    # Whiskers.
    for sgn in (-1, 1):
        for dy, tilt in [(-16, -12), (2, 0), (20, 12)]:
            line(cx + sgn * 90, 496 + dy,
                 cx + sgn * 192, 496 + dy + tilt, 5, WHITE)
    # Blush of exhaustion.
    ellipse(cx - 124, 494, 30, 16, (246, 160, 110))
    ellipse(cx + 124, 494, 30, 16, (246, 160, 110))

    # Deadpan speech bubble.
    poly([(286, 286), (356, 336), (272, 348)], WHITE)
    ellipse(208, 262, 122, 68, INK)
    ellipse(208, 262, 114, 60, WHITE)
    text(208, 240, "NEXT.", 6, INK, align="center")



def draw_arms():
    """Drawn after the counter so the paws rest on top of it."""
    cx = 500
    # Left paw resting on the counter, right arm stretched to the scanner.
    line(cx - 132, 624, 380, 698, 56, TEAL)       # sleeve
    line(396, 686, 360, 714, 44, ORANGE)
    ellipse(350, 720, 52, 29, ORANGE)
    for dx in (-28, 0, 28):
        line(350 + dx, 704, 350 + dx, 726, 5, ORANGE_D)
    line(cx + 124, 612, 706, 652, 56, TEAL)       # sleeve to scanner
    line(696, 650, 782, 634, 36, ORANGE)          # forearm onto the tin


def draw_counter():
    # Counter top slab and front panel.
    rect(0, 736, 1024, 288, TEAL_D)
    rect(0, 736, 1024, 26, RED)
    for x in range(0, 1024, 128):            # front panel slats
        rect(x, 762, 6, 262, (9, 70, 74))
    rrect(0, 700, 1024, 44, 10, (232, 214, 178))
    rect(0, 700, 1024, 10, (248, 236, 205))
    # Plaque on the front: the manager's one rule.
    rrect(262, 806, 500, 132, 16, INK)
    rrect(270, 814, 484, 116, 12, CREAM)
    text(512, 834, "EXACT CHANGE", 5, INK, align="center")
    text(512, 880, "ONLY.", 5, RED, align="center")
    # Paw-print stickers either side of the plaque.
    for px in (150, 874):
        ellipse(px, 884, 34, 28, AMBER)
        for dx, dy in [(-38, -34), (-13, -46), (13, -46), (38, -34)]:
            ellipse(px + dx, 884 + dy, 13, 17, AMBER)
    # Barcode sticker, bottom left: even the counter is inventory.
    rrect(56, 952, 150, 52, 6, WHITE)
    bx = 68
    for wbar in (4, 2, 6, 2, 3, 7, 2, 4, 2, 6, 3, 2, 5):
        rect(bx, 960, wbar, 30, INK)
        bx += wbar + 5
    text(988, 968, "EST. 3AM", 4, CREAM, align="right")


def draw_till_and_scanner():
    # --- Cash register on the left, receipt curling out of the top.
    poly([(144, 468), (202, 468), (212, 640), (134, 640)], INK)
    poly([(148, 472), (198, 472), (208, 640), (138, 640)], WHITE)
    for i in range(9):
        rect(152 + i, 488 + i * 16, 38, 5, GREY)
    rrect(84, 560, 236, 150, 16, INK)
    rrect(94, 570, 216, 130, 12, GREY_D)
    rrect(112, 586, 180, 62, 8, (16, 40, 34))          # display
    text(202, 596, "TOTAL", 3, GREEN, align="center")
    text(202, 620, "$3.00", 4, (140, 255, 170), align="center")
    for r in range(2):                                  # keypad
        for c in range(6):
            col = AMBER if (r, c) == (1, 5) else CREAM
            rrect(116 + c * 32, 658 + r * 24, 24, 17, 4, col)
    rect(84, 700, 236, 14, INK)

    # --- Flat scanner plate on the right with red laser lines.
    poly([(682, 714), (936, 714), (962, 752), (656, 752)], INK)
    poly([(700, 720), (920, 720), (940, 746), (680, 746)], (52, 60, 84))
    for lx in (730, 780, 830, 880):
        line(lx, 722, lx - 14, 744, 5, (255, 70, 70))

    # --- The item being scanned: a tin of tuna, barcode facing out.
    rrect(764, 632, 112, 84, 10, INK)
    rrect(770, 638, 100, 72, 8, BLUE)
    ellipse(820, 644, 50, 12, GREY)
    ellipse(820, 644, 38, 8, (196, 206, 216))
    # Fish silhouette on the label.
    ellipse(806, 678, 26, 14, WHITE)
    poly([(828, 678), (848, 664), (848, 692)], WHITE)
    circle(792, 674, 4, BLUE)
    # Barcode strip the paw is pressing it through.
    rrect(776, 694, 88, 20, 3, WHITE)
    bx = 782
    for wbar in (3, 2, 5, 2, 4, 2, 6, 2, 3, 5, 2, 4):
        rect(bx, 697, wbar, 14, INK)
        bx += wbar + 4
    # Red scan glow across the tin.
    line(758, 700, 884, 686, 6, (255, 70, 70))
    line(758, 712, 884, 700, 4, (255, 120, 120))

    # --- The manager's paw planted firmly on top of the tin.
    ellipse(812, 630, 52, 31, INK)
    ellipse(812, 628, 46, 26, ORANGE)
    for dx in (-32, -11, 11, 32):
        line(812 + dx, 608, 812 + dx, 634, 5, ORANGE_D)
    ellipse(812, 640, 20, 11, PINK)          # paw pad

    # --- Seventh coffee of the shift, far left of the counter.
    for sx in (36, 56):
        line(sx, 606, sx - 5, 588, 5, GREY)
        line(sx - 5, 588, sx + 4, 572, 5, GREY)
    poly([(16, 624), (76, 624), (68, 716), (24, 716)], WHITE)
    rect(12, 612, 68, 14, GREY_D)
    poly([(20, 656), (72, 656), (69, 692), (23, 692)], AMBER)
    text(46, 662, "7", 4, INK, align="center")


def draw_scene():
    draw_background()
    draw_cat()
    draw_counter()
    draw_till_and_scanner()
    draw_arms()
    # The paw on the tin must sit over the arm's end: redraw its top.
    ellipse(812, 628, 46, 26, ORANGE)
    for dx in (-32, -11, 11, 32):
        line(812 + dx, 608, 812 + dx, 634, 5, ORANGE_D)
    ellipse(812, 640, 20, 11, PINK)


# ------------------------------------------------------------------- output
def downsample():
    """Box-average the supersampled canvas down to 1024x1024 RGB bytes."""
    out = bytearray(W * H * 3)
    for y in range(H):
        src_row = y * SS * CW * 3
        dst_row = y * W * 3
        for x in range(W):
            i = src_row + x * SS * 3
            j = dst_row + x * 3
            for c in range(3):
                total = (canvas[i + c] + canvas[i + 3 + c]
                         + canvas[i + CW * 3 + c]
                         + canvas[i + CW * 3 + 3 + c])
                out[j + c] = total // 4
    return bytes(out)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(raw, 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_scene()
    rgb = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rgb)
    except OSError:
        path = os.path.join(os.getcwd(), "entry.png")
        size = write_png(path, rgb)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
