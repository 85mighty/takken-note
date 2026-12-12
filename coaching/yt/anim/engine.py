# -*- coding: utf-8 -*-
"""アニメーションの共通部品。2倍の大きさで描いて半分に縮める（線と丸がなめらかになる）。
座標は「場面の座標」（場面ごとに決めた設計図の数字）で書き、Stage が画面の位置に直す。"""
import math, os, re, subprocess
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(os.path.dirname(HERE), "fonts")
SS = 2

def clamp(x): return max(0.0, min(1.0, x))
def ez(x): x = clamp(x); return x * x * (3 - 2 * x)
def sg(t, a, b): return ez((t - a) / (b - a))            # a〜b の間に 0→1（なめらかに）
def lerp(a, b, k): return a + (b - a) * k
def rnd(i): x = math.sin(i * 127.1 + 311.7) * 43758.5453; return x - math.floor(x)   # 毎回同じ「ばらつき」
def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def warp(t, marks, nat):
    """読み上げの時刻 t → 場面の時刻。marks = 各ステップの開始（最後に全体の長さ）、nat = 場面がもともと持つ区切り"""
    n = len(nat) - 1
    for k in range(n):
        if t < marks[k + 1] or k == n - 1:
            d = max(1e-6, marks[k + 1] - marks[k])
            return nat[k] + clamp((t - marks[k]) / d) * (nat[k + 1] - nat[k]), k

_F = {}
def font(px, bold=True):
    k = (int(px), bold)
    if k not in _F: _F[k] = ImageFont.truetype(os.path.join(FONTS, "ZenMaruGothic-Bold.ttf" if bold else "ZenMaruGothic-Medium.ttf"), k[0])
    return _F[k]

class Sprite:
    """文字や札を先に描いておいた透明画像。x0 = 文字の左端、base = 文字の下端（ベースライン）の位置"""
    def __init__(self, im, x0, base, tw): self.im, self.x0, self.base, self.tw = im, x0, base, tw

def text_sprite(s, px, color, bold=True, stroke=0, stroke_color="#000000"):
    """'Ca{2+}' の {} は上付き。px は出来上がりの大きさ"""
    parts = [(p[1:-1], True) if p.startswith("{") else (p, False) for p in re.split(r"(\{[^}]*\})", s) if p]
    P = px * SS; fs = [font(P * 0.6 if sup else P, bold) for _t, sup in parts]
    ws = [f.getlength(t) for (t, _s), f in zip(parts, fs)]
    pad = int(stroke * SS) + 3; w = int(sum(ws)) + 2 * pad; h = int(P * 1.5) + 2 * pad; base = pad + int(P * 1.1)
    def layer(col, sw):
        m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m); x = pad
        for (t, sup), f, tw in zip(parts, fs, ws):
            d.text((x, base - (P * 0.42 if sup else 0)), t, font=f, fill=255, anchor="ls", stroke_width=sw, stroke_fill=255); x += tw
        im = Image.new("RGBA", (w, h), col + (255,)); im.putalpha(m); return im
    out = layer(rgb(color), 0)
    if stroke: out = Image.alpha_composite(layer(rgb(stroke_color), int(stroke * SS)), out)
    return Sprite(out, pad, base, sum(ws))

def pill_sprite(text, px, w, h, bg, fg, bg_a=1.0):
    """角の丸い札に文字（中央）。w, h は出来上がりの大きさ"""
    W, H = int(w * SS), int(h * SS)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], radius=H // 2, fill=int(255 * bg_a))
    im = Image.new("RGBA", (W, H), rgb(bg) + (255,)); im.putalpha(m)
    t = text_sprite(text, px, fg)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(t.im, (int((W - t.tw) / 2 - t.x0), int(H / 2 + px * SS * 0.36 - t.base)))
    return Image.alpha_composite(im, lay)

def vgrad(size, c0, c1):
    g = Image.linear_gradient("L").resize(size, Image.BILINEAR)
    return Image.composite(Image.new("RGB", size, rgb(c1)), Image.new("RGB", size, rgb(c0)), g)

