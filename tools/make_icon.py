"""Regenerates assets/logo.png and assets/icon.ico (isometric 'dust cube')."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw(size=512):
    S = size
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # rounded gradient tile
    tile = Image.new("RGBA", (S, S))
    px = tile.load()
    c1, c2 = (38, 28, 74), (16, 14, 30)
    for y in range(S):
        for x in range(S):
            px[x, y] = lerp(c1, c2, (x + y) / (2 * S)) + (255,)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=255)
    img.paste(tile, (0, 0), mask)

    d = ImageDraw.Draw(img)
    cx, cy, r = S / 2, S / 2 + S * 0.02, S * 0.30
    pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (-90, -30, 30, 90, 150, 210)]
    top = [pts[0], pts[1], (cx, cy), pts[5]]
    right = [(cx, cy), pts[1], pts[2], pts[3]]
    left = [pts[5], (cx, cy), pts[3], pts[4]]
    d.polygon(top, fill=(255, 205, 120, 255))
    d.polygon(left, fill=(139, 108, 255, 255))
    d.polygon(right, fill=(240, 168, 74, 255))
    w = max(2, S // 90)
    for poly in (top, left, right):
        d.line(poly + [poly[0]], fill=(20, 16, 36, 255), width=w, joint="curve")
    # sparkle (dust)
    for (x, y, k) in ((0.80, 0.22, 0.035), (0.88, 0.34, 0.02), (0.18, 0.80, 0.025)):
        s = S * k
        d.polygon([(S * x, S * y - s), (S * x + s * .35, S * y - s * .35), (S * x + s, S * y),
                   (S * x + s * .35, S * y + s * .35), (S * x, S * y + s), (S * x - s * .35, S * y + s * .35),
                   (S * x - s, S * y), (S * x - s * .35, S * y - s * .35)], fill=(255, 226, 170, 255))
    return img


big = draw(512)
big.save(OUT / "logo.png")
big.save(OUT / "icon.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("assets written to", OUT)
