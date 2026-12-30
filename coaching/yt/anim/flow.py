# -*- coding: utf-8 -*-
"""どの主題にも使える「順番の流れ」アニメーション（本編=横長 / ショート=縦長）。
spec の data で中身を渡す: {"items": [{"t": "洞房結節", "d": "右心房・ペースメーカー"}, ...], "loop": false}
ステップ = intro（全体を薄く見せる）→ s1…sN（1つずつ光らせ、前から光の粒が流れてくる）→ summary（全部を通して流す）。
文字は大きく（題 52px 以上・説明 34px 以上が目安。入らないときだけ少し縮める）。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, clamp, font, lerp, rgb, sg, text_sprite, vgrad

VERSION = 2
BG_RGB = (15, 30, 61)
COLS = ("#4f8ef7", "#2fbf71", "#ff9f43", "#ff5c7a", "#b58cff", "#2ec4d6", "#e8b923", "#f78fb3")
T_INTRO, T_STEP, T_SUM = 2.5, 3.5, 5.0

def plan(data):
    n = len((data or {}).get("items") or [])
    if not 2 <= n <= 8: raise ValueError("flow: items は 2〜8 個")
    steps = ("intro",) + tuple(f"s{i + 1}" for i in range(n)) + ("summary",)
    nat = [0.0, T_INTRO]
    for _ in range(n): nat.append(nat[-1] + T_STEP)
    nat.append(nat[-1] + T_SUM)
    return steps, tuple(nat), ()

def wrap(s, px, maxw, lines=2):
    """幅に入るように折る（px は出来上がりの大きさ）。入らなければ None"""
    f = font(px * SS); out, cur = [], ""
    for ch in s:
        if f.getlength(cur + ch) / SS > maxw and cur:
            if ch in "ー、。・）」ぁぃぅぇぉっゃゅょァィゥェォッャュョ" and len(cur) > 1: out.append(cur[:-1]); cur = cur[-1] + ch   # 行頭に来てはいけない字は前の字と一緒に送る
            else: out.append(cur); cur = ch
        else: cur += ch
    if cur: out.append(cur)
    return out if len(out) <= lines else None

def fit(s, px, minpx, maxw, lines):
    for ln in range(1, lines + 1):                                                 # 少ない行数で入るなら、少し小さくしてでも1行に
        p = px
        while p >= max(minpx, px - (4 if ln == 1 else 6)):                    # 文字を大きく保つ: 1行にするための縮小は少しだけ
            w = wrap(s, p, maxw, ln)
            if w: return w, p
            p -= 2
    while px > minpx:
        w = wrap(s, px, maxw, lines)
        if w: return w, px
        px -= 2
    return (wrap(s, minpx, maxw, 99) or [s])[:lines], minpx

class Scene:
    def __init__(self, w=1920, h=834, layout="wide", title="", data=None):
        self.items = (data or {}).get("items") or []; n = self.n = len(self.items)
        self.loop = bool((data or {}).get("loop"))
        self.steps, self.nat, _ = plan(data)
        self.wide = wide = layout == "wide"
        dw, dh = (1920, 834) if wide else (1080, 820)
        k = self.k = min(w / dw, h / dh)
        self.st = st = Stage(w, h, k, (w - dw * k) / 2, (h - dh * k) / 2)
        W, H = st.size
        base = vgrad((W, H), "#0f1e3d", "#16295a"); d = ImageDraw.Draw(base, "RGBA")
        top = 20
        if wide and title:
            tp = 56
            while tp > 36 and text_sprite(title, tp * k, "#ffffff").tw / SS > 1780 * k: tp -= 2
            ts = text_sprite(title, tp * k, "#ffffff"); base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
            d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb("#3b5391"), width=4); top = 140
        # カードの置き場所
        boxes = []
        if wide:
            rows = 1 if n <= 4 else 2; per = math.ceil(n / rows); gap = 90
            cw = (1800 - (per - 1) * gap) / per; ch = (834 - top - 30 - (rows - 1) * 80) / rows; ch = min(ch, 330)
            y0 = top + (834 - top - 30 - rows * ch - (rows - 1) * 80) / 2
            for i in range(n):
                r, c = divmod(i, per)
                if r == 1: c = per - 1 - c                                         # 2段目は右から左へ（へびの形）
                boxes.append((60 + c * (cw + gap), y0 + r * (ch + 80), cw, ch))
        else:
            gap = 26 if n <= 5 else 20; ch = min(150, (dh - 40 - (n - 1) * gap) / n); y0 = (dh - n * ch - (n - 1) * gap) / 2
            for i in range(n): boxes.append((40, y0 + i * (ch + gap), 1000, ch))
        self.boxes = boxes
        self.base = base
        # 文字（カードごとに先に作る）
        self.cards = []
        for i, it in enumerate(self.items):
            x, y, cw, ch = boxes[i]; col = COLS[i % len(COLS)]
            if wide:
                tl, tp = fit(it.get("t", ""), 64, 44, cw - 50, 2)
                dl, dp = fit(it.get("d", ""), 40, 30, cw - 50, 3) if it.get("d") else ([], 0)
            else:
                tl, tp = fit(it.get("t", ""), 50 if ch >= 125 else 46, 38, cw - 150, 1)
                dl, dp = fit(it.get("d", ""), 40, 28, cw - 150, 1) if it.get("d") else ([], 0)      # 説明も 40px（年配の人にも読める大きさ）
            self.cards.append(dict(col=col, t=[text_sprite(s, tp * k, "#ffffff") for s in tl], tp=tp,
                                   td=[text_sprite(s, tp * k, "#9fb2e0") for s in tl],
                                   d=[text_sprite(s, dp * k, "#e3ecff", bold=False) for s in dl], dp=dp,
                                   num=text_sprite(str(i + 1), (44 if wide else 40) * k, "#0f1e3d")))

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def _center(self, i): x, y, w, h = self.boxes[i]; return x + w / 2, y + h / 2

    def _edge(self, i, j):
        """カード i から j へ向かう矢印の始点・終点"""
        (xi, yi, wi, hi), (xj, yj, wj, hj) = self.boxes[i], self.boxes[j]
        ci, cj = self._center(i), self._center(j)
        if abs(yi - yj) < 1:                                                       # 同じ段
            if xj > xi: return (xi + wi + 8, ci[1]), (xj - 8, cj[1])
            return (xi - 8, ci[1]), (xj + wj + 8, cj[1])
        return (ci[0], yi + hi + 8), (cj[0], yj - 8) if yj > yi else (cj[0], yj + hj + 8)

    def _arrow(self, p, q, col, a, w=8):
        st, d = self.st, self.st.d
        if a <= 0.01: return
        A = int(255 * a); ang = math.atan2(q[1] - p[1], q[0] - p[0]); hl = 24
        e = (q[0] - hl * 0.8 * math.cos(ang), q[1] - hl * 0.8 * math.sin(ang))
        d.line([(st.X(p[0]), st.Y(p[1])), (st.X(e[0]), st.Y(e[1]))], fill=rgb(col) + (A,), width=st.lw(w))
        pts = [q, (q[0] - hl * math.cos(ang - 0.5), q[1] - hl * math.sin(ang - 0.5)), (q[0] - hl * math.cos(ang + 0.5), q[1] - hl * math.sin(ang + 0.5))]
        d.polygon([(st.X(x), st.Y(y)) for x, y in pts], fill=rgb(col) + (A,))

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; n = self.n; nat = self.nat
        st.begin(self.base); d = st.d
        lit = [sg(t, nat[1 + i] + 0.5, nat[1 + i] + 1.1) for i in range(n)]       # カード i が光る
        cur = max([i for i in range(n) if t >= nat[1 + i]] or [-1])
        summ = t >= nat[n + 1]
        pairs = [(i, i + 1) for i in range(n - 1)] + ([(n - 1, 0)] if self.loop else [])
        for i, j in pairs:                                                         # 矢印
            p, q = self._edge(i, j); a0 = sg(t, 0.4, 1.6)
            self._arrow(p, q, "#3b5391", a0)
            if lit[j] > 0: self._arrow(p, q, self.cards[j]["col"], lit[j] * (1.0 if j <= cur else 0.6))
        for i, c in enumerate(self.cards):                                         # カード
            x, y, w, h = self.boxes[i]; a0 = sg(t, 0.2 + i * 0.15, 0.8 + i * 0.15); L = lit[i]
            if a0 <= 0.01: continue
            on = (i == cur and not summ)
            pop = 1 + 0.06 * math.sin(math.pi * L) if L < 1 else 1.0
            cx, cy = x + w / 2, y + h / 2; W2, H2 = w / 2 * pop, h / 2 * pop
            st.rrect(cx - W2, cy - H2, 2 * W2, 2 * H2, 26, "#1b2d5e", a0, outline="#3b5391", ow=3)
            if L > 0.01:
                st.rrect(cx - W2, cy - H2, 2 * W2, 2 * H2, 26, c["col"], 0.28 * L, outline=c["col"], ow=6 if on else 4)
            if on:
                pulse = 0.5 + 0.5 * math.sin(r * 3.0)
                d.rounded_rectangle([st.X(cx - W2 - 8), st.Y(cy - H2 - 8), st.X(cx + W2 + 8), st.Y(cy + H2 + 8)], radius=st.R(32), outline=(255, 255, 255, int(80 + 130 * pulse)), width=st.lw(5))
            if self.wide:
                st.dot(x + 44, y + 44, 30, c["col"] if L > 0.01 else "#3b5391", a0)
                self.T(c["num"], x + 44, y + 59, a0, "center")
                lh = c["tp"] * 1.2; body_h = len(c["t"]) * lh + (8 + len(c["d"]) * c["dp"] * 1.3 if c["d"] else 0)
                ty = y + max(84, 40 + (h - body_h) / 2) + c["tp"] * 0.9                 # 題と説明をカードの縦の真ん中に
                for k_, (sp, sd) in enumerate(zip(c["t"], c["td"])): self.T(sp if L > 0.5 else sd, x + 26, ty + k_ * lh, a0)
                dy = ty + len(c["t"]) * lh + 8
                for k_, sp in enumerate(c["d"]): self.T(sp, x + 26, dy + k_ * c["dp"] * 1.3, L)
            else:
                st.dot(x + 64, y + h / 2, 38, c["col"] if L > 0.01 else "#3b5391", a0)
                self.T(c["num"], x + 64, y + h / 2 + 14, a0, "center")
                tx = x + 130; ty = y + h / 2 + (c["tp"] * 0.35 if not c["d"] else -8)
                self.T(c["t"][0] if L > 0.5 else c["td"][0], tx, ty, a0)
                if c["d"]: self.T(c["d"][0], tx, ty + c["dp"] * 1.3, L)
        for i, j in pairs:                                                         # 光の粒（前のカードから流れてくる）
            p, q = self._edge(i, j)
            if not summ:
                u = (t - nat[1 + j]) / 0.8
                if 0 <= u <= 1: st.glow(lerp(p[0], q[0], u), lerp(p[1], q[1], u), 34, "#fff27a", 0.95)
            else:
                period = 0.9 * max(1, len(pairs)); u = ((r - nat[n + 1]) % period) / 0.9 - pairs.index((i, j))
                if 0 <= u <= 1: st.glow(lerp(p[0], q[0], u), lerp(p[1], q[1], u), 34, "#fff27a", 0.95)
        return st.frame()