def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(1, n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0], u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def quad(p0, p1, p2, n=12):
    return [((1 - i / n)**2 * p0[0] + 2 * (1 - i / n) * (i / n) * p1[0] + (i / n)**2 * p2[0], (1 - i / n)**2 * p0[1] + 2 * (1 - i / n) * (i / n) * p1[1] + (i / n)**2 * p2[1]) for i in range(1, n + 1)]

class Stage:
    def __init__(self, w, h, S, TX, TY):
        self.w, self.h, self.S, self.TX, self.TY = w, h, S, TX, TY
        self.size = (w * SS, h * SS); self.im = self.d = None; self._g = {}; self._c = {}
    def X(self, x): return (x * self.S + self.TX) * SS
    def Y(self, y): return (y * self.S + self.TY) * SS
    def R(self, r): return r * self.S * SS
    def pts(self, ps): return [(self.X(x), self.Y(y)) for x, y in ps]
    def lw(self, w): return max(1, int(round(w * self.S * SS)))
    def begin(self, base): self.im = base.copy(); self.d = ImageDraw.Draw(self.im, "RGBA")
    def frame(self): return self.im.resize((self.w, self.h), Image.BOX).tobytes()
    def dot(self, x, y, r, color, a=1.0, outline=None, ow=2):
        if a <= 0.01: return
        X, Y, R, A = self.X(x), self.Y(y), self.R(r), int(255 * clamp(a))
        self.d.ellipse([X - R, Y - R, X + R, Y + R], fill=rgb(color) + (A,), outline=(rgb(outline) + (A,)) if outline else None, width=self.lw(ow) if outline else 1)
    def rrect(self, x, y, w, h, r, color, a=1.0, outline=None, ow=2):
        if a <= 0.01: return
        A = int(255 * clamp(a))
        self.d.rounded_rectangle([self.X(x), self.Y(y), self.X(x + w), self.Y(y + h)], radius=self.R(r), fill=rgb(color) + (A,), outline=(rgb(outline) + (A,)) if outline else None, width=self.lw(ow) if outline else 1)
    def paste(self, im, px, py, a=1.0):
        """px, py = 描く画像（2倍）の左上"""
        if a <= 0.01: return
        self.im.paste(im, (int(px), int(py)), im if a >= 0.995 else im.getchannel("A").point(lambda v: int(v * a)))
    def text(self, sp, x, y, a=1.0, align="left"):
        """x, y = 出来上がりの画面の位置（文字の左端または中央・ベースライン）"""
        px = x * SS - sp.x0 - (sp.tw / 2 if align == "center" else 0)
        self.paste(sp.im, px, y * SS - sp.base, a)
    def alpha(self, color, mask, px, py, a=1.0, clip=None):
        """mask（L）の形に色をのせる。clip（画面と同じ大きさの L）があれば、その内側だけ"""
        if a <= 0.01: return
        px, py = int(px), int(py); m = mask if a >= 0.995 else mask.point(lambda v: int(v * a))
        if clip is not None:
            c = Image.new("L", m.size, 0)
            c.paste(clip.crop((max(0, px), max(0, py), min(self.size[0], px + m.size[0]), min(self.size[1], py + m.size[1]))), (max(0, -px), max(0, -py)))
            m = ImageChops.multiply(m, c)
        k = (m.size, color)
        if k not in self._c: self._c[k] = Image.new("RGB", m.size, rgb(color))
        self.im.paste(self._c[k], (px, py), m)
    def glow(self, x, y, r, color, a, clip=None):
        """ぼんやり光る円（場面の座標）"""
        if a <= 0.01: return
        R = int(self.R(r))
        if R not in self._g: self._g[R] = Image.radial_gradient("L").point(lambda v: max(0, 255 - int(v * 1.42))).resize((2 * R, 2 * R), Image.BILINEAR)   # 中心 255 → 円のふちで 0
        self.alpha(color, self._g[R], self.X(x) - R, self.Y(y) - R, a, clip)

def encode(out, w, h, fps, total, frame):
    """frame(t) → RGB のバイト列。ffmpeg に流して mp4（音なし）にする"""
    n = int(round(total * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    try:
        for i in range(n): ff.stdin.write(frame(i / fps))
    finally:
        ff.stdin.close(); rc = ff.wait()
    if rc: raise RuntimeError(f"anim: ffmpeg が失敗しました (code {rc})")
    return n
