"""Start-up animation: format chips are charged into a vortex, a giant crown crashes down on them,
the room explodes in gold and "JPEG IS KING" slams in letter by letter.

`Scene` draws everything from a single time value (milliseconds), so it can be tested without a
window. `run_splash` plays it inside the main window (a full-window cover that slides away).
"""
from __future__ import annotations

import math
import random
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

W, H = 760, 420            # design size; the scene scales to whatever the real window is
DURATION = 3900            # ms, including the final curtain
FADE_START = 3500
T_FALL, T_IMPACT = 950, 1250
T_LETTERS = 1650

BG = (15, 17, 21)
GOLD = (255, 200, 40)
GOLD_L = (255, 236, 150)
PURPLE = (124, 58, 200)
MUTED = (154, 163, 181)
WHITE = (255, 255, 255)
CHIPS = (("RAW", (239, 68, 68)), ("HEIC", (249, 115, 22)), ("PNG", (34, 197, 94)),
         ("TIFF", (6, 182, 212)), ("DNG", (139, 92, 246)), ("MOV", (236, 72, 153)))
CHIP_W, CHIP_H = 138, 58
ANGLE = math.radians(28)
TITLE = "JPEG IS KING"
FONT_FILES = ["Poppins-ExtraBold.ttf", "Poppins-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
              "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
LOGO_STEPS = (0.9, 1.0, 1.08, 1.16, 1.24, 1.34, 1.46, 1.6, 1.8)


def hexc(c) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in c)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out(t: float) -> float:
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in(t: float) -> float:
    t = clamp01(t)
    return t * t


def ease_back(t: float) -> float:
    t = clamp01(t) - 1
    return 1 + 2.7 * t ** 3 + 1.7 * t ** 2


def _font(size: int):
    for f in FONT_FILES:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_chip(label: str, color, k: float) -> Image.Image:
    """Rounded 'format badge' rendered at 3x then reduced, for smooth edges."""
    w, h, ss = int(CHIP_W * k), int(CHIP_H * k), 3
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    light = tuple(min(255, c + 40) for c in color) + (255,)
    d.rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), 14 * k * ss, fill=color + (255,))
    d.rounded_rectangle((0, 0, w * ss - 1, h * ss * 0.5), 14 * k * ss, fill=light)
    d.rectangle((0, h * ss * 0.3, w * ss, h * ss * 0.5), fill=light)
    d.rounded_rectangle((0, h * ss * 0.5, w * ss - 1, h * ss - 1), 14 * k * ss, fill=color + (255,))
    d.rectangle((0, h * ss * 0.5, w * ss, h * ss * 0.7), fill=color + (255,))
    f = _font(int(26 * k * ss))
    box = d.textbbox((0, 0), label, font=f)
    d.text(((w * ss - (box[2] - box[0])) / 2 - box[0], (h * ss - (box[3] - box[1])) / 2 - box[1]),
           label, font=f, fill="white")
    return im.resize((w, h), Image.Resampling.LANCZOS)


def split_halves(chip: Image.Image, dx: float, dy: float, nx: float, ny: float):
    """Cut a chip along the line through its centre with direction (dx,dy); returns (side +n, side -n)."""
    w, h = chip.size
    cx, cy, L = w / 2, h / 2, max(w, h) * 2
    out = []
    for sgn in (1, -1):
        m = Image.new("L", chip.size, 0)
        ImageDraw.Draw(m).polygon([(cx - dx * L, cy - dy * L), (cx + dx * L, cy + dy * L),
                                   (cx + dx * L + sgn * nx * L, cy + dy * L + sgn * ny * L),
                                   (cx - dx * L + sgn * nx * L, cy - dy * L + sgn * ny * L)], fill=255)
        half = chip.copy()
        half.putalpha(ImageChops.multiply(half.split()[3], m))
        out.append(half)
    return out


