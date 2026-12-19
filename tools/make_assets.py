"""Procedurally draws the original PawPilot golden retriever sprites (right-facing PNGs).
Run: python tools/make_assets.py   (needs Pillow; output committed in assets/dog)."""
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, S = 200, 150, 4
GOLD, DARK, LIGHT, OUT = (226, 168, 62), (184, 124, 34), (246, 216, 144), (112, 72, 18)
NOSE, PINK, MOUTH = (38, 28, 24), (240, 128, 138), (150, 52, 62)
OUTDIR = Path(__file__).resolve().parent.parent / "assets" / "dog"


class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def e(self, cx, cy, rx, ry, fill, outline=OUT, w=1.6):
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill,
                       outline=outline, width=int(w * S) if outline else 0)

    def line(self, pts, width, fill):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=int(width * S), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = width / 2
            self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=OUT)

    def arc(self, box, a0, a1, w=1.6, fill=OUT):
        self.d.arc([v * S for v in box], a0, a1, fill=fill, width=int(w * S))

    def done(self):
        return self.img.resize((W, H), Image.LANCZOS)


def head(c, cx, cy, mouth="closed", eyes="open"):
    c.e(cx - 11, cy + 9, 9, 17, DARK)                       # floppy ear (behind face)
    c.e(cx, cy, 22, 21, GOLD)                                # skull
    c.e(cx + 20, cy + 10, 16, 11, LIGHT)                     # snout
    if mouth == "open":
        c.poly([(cx + 14, cy + 17), (cx + 33, cy + 15), (cx + 28, cy + 33), (cx + 16, cy + 29)], MOUTH)
        c.e(cx + 23, cy + 29, 6, 5, PINK, outline=None)
    elif mouth == "happy":
        c.e(cx + 24, cy + 25, 5, 8, PINK)
        c.arc([cx + 12, cy + 8, cx + 34, cy + 24], 20, 150)
    else:
        c.line([(cx + 17, cy + 17), (cx + 32, cy + 15)], 1.6, OUT)
    c.e(cx + 34, cy + 6, 5.5, 4.5, NOSE, outline=None)       # nose
    if eyes == "open":
        c.e(cx + 8, cy - 4, 3.4, 3.6, NOSE, outline=None)
        c.e(cx + 9, cy - 5.2, 1.1, 1.1, (255, 255, 255), outline=None)
    elif eyes == "happy":
        c.arc([cx + 3, cy - 9, cx + 14, cy + 2], 200, 340, 1.8, NOSE)
    else:
        c.arc([cx + 3, cy - 8, cx + 14, cy + 1], 20, 160, 1.8, NOSE)
    c.e(cx - 6, cy + 12, 8, 15, DARK)                        # ear (front)


def leg(c, hip, foot, color):
    c.line([hip, foot], 13, color)
    c.e(foot[0] + 3, foot[1] + 1, 9, 5.5, color)


def stand(c, phase=None, bounce=0, wag=0.0, mouth="closed", eyes="open", head_dy=0, head_dx=0, recoil=0):
    ox = recoil
    def legs(offset, color, hx, front):
        if phase is None:
            return leg(c, (hx + ox, 100 + bounce), (hx + ox, 133), color)
        sw, lift = math.sin(phase + offset) * 11, max(0, math.cos(phase + offset)) * 6
        leg(c, (hx + ox, 100 + bounce), (hx + sw + ox, 133 - lift), color)
    legs(math.pi, DARK, 128, True); legs(0, DARK, 66, False)                     # far legs
    c.line([(56 + ox, 84 + bounce), (40 + ox, 74 + bounce), (34 + wag + ox, 54 + bounce)], 11, GOLD)  # tail
    c.line([(34 + wag + ox, 56 + bounce), (33 + wag + ox, 49 + bounce)], 8, LIGHT)
    c.e(97 + ox, 92 + bounce, 50, 28, GOLD)                                      # body
    c.e(118 + ox, 100 + bounce, 28, 20, LIGHT, outline=None)                     # chest/belly fluff
    legs(math.pi / 2, GOLD, 124, True); legs(3 * math.pi / 2, GOLD, 70, False)   # near legs
    c.poly([(126 + ox, 84 + bounce), (146 + ox, 58 + bounce + head_dy), (162 + ox, 78 + bounce + head_dy),
            (140 + ox, 104 + bounce)], GOLD)                                     # neck
    head(c, 152 + ox + head_dx, 60 + bounce + head_dy, mouth, eyes)


def sit(i):
    c = Canvas(); wag = [0, 9][i % 2]
    c.line([(46, 124), (30, 134), (20 + wag, 130 - wag * 0.5)], 11, GOLD)
    c.e(74, 108, 31, 27, GOLD)
    c.e(86, 136, 18, 6, DARK)
    c.poly([(80, 96), (118, 54), (142, 66), (124, 120), (92, 128)], GOLD)
    c.e(122, 104, 14, 22, LIGHT, outline=None)
    c.line([(131, 90), (131, 134)], 13, GOLD); c.e(134, 136, 10, 5.5, GOLD)
    head(c, 142, 44, "closed", "open")
    return c.done()


def sleep(i):
    c = Canvas(); ry = 22 + (i % 2) * 2
    c.line([(44, 112), (28, 122), (40, 136)], 11, GOLD)
    c.e(96, 120 - (i % 2), 56, ry, GOLD)
    c.e(70, 134, 20, 7, DARK)
    c.e(152, 142, 16, 6, GOLD); c.e(168, 142, 14, 6, DARK)
    head(c, 148, 112, "closed", "sleep")
    try:
        f = ImageFont.load_default(size=13 * S)
    except TypeError:
        f = ImageFont.load_default()
    c.d.text((166 * S, 62 * S), "z", fill=(90, 110, 170, 255), font=f)
    if i % 2:
        c.d.text((178 * S, 44 * S), "Z", fill=(90, 110, 170, 255), font=f)
    return c.done()


def build():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    frames = {"walk": [], "sit": [], "sleep": [], "bark": [], "happy": []}
    for i in range(4):
        c = Canvas(); stand(c, phase=i * math.pi / 2, bounce=(i % 2), wag=[-5, 0, 5, 0][i]); frames["walk"].append(c.done())
    frames["sit"] = [sit(0), sit(1)]
    frames["sleep"] = [sleep(0), sleep(1)]
    for i in range(2):
        c = Canvas(); stand(c, mouth="open", head_dy=-6 - 3 * i, head_dx=3 * i, recoil=-2 * i)
        for k, r in enumerate((10, 17, 24)):
            if i == 1 or k < 2:
                c.arc([186 - r + 4 * k, 46 - r, 186 + r + 4 * k, 46 + r], -45, 45, 2, (90, 110, 170))
        frames["bark"].append(c.done())
    for i in range(3):
        c = Canvas(); stand(c, bounce=-3 * (i % 2), wag=[-9, 0, 9][i], mouth="happy", eyes="happy"); frames["happy"].append(c.done())
    for name, imgs in frames.items():
        for i, im in enumerate(imgs):
            im.save(OUTDIR / f"{name}_{i}.png")
    sheet = Image.new("RGBA", (W * 4, H * 5), (255, 248, 232, 255))
    for r, (name, imgs) in enumerate(frames.items()):
        for i, im in enumerate(imgs):
            sheet.alpha_composite(im, (i * W, r * H))
    sheet.save(OUTDIR.parent / "contact_sheet.png")
    print("wrote", sum(len(v) for v in frames.values()), "frames")


if __name__ == "__main__":
    build()
