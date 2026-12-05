#!/usr/bin/env python3
"""Draw the Cutest Puppy — a deterministic code-drawn puppy portrait.

One golden-retriever puppy, sitting in a sunlit yard, drawn entirely with
Pillow shapes: no photos, no model calls, no network. Writes a single PNG to
/output/entry.png (or $OUTPUT_DIR/entry.png for local runs).

Deterministic: every random choice comes from random.Random(20261206).
"""
import math
import os
import random
import stat

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W = H = 1024
RNG = random.Random(20261206)

# ---------------------------------------------------------------- palette
SKY_TOP = (147, 199, 235)
SKY_MID = (190, 224, 244)
SKY_LOW = (255, 238, 205)
SUN_CORE = (255, 226, 130)
SUN_HALO = (255, 214, 110)
CLOUD = (255, 255, 255)
FENCE = (176, 128, 82)
FENCE_DARK = (140, 98, 58)
FENCE_LIGHT = (203, 156, 106)
LAWN_TOP = (126, 190, 96)
LAWN_BOT = (74, 148, 66)
FUR = (217, 160, 91)
FUR_DARK = (178, 122, 58)
FUR_DEEP = (146, 96, 44)
FUR_LIGHT = (240, 196, 128)
CREAM = (248, 228, 192)
CREAM_DARK = (232, 204, 158)
EAR_IN = (196, 134, 74)
NOSE = (74, 48, 38)
EYE = (58, 36, 24)
TONGUE = (240, 130, 140)
TONGUE_DARK = (214, 96, 110)
BLUSH = (244, 170, 150)
MUD = (122, 88, 58)
BALL_RED = (214, 64, 52)
BALL_WHITE = (250, 246, 238)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(size, top, mid, bot):
    """Vertical gradient, warm at the bottom."""
    img = Image.new("RGB", size)
    px = img.load()
    h = size[1]
    for y in range(h):
        t = y / (h - 1)
        c = lerp(top, mid, t * 1.6) if t < 0.625 else lerp(mid, bot, (t - 0.625) / 0.375)
        for x in range(size[0]):
            px[x, y] = c
    return img


