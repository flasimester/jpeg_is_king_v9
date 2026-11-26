"""Draws the jpeg_is_king icon (icon.ico + icon.png) with Pillow. Run: python make_icon.py

Design: a midnight squircle with a golden sunburst, a faceted gold crown with gems and "JPG" cut
into a banner under it. Small sizes (16-32 px) use a crown-only version so they stay readable.
"""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

N = 1024
HERE = Path(__file__).resolve().parent
FONTS = ["Poppins-ExtraBold.ttf", "Poppins-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
         "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "Arial Bold.ttf"]
GOLD_HI, GOLD, GOLD_LO, GOLD_DK = (255, 246, 190), (255, 204, 51), (222, 140, 12), (140, 70, 5)


def font(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgradient(w, h, stops):
    """Vertical gradient through [(pos 0..1, colour), ...]."""
    g = Image.new("RGB", (1, h))
    px = g.load()
    assert px is not None
    for y in range(h):
        t = y / max(1, h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                px[0, y] = lerp(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                break
    return g.resize((w, h))


def squircle_mask(size, radius):
    m = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 2 - 1, size * 2 - 1), radius * 2, fill=255)
    return m.resize((size, size), Image.Resampling.LANCZOS)


def backdrop():
    """Deep blue-violet background, bright radial core and a sunburst of rays."""
    S = N
    bg = Image.new("RGB", (S, S))
    px = bg.load()
    assert px is not None
    cx, cy = S / 2, S * 0.46
    far = math.hypot(S, S) * 0.62
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - cx, y - cy) / far
            t = min(1.0, r)
            px[x, y] = lerp((120, 58, 190), (10, 8, 34), t ** 0.7)
    bg = bg.convert("RGBA")
    rays = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    n = 16
    for i in range(n):
        a0 = math.tau * i / n
        a1 = a0 + math.tau / n * 0.5
        R = S * 2
        rd.polygon([(S, S * 0.92), (S + R * math.cos(a0), S * 0.92 + R * math.sin(a0)),
                    (S + R * math.cos(a1), S * 0.92 + R * math.sin(a1))], fill=(255, 205, 80, 46))
    rays = rays.resize((S, S), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(2))
    bg.alpha_composite(rays)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((S * 0.14, S * 0.10, S * 0.86, S * 0.78), fill=(255, 190, 70, 120))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
    return bg


def metal(mask, stops=((0, GOLD_HI), (0.35, GOLD), (0.75, GOLD_LO), (1, GOLD_DK))):
    """Fill the white area of `mask` with a vertical gold gradient."""
    w, h = mask.size
    box = mask.getbbox() or (0, 0, w, h)
    g = Image.new("RGB", (w, h), GOLD_DK)
    band = vgradient(w, box[3] - box[1], list(stops))
    g.paste(band, (0, box[1]))
    out = g.convert("RGBA")
    out.putalpha(mask)
    return out


def crown_layer(S=2):
    """Returns an RGBA crown (about 700 x 520 px at 1x) drawn at S times size and reduced."""
    W, H = 720 * S, 620 * S
    DY = 60
    base_top, base_bot = (400 + DY) * S, (520 + DY) * S
    tips = [(70, 150 + DY), (225, 70 + DY), (360, 20 + DY), (495, 70 + DY), (650, 150 + DY)]  # five points
    valleys = [(150, 310 + DY), (290, 260 + DY), (430, 260 + DY), (570, 310 + DY)]
    pts = [(40 * S, base_top)]
    for i, tp in enumerate(tips):
        pts.append((tp[0] * S, tp[1] * S))
        if i < len(valleys):
            pts.append((valleys[i][0] * S, valleys[i][1] * S))
    pts.append((680 * S, base_top))
    body = Image.new("L", (W, H), 0)
    ImageDraw.Draw(body).polygon(pts, fill=255)
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rounded_rectangle((20 * S, base_top - 20 * S, 700 * S, base_bot), 46 * S, fill=255)
    shape = ImageChops.lighter(body, band)

    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # dark outline (thickened silhouette) for contrast on any background
    outline = shape.filter(ImageFilter.MaxFilter(2 * 9 * S + 1)) if S == 1 else shape.resize((W // 2, H // 2)).filter(
        ImageFilter.MaxFilter(19)).resize((W, H))
    ol = Image.new("RGBA", (W, H), (70, 28, 0, 255))
    ol.putalpha(outline)
    im.alpha_composite(ol)
    im.alpha_composite(metal(shape))
    fac = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fac)
    for i, (tx, ty) in enumerate(tips):
        lv = valleys[i - 1] if i > 0 else (40, base_top // S)
        rv = valleys[i] if i < len(valleys) else (680, base_top // S)
        d.polygon([(tx * S, ty * S), (lv[0] * S, lv[1] * S), (tx * S, base_top)], fill=(255, 245, 190, 80))
        d.polygon([(tx * S, ty * S), (rv[0] * S, rv[1] * S), (tx * S, base_top)], fill=(140, 60, 0, 70))
    fac.putalpha(ImageChops.multiply(fac.split()[3], shape))
    im.alpha_composite(fac)
    d = ImageDraw.Draw(im)
    # band: highlight strip, rim and rivets
    d.rounded_rectangle((34 * S, base_top + 4 * S, 686 * S, base_top + 34 * S), 14 * S, fill=(255, 250, 215, 190))
    d.rounded_rectangle((20 * S, base_bot - 26 * S, 700 * S, base_bot), 22 * S, fill=(150, 72, 4, 150))
    # tip orbs
    for (tx, ty), r, col in zip(tips, (30, 34, 44, 34, 30), ((80, 160, 255), (80, 220, 130), (255, 70, 80), (80, 220, 130), (80, 160, 255))):
        d.ellipse(((tx - r - 7) * S, (ty - r - 7) * S, (tx + r + 7) * S, (ty + r + 7) * S), fill=(70, 28, 0, 255))
        d.ellipse(((tx - r) * S, (ty - r) * S, (tx + r) * S, (ty + r) * S), fill=GOLD_LO + (255,))
        d.ellipse(((tx - r + 8) * S, (ty - r + 8) * S, (tx + r - 8) * S, (ty + r - 8) * S), fill=col + (255,))
        d.ellipse(((tx - r * 0.55) * S, (ty - r * 0.6) * S, (tx - r * 0.1) * S, (ty - r * 0.15) * S), fill=(255, 255, 255, 190))
    return im.resize((W // S, H // S), Image.Resampling.LANCZOS)


def sparkle(d, cx, cy, r, col=(255, 255, 255, 255)):
    pts = []
    for k in range(8):
        a = math.radians(45 * k)
        rr = r if k % 2 == 0 else r * 0.16
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)


def banner_text(text, f, box_w):
    """Gold letters with a dark outline, centred in a layer of width box_w."""
    h = int(f.size * 1.5)
    lay = Image.new("RGBA", (box_w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    b = d.textbbox((0, 0), text, font=f)
    x, y = (box_w - (b[2] - b[0])) // 2 - b[0], (h - (b[3] - b[1])) // 2 - b[1]
    d.text((x, y), text, font=f, fill=(60, 20, 0, 255), stroke_width=14, stroke_fill=(60, 20, 0, 255))
    mask = Image.new("L", (box_w, h), 0)
    ImageDraw.Draw(mask).text((x, y), text, font=f, fill=255)
    lay.alpha_composite(metal(mask, ((0, (255, 252, 225)), (0.5, GOLD), (1, GOLD_LO))))
    return lay


def build(with_text: bool = True) -> Image.Image:
    bg = backdrop()
    crown = crown_layer()
    if with_text:
        scale, top = 0.9, 70
    else:
        scale, top = 1.12, 130
    crown = crown.resize((int(crown.width * scale), int(crown.height * scale)), Image.Resampling.LANCZOS)
    cx = (N - crown.width) // 2
    # soft glow behind the crown, then a drop shadow, then the crown itself
    glow = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    glow.paste((255, 190, 60, 70), (cx, top, cx + crown.width, top + crown.height), mask=crown.split()[3])
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(46)))
    sh = Image.new("RGBA", crown.size, (0, 0, 0, 0))
    sh.paste((10, 0, 30, 170), mask=crown.split()[3])
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)), (cx, top + 24))
    bg.alpha_composite(crown, (cx, top))

    if with_text:
        f = font(250)
        t = banner_text("JPG", f, N)
        bg.alpha_composite(t, (0, 690))
    sp = Image.new("RGBA", (N * 2, N * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sp)
    spark = ((120, 190, 62), (905, 150, 80), (870, 560, 44), (150, 520, 36)) if with_text else ((120, 170, 70), (900, 160, 80))
    for x, y, r in spark:
        sparkle(sd, x * 2, y * 2, r * 2)
    bg.alpha_composite(sp.resize((N, N), Image.Resampling.LANCZOS))

    # glassy rim and top sheen
    rim = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle((6, 6, N - 7, N - 7), int(N * 0.225) - 4, outline=(255, 222, 130, 210), width=8)
    bg.alpha_composite(rim)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(bg, mask=squircle_mask(N, int(N * 0.225)))
    return out


if __name__ == "__main__":
    full, small = build(True), build(False)
    full.save(HERE / "icon.png")
    ico = []
    for s in (256, 128, 64, 48, 32, 24, 16):
        src = small if s <= 32 else full
        ico.append(src.resize((s, s), Image.Resampling.LANCZOS))
    ico[0].save(HERE / "icon.ico", sizes=[(i.width, i.height) for i in ico], append_images=ico[1:])
    print("wrote icon.png and icon.ico", [i.width for i in ico])