def make_letter(ch: str, f, white: bool) -> tuple[Image.Image, float]:
    """One title letter: gold metal fill (or flash-white) with a dark outline. Returns (image, advance)."""
    adv = f.getlength(ch)
    pad = int(f.size * 0.22)
    w, h = int(adv) + 2 * pad, int(f.size * 1.5)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((pad, h * 0.1), ch, font=f, fill=(60, 20, 0, 255), stroke_width=max(2, f.size // 9), stroke_fill=(60, 20, 0, 255))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((pad, h * 0.1), ch, font=f, fill=255)
    fill = Image.new("RGBA", (w, h), WHITE + (255,))
    if not white:
        px = fill.load()
        assert px is not None
        top, bot = int(h * 0.1), int(h * 0.1 + f.size * 1.0)
        for y in range(h):
            t = clamp01((y - top) / max(1, bot - top))
            col = lerp((255, 250, 215), GOLD, t * 1.6) if t < 0.62 else lerp(GOLD, (222, 140, 12), (t - 0.62) / 0.38)
            for x in range(w):
                px[x, y] = tuple(int(v) for v in col) + (255,)
    fill.putalpha(mask)
    lay.alpha_composite(fill)
    return lay, adv


class Scene:
    def __init__(self, canvas, photo, k: float | None, icon_path: Path | None, family: str = "Segoe UI",
                 bg=BG, seed: int = 7, size: tuple[float, float] | None = None):
        """canvas: tk.Canvas-like; photo: ImageTk.PhotoImage-like factory; size: the canvas size in pixels
        (the scene is scaled up to fill it); k: pixel scale, derived from size when None."""
        cw, ch = size if size else (W * (k or 1.0), H * (k or 1.0))
        if k is None:
            k = min(cw / W, ch / H)
        self.cw, self.ch = cw, ch
        self.fill = max(1.0, math.hypot(cw, ch) / math.hypot(W * k, H * k))  # effects reach the corners
        self.c, self.k, self.fam, self.bg = canvas, k, family, bg
        self.C = (cw / 2, ch * 200 / 420)
        self.reach = math.hypot(cw, ch) / 2 * 1.08  # centre -> beyond the farthest corner
        self._cache: dict = {}
        self.d = (math.cos(ANGLE), -math.sin(ANGLE))
        self.n = (math.sin(ANGLE), math.cos(ANGLE))
        rnd = random.Random(seed)
        c = canvas
        hb = hexc(bg)
        kl = min(k, 2.6)  # logo bitmaps are capped so 4K screens do not need huge images

        # --- back to front -------------------------------------------------
        self.flash = c.create_rectangle(0, 0, cw, ch, fill=hb, outline="")
        self.burst = [c.create_polygon(0, 0, 0, 0, 0, 0, fill=hb, outline="", state="hidden") for _ in range(14)]
        self.streaks = [(c.create_line(0, 0, 0, 0, fill=hb, width=2 * k, state="hidden", capstyle="round"),
                         rnd.uniform(0, math.tau), rnd.random(), rnd.uniform(0.6, 1.4)) for _ in range(30)]
        self.halo_r = tuple(370 - 24 * i for i in range(14))  # 370 .. 58, drawn big to small
        self.halo_a = tuple(0.05 + 0.55 * (i / 13) ** 1.6 for i in range(14))
        self.halo = [c.create_oval(0, 0, 0, 0, fill=hb, outline="", state="hidden") for _ in self.halo_r]
        self.rings = [c.create_oval(0, 0, 0, 0, outline=hb, width=2, state="hidden") for _ in range(4)]
        self.rays = [c.create_line(0, 0, 0, 0, fill=hb, width=3 * k, state="hidden", capstyle="round") for _ in range(20)]
        self.parts = []
        for _ in range(70):
            ang, sp = rnd.uniform(0, math.tau), rnd.uniform(160, 680)
            self.parts.append((c.create_oval(0, 0, 0, 0, fill=hb, outline="", state="hidden"),
                               ang, sp, rnd.uniform(2.5, 7), rnd.choice((GOLD, GOLD_L, WHITE, (255, 140, 40)))))
        # --- chips: whole + two halves each ---------------------------------
        self.chips = []
        for i, (label, col) in enumerate(CHIPS):
            full = make_chip(label, col, k)
            a, b = split_halves(full, self.d[0], self.d[1], self.n[0], self.n[1])
            ph = [photo(x) for x in (full, a, b)]
            ids = [c.create_image(-999, -999, image=ph[0], anchor="center", state="hidden"),
                   c.create_image(-999, -999, image=ph[1], anchor="center", state="hidden"),
                   c.create_image(-999, -999, image=ph[2], anchor="center", state="hidden")]
            self.chips.append(dict(ids=ids, ph=ph, th0=math.tau * i / len(CHIPS) + 0.4, delay=60 * i,
                                   lag=rnd.uniform(0.9, 1.15), last=(self.C[0], self.C[1], 0.0)))
        # --- logo -----------------------------------------------------------
        icon = Image.open(icon_path).convert("RGBA") if icon_path and Path(icon_path).exists() else None
        self.logo_ph = []
        for s in LOGO_STEPS:
            side = max(8, int(220 * kl * s))
            im = icon.resize((side, side), Image.Resampling.LANCZOS) if icon else Image.new("RGBA", (side, side), GOLD + (255,))
            self.logo_ph.append(photo(im))
        self.logo_y = self.C[1] - 30 * k
        self.logo = c.create_image(self.C[0], self.logo_y, image=self.logo_ph[1], state="hidden")
        # --- title letters (gold + a white flash version), slammed in one by one ------------
        f = _font(int(62 * k))
        glyphs = [(ch_, *make_letter(ch_, f, False), make_letter(ch_, f, True)[0]) for ch_ in TITLE if ch_ != " "]
        total = f.getlength(TITLE)
        self.title_y = self.C[1] + 126 * k
        self.letters = []
        x, m = cw / 2 - total / 2, 0
        for ch_ in TITLE:
            if ch_ == " ":
                x += f.getlength(" ")
                continue
            _, gold_im, adv, white_im = glyphs[m]
            cx = x + adv / 2
            gold = photo(gold_im)
            item = c.create_image(cx, self.title_y, image=gold, state="hidden")
            self.letters.append(dict(item=item, x=cx, gold=gold, white=photo(white_im), m=m))
            x += adv
            m += 1
        self.title_w = total
        self.under = c.create_line(0, 0, 0, 0, fill=hb, width=3 * k, state="hidden", capstyle="round")
        self.sub = c.create_text(cw / 2, self.C[1] + 188 * k, text="no other formats were spared", fill=hb,
                                 font=(family, max(8, int(13 * k))), state="hidden")
        self.stars = [(c.create_polygon(*([0] * 16), fill=hb, outline="", state="hidden"), dx, dy, r, ph)
                      for dx, dy, r, ph in ((-150, -118, 15, 0.0), (158, -92, 20, 0.3), (-182, 22, 11, 0.6),
                                            (176, 40, 13, 0.15), (-80, -150, 9, 0.8), (104, -140, 10, 0.5))]

    # -------------------------------------------------------------
    def _cfg(self, item, **kw) -> None:
        """itemconfigure, skipped when nothing changed since the last frame (keeps Tk fast)."""
        key = tuple(sorted(kw.items(), key=lambda kv: kv[0]))
        if self._cache.get(item) != key:
            self._cache[item] = key
            self.c.itemconfigure(item, **kw)

    def _hide(self, item) -> None:
        self._cfg(item, state="hidden")

    def update(self, t: float) -> None:
        c, k, bg = self.c, self.k, self.bg
        kf = k * self.fill
        cx0, cy0 = self.C
        tb = t - T_IMPACT
        # screen shake after the impact
        amp = 15 * k * math.exp(-tb / 190) if 0 <= tb < 700 else 0.0
        sx, sy = amp * math.sin(tb * 0.13), amp * math.cos(tb * 0.17)
        lx, ly = cx0 + sx, self.logo_y + sy

        # ---- charge phase: speed lines rush towards the middle ----
        ramp = clamp01((t - 80) / 1000)
        for item, ang, ph, ln in self.streaks:
            if t >= T_IMPACT - 30 or t < 80:
                self._hide(item)
                continue
            u = ((t / 600.0) * (0.8 + ph * 0.6) + ph) % 1.0
            r = (self.reach * (1 - u) ** 1.6) + 30 * k
            tail = r + (90 + 200 * u * ln) * kf * ramp
            col = lerp(bg, lerp(PURPLE, GOLD_L, ramp), (0.25 + 0.75 * u) * (0.3 + 0.7 * ramp))
            c.coords(item, cx0 + math.cos(ang) * r, cy0 - 30 * k + math.sin(ang) * r * 0.85,
                     cx0 + math.cos(ang) * tail, cy0 - 30 * k + math.sin(ang) * tail * 0.85)
            self._cfg(item, fill=hexc(col), width=max(1, (1 + 2.5 * u) * k), state="normal")

        # ---- glowing core: purple while charging, gold after the hit ----
        if t < 60:
            for o in self.halo:
                self._hide(o)
        else:
            charge = ease_in(t / T_IMPACT) if tb < 0 else 1.0
            gold_mix = clamp01(tb / 250) if tb >= 0 else clamp01((t - 700) / 550) * 0.5
            pulse = 1 + 0.05 * math.sin(t / 170)
            if tb >= 0:
                strength = (1.0 + 0.9 * math.exp(-tb / 260)) * (0.82 + 0.18 * ease_out(tb / 600))
                size_f = (1.0 + 0.4 * math.exp(-tb / 320)) * pulse
            else:
                strength = 0.25 + 0.75 * charge
                size_f = (0.25 + 0.75 * charge) * pulse
            col = lerp(PURPLE, GOLD, gold_mix)
            for o, r0, a0 in zip(self.halo, self.halo_r, self.halo_a):
                r = r0 * size_f * kf
                c.coords(o, lx - r, ly - r, lx + r, ly + r)
                self._cfg(o, fill=hexc(lerp(bg, col, min(1.0, a0 * strength * 0.62))), state="normal")

        # ---- rotating sunburst behind the logo, born at the impact ----
        if tb < 0:
            for w_ in self.burst:
                self._hide(w_)
        else:
            born = ease_out(tb / 520)
            col = lerp(bg, GOLD, 0.12 * born + 0.09 * max(0.0, 1 - tb / 700))
            n = len(self.burst)
            rot = tb / 1000 * 0.28
            R = self.reach * 1.1
            for i, w_ in enumerate(self.burst):
                a0 = rot + math.tau * i / n
                a1 = a0 + math.tau / n * 0.46
                c.coords(w_, lx, ly, lx + R * math.cos(a0), ly + R * math.sin(a0), lx + R * math.cos(a1), ly + R * math.sin(a1))
                self._cfg(w_, fill=hexc(col), state="normal")

        # ---- chips: spiral in, tighten into a vortex, get smashed apart ----
        for chp in self.chips:
            ids = chp["ids"]
            if t < T_IMPACT:
                tt = max(0.0, t - chp["delay"])
                r_in = self.reach * 1.02
                ring = 178 * kf
                if tt < 900:
                    p = ease_out(tt / 900)
                    r = r_in + (ring - r_in) * p
                else:
                    r = ring + (34 * k - ring) * ease_in((tt - 900) / max(1, T_IMPACT - chp["delay"] - 900))
                th = chp["th0"] - 2.6 * (1 - ease_out(tt / 1000)) * chp["lag"] + 3.4 * ease_in((tt - 500) / 750)
                x = cx0 + math.cos(th) * r
                y = cy0 - 30 * k + math.sin(th) * r * 0.62
                c.coords(ids[0], x, y)
                chp["last"] = (x, y, math.atan2(y - (cy0 - 30 * k), x - cx0))
                self._cfg(ids[0], state="normal")
                self._hide(ids[1])
                self._hide(ids[2])
            else:
                x0, y0, a = chp["last"]
                tau = tb / 1000
                dist = (60 + 900 * ease_out(tau * 0.9)) * kf
                fall = 560 * tau * tau * kf
                nx, ny = self.n
                self._hide(ids[0])
                for j, sg in ((1, 1), (2, -1)):
                    s = (10 + 120 * ease_out(tau * 1.4)) * kf * sg
                    x = x0 + math.cos(a) * dist + nx * s
                    y = y0 + math.sin(a) * dist * 0.9 + ny * s + fall * (1.25 if sg > 0 else 0.8)
                    c.coords(ids[j], x, y)
                    self._cfg(ids[j], state="normal")

        # ---- impact: flash, shockwaves, rays, sparks ----
        if tb < 0:
            self._cfg(self.flash, fill=hexc(bg))
        else:
            self._cfg(self.flash, fill=hexc(lerp((255, 246, 215), bg, tb / 340)))
        for i, ring in enumerate(self.rings):
            tau = (tb - 85 * i) / 900
            if tau < 0 or tau >= 1:
                self._hide(ring)
                continue
            rad = (30 + 640 * ease_out(tau)) * kf
            c.coords(ring, lx - rad, ly - rad * 0.9, lx + rad, ly + rad * 0.9)
            self._cfg(ring, outline=hexc(lerp(GOLD_L if i % 2 == 0 else GOLD, bg, tau)),
                      width=max(1, (12 * (1 - tau) + 1) * k), state="normal")
        for i, r in enumerate(self.rays):
            tau = clamp01(tb / 800)
            if tb < 0 or tau >= 1:
                self._hide(r)
                continue
            ang = math.radians(i * 18 + 5)
            r_in = (110 + 420 * ease_out(tau)) * kf
            r_out = r_in + ((230 if i % 2 == 0 else 110) * (1 - tau) + 24) * kf
            c.coords(r, lx + math.cos(ang) * r_in, ly + math.sin(ang) * r_in, lx + math.cos(ang) * r_out, ly + math.sin(ang) * r_out)
            self._cfg(r, fill=hexc(lerp(GOLD_L, bg, tau)), width=max(1, (6 - 5 * tau) * k), state="normal")
        for item, ang, sp, size, col in self.parts:
            s = tb / 1000
            if tb < 0 or s > 1.2:
                self._hide(item)
                continue
            x = lx + math.cos(ang) * sp * s * kf
            y = ly + math.sin(ang) * sp * s * kf + 300 * s * s * kf
            rr = size * k * (1 - 0.5 * s)
            c.coords(item, x - rr, y - rr, x + rr, y + rr)
            self._cfg(item, fill=hexc(lerp(col, bg, s * 0.85)), state="normal")

        # ---- the crown: falls from above the window, hits, springs ----
        if t < T_FALL:
            self._hide(self.logo)
        else:
            if tb < 0:
                u = ease_in((t - T_FALL) / (T_IMPACT - T_FALL))
                sc = 1.8 - 0.8 * u
                y = -230 * k + (self.logo_y + 230 * k) * u
                x = lx
            else:
                u2 = tb / 1000
                sc = 1 + 0.2 * math.exp(-5 * u2) * math.cos(15 * u2)
                x, y = lx, ly
            idx = min(range(len(LOGO_STEPS)), key=lambda j: abs(LOGO_STEPS[j] - sc))
            c.coords(self.logo, x, y)
            self._cfg(self.logo, image=self.logo_ph[idx], state="normal")

        # ---- title: letters slam down, line wipes out, subtitle fades in ----
        for lt in self.letters:
            ti = T_LETTERS + 58 * lt["m"]
            u = (t - ti) / 300
            if u < 0:
                self._hide(lt["item"])
                continue
            off = (1 - ease_back(u)) * 120 * k
            c.coords(lt["item"], lt["x"], self.title_y - off + (sy if tb < 700 else 0))
            self._cfg(lt["item"], image=lt["white"] if u < 0.45 else lt["gold"], state="normal")
        w = ease_out((t - 2250) / 500) * self.title_w * 0.52
        if w > 0:
            y = self.title_y + 44 * k
            c.coords(self.under, cx0 - w, y, cx0 + w, y)
            self._cfg(self.under, fill=hexc(lerp(bg, GOLD, 0.9)), state="normal")
        else:
            self._hide(self.under)
        sub = (t - 2450) / 350
        if sub > 0:
            self._cfg(self.sub, fill=hexc(lerp(bg, MUTED, sub)), state="normal")
        else:
            self._hide(self.sub)

        # ---- twinkles around the finished logo ----
        for item, dx, dy, r, ph in self.stars:
            tt = (t - 1900) / 900 + ph
            if t < 1900:
                self._hide(item)
                continue
            s = max(0.0, math.sin((tt % 1.0) * math.pi)) ** 2
            if s < 0.03:
                self._hide(item)
                continue
            px, py, rr = cx0 + dx * k, self.logo_y + dy * k, r * k * s
            pts = []
            for q in range(8):
                a = math.radians(45 * q)
                d = rr if q % 2 == 0 else rr * 0.18
                pts += [px + d * math.cos(a), py + d * math.sin(a)]
            c.coords(item, *pts)
            self._cfg(item, fill=hexc(lerp(bg, WHITE, s)), state="normal")


def run_splash(root, scale: float, icon_path, family: str, bg_hex: str, line_hex: str, on_done) -> None:
    """Play the animation INSIDE the main window: a full-window cover that is lifted away at the end.
    No second window is ever created. Always calls on_done exactly once."""
    import tkinter as tk

    state = {"done": False, "cover": None}

    def finish(*_):
        if state["done"]:
            return
        state["done"] = True
        cover = state["cover"]
        if cover is not None:
            try:
                cover.destroy()
            except Exception:  # noqa: BLE001
                pass
        on_done()

    try:
        from PIL import ImageTk

        cover = tk.Frame(root, background=bg_hex, borderwidth=0, highlightthickness=0)
        state["cover"] = cover
        cover.place(x=0, y=0, relwidth=1, relheight=1)
        cover.lift()
        cv = tk.Canvas(cover, background=bg_hex, highlightthickness=0, borderwidth=0)
        cv.place(x=0, y=0, relwidth=1, relheight=1)  # the animation fills the whole window
        bg = tuple(int(bg_hex[i:i + 2], 16) for i in (1, 3, 5))
        for widget in (cover, cv):
            widget.bind("<Button-1>", finish)
        root.bind("<Key>", finish, add="+")
        cover.focus_set()

        def begin(event=None):
            """Build the scene once the window has its real size, then start the clock."""
            if state.get("scene") is not None or state["done"]:
                return
            cw, ch = cover.winfo_width(), cover.winfo_height()
            if cw < 200 or ch < 150:
                return
            state["scene"] = Scene(cv, ImageTk.PhotoImage, None, icon_path, family, bg, size=(cw, ch))
            state["t0"] = time.perf_counter()
            tick()

        def tick():
            if state["done"]:
                return
            t = (time.perf_counter() - state["t0"]) * 1000
            if t >= DURATION:
                finish()
                return
            try:
                state["scene"].update(t)
                if t > FADE_START:  # curtain: the cover slides up and reveals the app underneath
                    p = ease_in((t - FADE_START) / (DURATION - FADE_START))
                    cover.place_configure(relheight=max(0.001, 1 - p))
            except Exception:  # noqa: BLE001
                finish()
                return
            root.after(15, tick)

        cover.bind("<Configure>", begin)
        root.after(2500, lambda: finish() if state.get("scene") is None else None)  # never stay stuck
    except Exception:  # noqa: BLE001
        finish()
