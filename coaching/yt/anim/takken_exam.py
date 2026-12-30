# -*- coding: utf-8 -*-
"""宅建試験の 50 問の内訳と合格点（本編用・横長）。スマホでも読めるように、文字は大きく・一度に出す情報は少なく。
左 = 問1〜50 のマス目（科目ごとに色がつく）、右 = 科目の一覧（いまの科目を大きく）、下 = いまの科目のひとこと。最後は合格点のメーター。
数字は不動産適正取引推進機構の試験概要と近年の出題構成（問1〜14 権利関係 …）にもとづく。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, lerp, pill_sprite, rgb, sg, text_sprite, vgrad

VERSION = 2
STEPS = ("grid", "kenri", "houryou", "zei", "gyouhou", "menjo", "line")
NAT = (0, 3, 7, 10.5, 13.5, 18.5, 21.5, 28)
LOOP = ()
BG_RGB = (15, 30, 61)
CATS = (("kenri", "権利関係", (1, 14), "#4f8ef7", "民法・借地借家法・区分所有法など"),
        ("houryou", "法令上の制限", (15, 22), "#2fbf71", "都市計画法・建築基準法・農地法など"),
        ("zei", "税・価格", (23, 25), "#ff9f43", "不動産の税金・地価公示など"),
        ("gyouhou", "宅建業法", (26, 45), "#ff5c7a", "全体の4割。いちばんの得点源"),
        ("menjo", "免除科目", (46, 50), "#b58cff", "登録講習の修了者は免除（45問で受験）"))
GX, GY, CS, GAP = 60, 136, 100, 10                  # マス目
PX, RY, RH = 1220, 196, 106                         # 右の一覧
MX0, MX1, MY = 120, 1800, 360                       # 合格点のメーター
BAND, GOAL = (33, 38), 38

def cell_xy(q): i = q - 1; return GX + (i % 10) * (CS + GAP), GY + (i // 10) * (CS + GAP)
def mx(v): return MX0 + (MX1 - MX0) * v / 50

def title_sprite(title, k):
    tp = 56
    while tp > 36 and text_sprite(title, tp * k, "#ffffff").tw / SS > 1780 * k: tp -= 2
    return text_sprite(title, tp * k, "#ffffff")

class Scene:
    def __init__(self, w=1920, h=834, layout="wide", title=""):
        if layout != "wide": raise ValueError("takken_exam は横長（本編）専用です")
        k = self.k = min(w / 1920, h / 834)
        self.st = st = Stage(w, h, k, (w - 1920 * k) / 2, 0)
        W, H = st.size
        base = vgrad((W, H), "#0f1e3d", "#16295a"); d = ImageDraw.Draw(base, "RGBA")
        if title:
            ts = title_sprite(title, k); base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
        d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb("#3b5391"), width=4)
        for q in range(1, 51):
            x, y = cell_xy(q)
            d.rounded_rectangle([st.X(x), st.Y(y), st.X(x + CS), st.Y(y + CS)], radius=st.R(16), fill=rgb("#1b2d5c"), outline=rgb("#3b5391"), width=st.lw(3))
        self.base_empty = base.copy()
        for q in range(1, 51):
            sp = text_sprite(str(q), 34 * k, "#6f82b8"); x, y = cell_xy(q)
            base.paste(sp.im, (int(st.X(x + CS / 2) - sp.x0 - sp.tw / 2), int(st.Y(y + CS / 2 + 12) - sp.base)), sp.im)
        self.base = base
        self.num = {q: text_sprite(str(q), 38 * k, "#ffffff") for q in range(1, 51)}
        self.names = [{a: text_sprite(n, px * k, c) for a, px, c in (("on", 50, "#ffffff"), ("off", 40, "#c9d6f5"))} for _s, n, _r, _c, _x in CATS]
        self.cnt = [{v: text_sprite(f"{v}問", 50 * k, c) for v in range(0, b - a + 2)} for _s, _n, (a, b), c, _x in CATS]
        self.subs = [text_sprite(x, 40 * k, "#ffffff") for _s, _n, _r, _c, x in CATS]
        self.rng = [pill_sprite(f"問{a}〜{b}", 30 * k, (40 + 30 * len(f"問{a}〜{b}") * 0.62) * k, 50 * k, c, "#0f1e3d") for _s, _n, (a, b), c, _x in CATS]
        self.total = text_sprite("全50問・2時間", 40 * k, "#ffd84d")
        self.ticks = {v: text_sprite(str(v), 40 * k, "#c9d6f5") for v in range(0, 51, 10)}
        self.band_lab = text_sprite("直近10年の合格点 33〜38点", 48 * k, "#ffd84d")
        self.tip = {v: text_sprite(f"{v}点", 60 * k, "#ffffff") for v in range(0, GOAL + 1)}
        self.goal = text_sprite(f"目標 {GOAL}点", 60 * k, "#ffffff")
        self.l1 = text_sprite("12問まちがえても届く", 52 * k, "#ffffff")
        self.ov = text_sprite("合格点は毎年変わる", 44 * k, "#c9d6f5")

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; k = self.k
        g = sg(t, 0.2, 2.6)
        st.begin(self.base if g >= 0.999 else Image.blend(self.base_empty, self.base, g) if g > 0.001 else self.base_empty)
        d = st.d
        cur = max([i for i, c in enumerate(CATS) if t >= NAT[STEPS.index(c[0])]] or [-1])   # いま話している科目
        for ci, (sname, _n, (a, b), col, _x) in enumerate(CATS):                 # マス目に色をつける
            t0 = NAT[STEPS.index(sname)]; n = b - a + 1; dt = min(0.14, 2.2 / n)
            for q in range(a, b + 1):
                kq = sg(t, t0 + 0.4 + (q - a) * dt, t0 + 0.75 + (q - a) * dt)
                if kq <= 0.01: continue
                x, y = cell_xy(q); pop = 1 + 0.18 * math.sin(math.pi * kq)
                cx, cy, half = x + CS / 2, y + CS / 2, CS / 2 * pop
                st.rrect(cx - half, cy - half, 2 * half, 2 * half, 16, col, kq)
                if ci == cur and kq >= 1 and t < NAT[6]:
                    pulse = 0.5 + 0.5 * math.sin(r * 2.6 + q * 0.35)
                    d.rounded_rectangle([st.X(x - 4), st.Y(y - 4), st.X(x + CS + 4), st.Y(y + CS + 4)], radius=st.R(18), outline=(255, 255, 255, int(90 + 120 * pulse)), width=st.lw(5))
                self.T(self.num[q], cx, cy + 13, kq, "center")
        self.T(self.total, PX, 170, sg(t, 0.4, 1.0))
        for ci, (sname, _n, (a, b), col, _x) in enumerate(CATS):                 # 右の一覧（いまの科目は大きく）
            t0 = NAT[STEPS.index(sname)]; al = sg(t, t0 + 0.1, t0 + 0.6)
            if al <= 0.01: continue
            y = RY + 60 + ci * RH; on = ci == cur; n = b - a + 1
            if on: st.rrect(PX - 20, y - 72, 660, 100, 20, col, 0.22 * al, outline=col, ow=3)
            st.dot(PX + 6, y - 20, 14 if on else 11, col, al)
            self.T(self.names[ci]["on" if on else "off"], PX + 34, y, al)
            v = int(round(sg(t, t0 + 0.5, t0 + 2.2) * n))
            self.T(self.cnt[ci][v], 1850 - self.cnt[ci][v].tw / SS / k, y, al)
        if 0 <= cur and t < NAT[6]:                                              # 下: いまの科目のひとこと
            t0 = NAT[STEPS.index(CATS[cur][0])]; al = sg(t, t0 + 0.3, t0 + 0.9)
            pl = self.rng[cur]; st.paste(pl, st.X(GX), st.Y(742) - pl.size[1] / 2, al)
            self.T(self.subs[cur], GX + pl.size[0] / SS / k + 24, 756, al)
        if t >= NAT[6]:                                                          # 合格点のメーター（全体を暗くして手前に出す）
            t6 = NAT[6]; ov = sg(t, t6, t6 + 0.8)
            d.rectangle([0, int(st.Y(124)), st.size[0], st.size[1]], fill=BG_RGB + (int(240 * ov),))
            fa = sg(t, t6 + 0.4, t6 + 1.0)
            self.T(self.ov, MX0, 210, fa)
            st.rrect(MX0, MY, MX1 - MX0, 70, 35, "#22356b", fa)
            for v, sp in self.ticks.items():
                d.line([(st.X(mx(v)), st.Y(MY + 76)), (st.X(mx(v)), st.Y(MY + 90))], fill=(201, 214, 245, int(255 * fa)), width=st.lw(4))
                self.T(sp, mx(v), MY + 134, fa, "center")
            kf = sg(t, t6 + 1.8, t6 + 4.4); v = int(round(kf * GOAL))
            if kf > 0.005: st.rrect(MX0, MY, max(70, (mx(GOAL) - MX0) * kf), 70, 35, "#ff5c7a", fa)
            ba = sg(t, t6 + 1.0, t6 + 1.6)
            if ba > 0.01:
                st.rrect(mx(BAND[0]), MY - 24, mx(BAND[1]) - mx(BAND[0]), 118, 16, "#ffd84d", 0.30 * ba, outline="#ffd84d", ow=4)
                self.T(self.band_lab, min(1840 - self.band_lab.tw / SS / k / 2, (mx(BAND[0]) + mx(BAND[1])) / 2), MY - 44, ba, "center")
            if kf > 0.005:
                tx = lerp(MX0, mx(GOAL), kf)
                d.polygon([(st.X(tx), st.Y(MY + 150)), (st.X(tx - 18), st.Y(MY + 180)), (st.X(tx + 18), st.Y(MY + 180))], fill=(255, 255, 255, 255))
                sp = self.goal if kf >= 1 else self.tip[v]
                self.T(sp, min(1850 - sp.tw / SS / k / 2, max(MX0 + 40, tx)), MY + 248, 1.0, "center")
            la = sg(t, t6 + 4.6, t6 + 5.2)
            if la > 0.01: self.T(self.l1, MX0, MY + 360, la)
        return st.frame()