def soft_ellipse(base, box, fill, blur=18, alpha=255):
    """A blurred ellipse on its own layer, composited back."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=tuple(fill[:3]) + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def blob(draw, cx, cy, rx, ry, fill, outline=None, width=1):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill,
                 outline=outline, width=width)


def petal(draw, cx, cy, angle, length, width, fill):
    """One elongated petal rotated around (cx, cy)."""
    rad = math.radians(angle)
    ex = cx + math.cos(rad) * length
    ey = cy + math.sin(rad) * length
    # draw as a thick line with round caps via a polygon + end circles
    perp = (math.sin(rad), -math.cos(rad))
    hw = width / 2
    pts = [
        (cx - perp[0] * hw * 0.4, cy - perp[1] * hw * 0.4),
        (ex - perp[0] * hw, ey - perp[1] * hw),
        (ex + perp[0] * hw, ey + perp[1] * hw),
        (cx + perp[0] * hw * 0.4, cy + perp[1] * hw * 0.4),
    ]
    draw.polygon(pts, fill=fill)
    draw.ellipse([ex - hw, ey - hw, ex + hw, ey + hw], fill=fill)


def flower(draw, cx, cy, r, petal_fill, center_fill):
    for k in range(6):
        petal(draw, cx, cy, k * 60 + 12, r, r * 0.62, petal_fill)
    blob(draw, cx, cy, r * 0.42, r * 0.42, center_fill)


def grass_blade(draw, x, y, h, lean, col):
    draw.line([(x, y), (x + lean, y - h)], fill=col, width=3)
    draw.line([(x + 2, y), (x + lean + 3, y - h * 0.8)], fill=col, width=2)


def paw_print(draw, cx, cy, s, col, angle=0):
    """Muddy paw print: one pad + four toes, rotated by angle degrees."""
    rad = math.radians(angle)
    def rot(dx, dy):
        return (cx + dx * math.cos(rad) - dy * math.sin(rad),
                cy + dx * math.sin(rad) + dy * math.cos(rad))
    px, py = rot(0, 0)
    blob(draw, px, py, s * 0.55, s * 0.42, col)
    for dx, dy in [(-0.62, -0.55), (-0.22, -0.72), (0.22, -0.72), (0.62, -0.55)]:
        tx, ty = rot(dx * s, dy * s)
        blob(draw, tx, ty, s * 0.2, s * 0.26, col)


def butterfly(draw, cx, cy, s, upper, lower, body_col=(60, 42, 30)):
    """A small butterfly, wings slightly open, seen from above."""
    for sign in (-1, 1):
        # upper wing
        pts = [(cx, cy - s * 0.1),
               (cx + sign * s * 0.95, cy - s * 0.95),
               (cx + sign * s * 1.05, cy - s * 0.15),
               (cx + sign * s * 0.55, cy + s * 0.12)]
        draw.polygon(pts, fill=upper)
        # lower wing
        pts2 = [(cx, cy + s * 0.08),
                (cx + sign * s * 0.7, cy + s * 0.28),
                (cx + sign * s * 0.62, cy + s * 0.85),
                (cx + sign * s * 0.18, cy + s * 0.55)]
        draw.polygon(pts2, fill=lower)
        # wing dots
        draw.ellipse([cx + sign * s * 0.55 - 3, cy - s * 0.55 - 3,
                      cx + sign * s * 0.55 + 3, cy - s * 0.55 + 3],
                     fill=(255, 255, 255))
    draw.ellipse([cx - s * 0.09, cy - s * 0.55, cx + s * 0.09, cy + s * 0.6],
                 fill=body_col)
    # antennae
    draw.line([(cx - 2, cy - s * 0.5), (cx - s * 0.3, cy - s * 0.95)],
              fill=body_col, width=2)
    draw.line([(cx + 2, cy - s * 0.5), (cx + s * 0.3, cy - s * 0.95)],
              fill=body_col, width=2)


def draw_scene():
    img = vgrad((W, H), SKY_TOP, SKY_MID, SKY_LOW).convert("RGBA")
    draw = ImageDraw.Draw(img)

    # ---- sun with glow, top left
    soft_ellipse(img, [30, 30, 260, 260], SUN_HALO, blur=40)
    blob(draw, 145, 145, 62, 62, SUN_CORE)
    blob(draw, 145, 145, 46, 46, (255, 240, 170))
    for k in range(12):
        a = math.radians(k * 30 + 8)
        x1 = 145 + math.cos(a) * 78
        y1 = 145 + math.sin(a) * 78
        x2 = 145 + math.cos(a) * 108
        y2 = 145 + math.sin(a) * 108
        draw.line([(x1, y1), (x2, y2)], fill=(255, 226, 130), width=7)

    # ---- clouds
    for (cx, cy, s) in [(700, 120, 1.0), (880, 210, 0.7), (420, 90, 0.62)]:
        for dx, dy, r in [(-52, 8, 34), (0, -6, 44), (52, 10, 36), (-20, 16, 30),
                          (24, 16, 32)]:
            blob(draw, cx + dx * s, cy + dy * s, r * s, r * s * 0.82, CLOUD)
        draw.rectangle([cx - 86 * s, cy + 6 * s, cx + 88 * s, cy + 34 * s],
                       fill=CLOUD)

    # ---- distant tree line + fence
    for (tx, ty, tr) in [(90, 470, 70), (180, 460, 55), (940, 465, 62),
                         (860, 470, 48)]:
        blob(draw, tx, ty, tr, tr * 0.9, (96, 150, 82))
        blob(draw, tx - tr * 0.5, ty + 10, tr * 0.55, tr * 0.5, (110, 166, 94))
        blob(draw, tx + tr * 0.5, ty + 12, tr * 0.5, tr * 0.45, (88, 140, 76))
    # fence planks
    draw.rectangle([0, 470, W, 640], fill=FENCE_DARK)
    for x in range(0, W + 90, 90):
        draw.rectangle([x, 468, x + 82, 642], fill=FENCE)
        draw.rectangle([x, 468, x + 82, 478], fill=FENCE_LIGHT)
        for gy in range(500, 640, 34):
            draw.line([(x + 8, gy), (x + 74, gy + 6)], fill=FENCE_DARK, width=2)
        blob(draw, x + 41, 500, 4, 4, (60, 44, 30))
        blob(draw, x + 41, 610, 4, 4, (60, 44, 30))
    draw.rectangle([0, 520, W, 540], fill=FENCE_DARK)
    draw.rectangle([0, 588, W, 606], fill=FENCE_DARK)

    # ---- lawn
    lawn = vgrad((W, H - 620), LAWN_TOP, LAWN_TOP, LAWN_BOT).convert("RGBA")
    img.alpha_composite(lawn, (0, 620))
    draw = ImageDraw.Draw(img)
    # lawn shading bands
    for y0, col in [(620, (110, 176, 88)), (760, (88, 162, 74)),
                    (900, (70, 146, 62))]:
        draw.rectangle([0, y0, W, y0 + 26], fill=col + (38,))
    # grass blades
    for _ in range(420):
        x = RNG.randint(8, W - 8)
        y = RNG.randint(640, 1010)
        h = RNG.randint(10, 26)
        lean = RNG.randint(-6, 6)
        col = RNG.choice([(58, 132, 52), (86, 168, 70), (104, 184, 84),
                          (70, 148, 60)])
        grass_blade(draw, x, y, h, lean, col)

    # ---- flowers scattered on the lawn
    flower_spots = [(70, 700, 16, (255, 255, 255), (255, 196, 60)),
                    (150, 940, 14, (255, 255, 255), (255, 196, 60)),
                    (940, 720, 15, (255, 255, 255), (255, 196, 60)),
                    (880, 960, 16, (255, 182, 196), (255, 220, 90)),
                    (60, 830, 13, (255, 182, 196), (255, 220, 90)),
                    (985, 850, 13, (190, 150, 230), (255, 220, 90)),
                    (240, 690, 12, (255, 255, 255), (255, 196, 60)),
                    (770, 690, 12, (255, 182, 196), (255, 220, 90))]
    for cx, cy, r, pf, cf in flower_spots:
        flower(draw, cx, cy, r, pf, cf)
        draw.line([(cx, cy + r * 0.4), (cx + 2, cy + r * 1.6)],
                  fill=(58, 132, 52), width=3)

    # ---- muddy paw-print trail, bottom-left to puppy
    for (px, py, s, a) in [(120, 990, 26, -18), (190, 950, 24, 12),
                           (255, 985, 26, -8), (320, 945, 24, 14),
                           (380, 975, 25, -10), (440, 940, 23, 8)]:
        paw_print(draw, px, py, s, MUD, a)

    # ---- chewed slipper, bottom left
    draw.rounded_rectangle([60, 900, 210, 968], radius=26, fill=(150, 96, 56))
    draw.rounded_rectangle([60, 900, 210, 928], radius=14, fill=(120, 74, 42))
    for bx, by in [(205, 912), (196, 940), (208, 956)]:
        blob(draw, bx, by, 9, 9, (248, 228, 192))
    draw.line([(80, 940), (180, 940)], fill=(120, 74, 42), width=4)
    draw.arc([88, 892, 182, 948], start=195, end=345, fill=(96, 58, 32),
             width=9)  # slipper strap
    blob(draw, 120, 918, 12, 5, (232, 204, 158))

    # ---- red ball, right
    soft_ellipse(img, [800, 880, 990, 990], (40, 60, 30), blur=14, alpha=90)
    blob(draw, 890, 905, 62, 62, BALL_RED)
    draw.arc([828, 843, 952, 967], start=200, end=340, fill=BALL_WHITE, width=16)
    draw.arc([828, 843, 952, 967], start=20, end=160, fill=BALL_WHITE, width=16)
    blob(draw, 868, 878, 16, 10, (255, 255, 255, 200))
    # bone beside the ball
    draw.line([(700, 985), (790, 985)], fill=(250, 244, 228), width=14)
    for bx, by in [(700, 985), (790, 985)]:
        blob(draw, bx - 6, by - 8, 9, 9, (250, 244, 228))
        blob(draw, bx + 6, by + 8, 9, 9, (250, 244, 228))
        blob(draw, bx - 6, by + 8, 9, 9, (250, 244, 228))
        blob(draw, bx + 6, by - 8, 9, 9, (250, 244, 228))

    # ---- soft ground shadow under the puppy
    soft_ellipse(img, [300, 880, 740, 990], (30, 60, 30), blur=22, alpha=110)

    # ============================================================ PUPPY
    # ---- tail (behind body, curled on the grass to the right)
    draw.line([(640, 870), (720, 905), (800, 892), (845, 832)],
              fill=FUR_DARK, width=40)
    draw.line([(640, 870), (720, 905), (800, 892), (845, 832)],
              fill=FUR, width=28)
    blob(draw, 848, 824, 24, 24, FUR_LIGHT)
    blob(draw, 848, 824, 14, 14, CREAM)
    for (x0, y0, x1, y1) in [(700, 886, 692, 872), (760, 896, 754, 880),
                             (810, 872, 818, 856)]:
        draw.line([(x0, y0), (x1, y1)], fill=FUR_LIGHT, width=3)

    # body: sitting haunch
    blob(draw, 520, 760, 165, 150, FUR)
    blob(draw, 520, 700, 130, 110, FUR_LIGHT)  # chest highlight
    blob(draw, 520, 800, 120, 95, CREAM)       # belly / chest patch
    # back shading
    draw.arc([360, 610, 680, 900], start=100, end=260, fill=FUR_DARK, width=10)
    # haunch curve
    draw.arc([380, 700, 560, 940], start=60, end=200, fill=FUR_DEEP, width=6)

    # back legs / haunches
    blob(draw, 400, 850, 62, 52, FUR)
    blob(draw, 640, 850, 62, 52, FUR)
    blob(draw, 400, 862, 46, 34, FUR_LIGHT)
    blob(draw, 640, 862, 46, 34, FUR_LIGHT)

    # front legs
    draw.rounded_rectangle([452, 760, 502, 930], radius=22, fill=FUR)
    draw.rounded_rectangle([538, 760, 588, 930], radius=22, fill=FUR)
    draw.rounded_rectangle([458, 766, 496, 924], radius=18, fill=FUR_LIGHT)
    draw.rounded_rectangle([544, 766, 582, 924], radius=18, fill=FUR_LIGHT)
    # front paws
    blob(draw, 477, 928, 34, 20, CREAM)
    blob(draw, 563, 928, 34, 20, CREAM)
    for px in (477, 563):
        for dx in (-14, 0, 14):
            draw.line([(px + dx, 916), (px + dx, 936)], fill=FUR_DEEP, width=3)
    # muddy toes on the left paw (the mischief!)
    for dx, dy in [(-18, 6), (-6, 10), (8, 8)]:
        blob(draw, 477 + dx, 928 + dy, 5, 4, MUD)

    # ---- head
    # ears first (behind head)
    # left ear (viewer left): long floppy ear, hanging clear of the head
    ear_l = [(352, 420), (306, 520), (312, 640), (356, 700), (404, 660),
             (424, 560), (428, 470)]
    draw.polygon(ear_l, fill=FUR_DARK)
    draw.line(ear_l + [ear_l[0]], fill=FUR_DEEP, width=5, joint="curve")
    draw.polygon([(366, 452), (336, 540), (342, 640), (376, 668), (402, 580),
                  (410, 484)], fill=EAR_IN)
    # right ear
    ear_r = [(688, 420), (734, 520), (728, 640), (684, 700), (636, 660),
             (616, 560), (612, 470)]
    draw.polygon(ear_r, fill=FUR_DARK)
    draw.line(ear_r + [ear_r[0]], fill=FUR_DEEP, width=5, joint="curve")
    draw.polygon([(674, 452), (704, 540), (698, 640), (664, 668), (638, 580),
                  (630, 484)], fill=EAR_IN)
    # ear fur strands
    for x0, y0, x1, y1 in [(318, 600, 304, 648), (330, 660, 322, 696),
                           (722, 600, 736, 648), (710, 660, 718, 696)]:
        draw.line([(x0, y0), (x1, y1)], fill=FUR_DEEP, width=4)

    # head shape
    blob(draw, 520, 500, 168, 150, FUR)
    blob(draw, 520, 470, 150, 120, FUR_LIGHT)  # forehead glow
    # forehead tuft
    for dx, dy, ln in [(-30, -118, 26), (0, -128, 30), (30, -118, 26),
                       (-55, -100, 20), (55, -100, 20)]:
        draw.line([(520 + dx, 500 - 118 + 20), (520 + dx, 500 - 118 + 20 - ln)],
                  fill=FUR_DARK, width=7)
    # cheeks (cream muzzle area)
    blob(draw, 470, 560, 62, 52, CREAM)
    blob(draw, 570, 560, 62, 52, CREAM)
    blob(draw, 520, 575, 78, 48, CREAM)
    # blush
    blob(draw, 400, 545, 26, 16, BLUSH + (170,))
    blob(draw, 640, 545, 26, 16, BLUSH + (170,))

    # ---- eyes: huge, glossy, the aww factor
    for ex in (448, 592):
        # eye white rim / socket shading
        blob(draw, ex, 470, 52, 50, FUR_DARK)
        blob(draw, ex, 470, 47, 45, (255, 244, 226))
        # iris + pupil
        blob(draw, ex, 472, 36, 38, (96, 58, 30))
        blob(draw, ex, 472, 30, 32, EYE)
        blob(draw, ex, 472, 22, 24, (20, 12, 8))
        # big glossy highlights
        blob(draw, ex - 12, 458, 11, 11, (255, 255, 255))
        blob(draw, ex + 12, 484, 5, 5, (255, 255, 255))
        # eyelashes
        for k, (lx, ly) in enumerate([(-30, -30), (-10, -42), (12, -42),
                                      (30, -28)]):
            draw.line([(ex + lx, 470 + ly), (ex + lx * 1.35, 470 + ly * 1.35)],
                      fill=(60, 40, 24), width=4)
        # lower lid line
        draw.arc([ex - 36, 470 - 8, ex + 36, 470 + 52], start=20, end=160,
                 fill=FUR_DEEP, width=4)
    # brow dots
    blob(draw, 448, 408, 10, 6, FUR_DEEP)
    blob(draw, 592, 408, 10, 6, FUR_DEEP)

    # ---- nose + muzzle
    # nose
    draw.polygon([(520, 520), (478, 540), (486, 566), (520, 576),
                  (554, 566), (562, 540)], fill=NOSE)
    blob(draw, 502, 540, 12, 7, (120, 88, 76))
    blob(draw, 500, 536, 5, 3, (255, 255, 255))
    # philtrum + mouth
    draw.line([(520, 576), (520, 596)], fill=FUR_DEEP, width=4)
    draw.arc([470, 580, 520, 626], start=0, end=180, fill=FUR_DEEP, width=5)
    draw.arc([520, 580, 570, 626], start=0, end=180, fill=FUR_DEEP, width=5)
    # tongue, lolling out
    draw.rounded_rectangle([492, 600, 548, 668], radius=24, fill=TONGUE)
    draw.line([(520, 612), (520, 656)], fill=TONGUE_DARK, width=4)
    blob(draw, 508, 652, 8, 5, (255, 200, 205))
    # whisker dots
    for wx, wy in [(452, 560), (440, 576), (588, 560), (600, 576),
                   (462, 590), (578, 590)]:
        blob(draw, wx, wy, 3, 3, FUR_DEEP)

    # ---- butterfly ON the nose (the story beat)
    butterfly(draw, 514, 508, 21, (255, 150, 60), (255, 196, 90))

    # ---- fur texture: stippled strokes over head + body edges
    def fur_strokes(cx, cy, rx, ry, n, cols, r_min=0.55):
        for _ in range(n):
            a = RNG.uniform(0, 2 * math.pi)
            r = math.sqrt(RNG.uniform(r_min, 1.0))
            x = cx + math.cos(a) * rx * r
            y = cy + math.sin(a) * ry * r
            ln = RNG.randint(5, 11)
            ang = RNG.uniform(-0.6, 0.6) + a
            x2 = x + math.cos(ang) * ln
            y2 = y + math.sin(ang) * ln
            draw.line([(x, y), (x2, y2)], fill=RNG.choice(cols), width=2)

    fur_strokes(520, 500, 168, 150, 260, [FUR_DARK, FUR_LIGHT, (200, 142, 76)],
                r_min=0.82)
    fur_strokes(520, 760, 165, 150, 220, [FUR_DARK, FUR_LIGHT, (200, 142, 76)])
    fur_strokes(352, 520, 55, 110, 60, [FUR_DEEP, EAR_IN])
    fur_strokes(688, 520, 55, 110, 60, [FUR_DEEP, EAR_IN])
    # chest fluff
    for _ in range(46):
        x = RNG.randint(430, 610)
        y = RNG.randint(660, 780)
        draw.line([(x, y), (x + RNG.randint(-4, 4), y + RNG.randint(6, 12))],
                  fill=RNG.choice([CREAM_DARK, FUR_LIGHT]), width=2)

    # ---- butterflies in the air
    butterfly(draw, 830, 330, 20, (255, 150, 60), (255, 196, 90))
    butterfly(draw, 210, 300, 16, (150, 120, 230), (196, 160, 250))
    butterfly(draw, 940, 470, 14, (255, 150, 60), (255, 196, 90))

    # ---- speech bubble: "woof!"
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)
    except OSError:
        font = ImageFont.load_default()
    bub = [(700, 330), (760, 300), (880, 300), (920, 330), (920, 390),
           (850, 420), (800, 390), (700, 390)]
    draw.rounded_rectangle([700, 300, 920, 420], radius=28,
                           fill=(255, 255, 255))
    draw.polygon([(760, 415), (720, 460), (800, 418)], fill=(255, 255, 255))
    draw.rounded_rectangle([700, 300, 920, 420], radius=28,
                           outline=(90, 70, 50), width=4)
    draw.text((810, 340), "woof!", fill=(90, 70, 50), font=font, anchor="mm")

    # ---- warm sunlight wash + gentle vignette
    wash = Image.new("RGBA", (W, H), (255, 220, 140, 0))
    wd = ImageDraw.Draw(wash)
    wd.ellipse([-260, -260, 620, 620], fill=(255, 220, 140, 26))
    img.alpha_composite(wash)
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-140, -140, W + 140, H + 140], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(140))
    dark = Image.new("RGBA", (W, H), (30, 20, 10, 255))
    img = Image.composite(img, Image.blend(img, dark, 0.16),
                          vig.point(lambda p: 255 - p))

    return img.convert("RGB")


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    os.umask(0o022)
    img = draw_scene()
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", optimize=True)
    os.chmod(path, 0o644)
    size = os.path.getsize(path)
    print(f"wrote {path}: {img.size[0]}x{img.size[1]}, {size} bytes")
    if size > 1_048_576:
        print("WARNING: over the 1 MiB gate — shrink needed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
