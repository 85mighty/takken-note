# -*- coding: utf-8 -*-
"""宅建試験の 50 問の内訳と合格点（本編用・横長）。
左 = 問1〜50 のマス目（科目ごとに色がつく）、右 = 科目の一覧（問数が数え上がる）、最後に合格点のメーター。
数字は不動産適正取引推進機構の試験概要と過去の出題構成（問1〜14 権利関係 …）にもとづく。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, clamp, lerp, pill_sprite, rgb, sg, text_sprite, vgrad

STEPS = ("grid", "kenri", "houryou", "zei", "gyouhou", "menjo", "line")
NAT = (0, 3, 7, 10.5, 13.5, 18.5, 21.5, 28)
LOOP = ()
BG_RGB = (15, 30, 61)
CATS = (("kenri", "権利関係", (1, 14), "#4f8ef7", "民法・借地借家法・区分所有法・登記法"),
        ("houryou", "法令上の制限", (15, 22), "#2fbf71", "都市計画法・建築基準法・農地法など"),
        ("zei", "税・価格の評定", (23, 25), "#ff9f43", "不動産取得税・登録免許税・地価公示など"),
        ("gyouhou", "宅建業法", (26, 45), "#ff5c7a", "免許・宅建士・重要事項説明・37条書面"),
        ("menjo", "免除科目", (46, 50), "#b58cff", "住宅金融支援機構・景品表示法・統計・土地・建物"))
GX, GY, CS, GAP = 80, 150, 84, 10
PX, RY, RH = 1090, 222, 104
MX0, MX1, MY = 140, 1780, 430           # 合格点のメーター
BAND, GOAL = (33, 38), 38

def cell_xy(q): i = q - 1; return GX + (i % 10) * (CS + GAP), GY + (i // 10) * (CS + GAP)
def mx(v): return MX0 + (MX1 - MX0) * v / 50

class Scene:
    def __init__(self, w=1920, h=834, layout="wide", title=""):
        if layout != "wide": raise ValueError("takken_exam は横長（本編）専用です")
        k = self.k = min(w / 1920, h / 834)
        self.st = st = Stage(w, h, k, (w - 1920 * k) / 2, 0)
        W, H = st.size
        base = vgrad((W, H), "#0f1e3d", "#16295a"); d = ImageDraw.Draw(base, "RGBA")
        if title:
            tp = 46
            while tp > 30 and text_sprite(title, tp * k, "#ffffff").tw / SS > 1780 * k: tp -= 2
            ts = text_sprite(title, tp * k, "#ffffff"); base.paste(ts.im, (int(st.X(70) - ts.x0), int(st.Y(84) - ts.base)), ts.im)
        d.line([(st.X(70), st.Y(108)), (st.X(1850), st.Y(108))], fill=rgb("#3b5391"), width=4)
        hd = text_sprite("全50問・四肢択一・2時間（13:00〜15:00）", 28 * k, "#cfdcff")
        base.paste(hd.im, (int(st.X(PX) - hd.x0), int(st.Y(170) - hd.base)), hd.im)
        for q in range(1, 51):                                                     # 空のマス目（番号は薄く）
            x, y = cell_xy(q)
            d.rounded_rectangle([st.X(x), st.Y(y), st.X(x + CS), st.Y(y + CS)], radius=st.R(14), fill=rgb("#1b2d5c"), outline=rgb("#3b5391"), width=st.lw(3))
        self.base_empty = base.copy()
        dim = {q: text_sprite(str(q), 26 * k, "#6f82b8") for q in range(1, 51)}
        for q, sp in dim.items():
            x, y = cell_xy(q); base.paste(sp.im, (int(st.X(x + CS / 2) - sp.x0 - sp.tw / 2), int(st.Y(y + CS / 2 + 9) - sp.base)), sp.im)
        self.base = base
        self.num = {q: text_sprite(str(q), 28 * k, "#ffffff") for q in range(1, 51)}
        self.cat_of = {}
        for ci, (_s, _n, (a, b), col, _sub) in enumerate(CATS):
            for q in range(a, b + 1): self.cat_of[q] = ci
        self.names = [text_sprite(n, 34 * k, "#ffffff") for _s, n, _r, _c, _x in CATS]
        self.subs = [text_sprite(x, 21 * k, "#9fb2e0", bold=False) for _s, _n, _r, _c, x in CATS]
        self.cnt = [{v: text_sprite(f"{v}問", 34 * k, c) for v in range(0, b - a + 2)} for _s, _n, (a, b), c, _x in CATS]
        self.rng = [text_sprite(f"問{a}〜{b}", 22 * k, "#9fb2e0", bold=False) for _s, _n, (a, b), _c, _x in CATS]
        self.forty = pill_sprite("全体の4割", 24 * k, 150 * k, 40 * k, "#ffd84d", "#12224a")
        self.menjo = text_sprite("※ 登録講習を修了した人は 問46〜50 が免除（45問・13:10開始）", 26 * k, "#d9c8ff")
        self.ticks = {v: text_sprite(str(v), 28 * k, "#9fb2e0") for v in range(0, 51, 10)}
        self.band_lab = text_sprite("直近10年の合格点 33〜38点", 34 * k, "#ffd84d")
        self.tip = {v: text_sprite(f"{v}点", 40 * k, "#ffffff") for v in range(0, GOAL + 1)}
        self.goal = text_sprite(f"目標 {GOAL}点", 40 * k, "#ffffff")
        self.l1 = text_sprite("50問中 38点 ＝ 12問まちがえても届く", 34 * k, "#ffffff")
        self.l2 = text_sprite("38点なら、直近10年のどの年でも合格", 30 * k, "#cfdcff", bold=False)
        self.ov = text_sprite("合格点（毎年変わる）", 30 * k, "#cfdcff")

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; k = self.k
        g = sg(t, 0.2, 2.6)
        st.begin(self.base if g >= 0.999 else Image.blend(self.base_empty, self.base, g) if g > 0.001 else self.base_empty)
        d = st.d
        # マス目に色をつける
        for ci, (sname, _n, (a, b), col, _x) in enumerate(CATS):
            t0 = NAT[STEPS.index(sname)]; n = b - a + 1; dt = min(0.14, 2.2 / n)
            for q in range(a, b + 1):
                kq = sg(t, t0 + 0.4 + (q - a) * dt, t0 + 0.75 + (q - a) * dt)
                if kq <= 0.01: continue
                x, y = cell_xy(q); pop = 1 + 0.18 * math.sin(math.pi * kq)
                cx, cy, half = x + CS / 2, y + CS / 2, CS / 2 * pop
                st.rrect(cx - half, cy - half, 2 * half, 2 * half, 14, col, kq)
                if step == STEPS.index(sname) and kq >= 1:                         # いま話している科目はゆっくり光る
                    pulse = 0.5 + 0.5 * math.sin(r * 2.6 + q * 0.35)
                    d.rounded_rectangle([st.X(x - 4), st.Y(y - 4), st.X(x + CS + 4), st.Y(y + CS + 4)], radius=st.R(16), outline=(255, 255, 255, int(90 + 110 * pulse)), width=st.lw(4))
                self.T(self.num[q], cx, cy + 10, kq, "center")
        # 右の科目の一覧
        for ci, (sname, _n, (a, b), col, _x) in enumerate(CATS):
            t0 = NAT[STEPS.index(sname)]; al = sg(t, t0 + 0.1, t0 + 0.6)
            if al <= 0.01: continue
            y = RY + ci * RH; n = b - a + 1
            st.dot(PX + 14, y - 12, 12, col, al)
            self.T(self.names[ci], PX + 40, y, al)
            self.T(self.rng[ci], PX + 40 + self.names[ci].tw / SS / k + 16, y - 2, al)
            kb = sg(t, t0 + 0.5, t0 + 2.2); v = int(round(kb * n))
            self.T(self.cnt[ci][v], 1840 - self.cnt[ci][v].tw / SS / k, y, al)                         # 右寄せ
            st.rrect(PX + 40, y + 18, 560, 14, 7, "#22356b", al)
            if kb > 0.01: st.rrect(PX + 40, y + 18, max(14, 560 * n / 20 * kb), 14, 7, col, al)
            self.T(self.subs[ci], PX + 40, y + 58, al)
            if sname == "gyouhou":
                fa = sg(t, t0 + 2.6, t0 + 3.2)
                if fa > 0.01: st.paste(self.forty, st.X(1560), st.Y(y - 36), fa)
        ma = sg(t, NAT[5] + 1.0, NAT[5] + 1.6)
        if ma > 0.01: self.T(self.menjo, GX, 660, ma)
        # 合格点のメーター（全体を暗くして手前に出す）
        if t >= NAT[6]:
            t6 = NAT[6]; ov = sg(t, t6, t6 + 0.8)
            d.rectangle([0, int(st.Y(120)), st.size[0], st.size[1]], fill=BG_RGB + (int(235 * ov),))
            fa = sg(t, t6 + 0.4, t6 + 1.0)
            self.T(self.ov, MX0, MY - 70, fa)
            st.rrect(MX0, MY, MX1 - MX0, 56, 28, "#22356b", fa)
            for v, sp in self.ticks.items():
                d.line([(st.X(mx(v)), st.Y(MY + 60)), (st.X(mx(v)), st.Y(MY + 72))], fill=(159, 178, 224, int(255 * fa)), width=st.lw(3))
                self.T(sp, mx(v), MY + 108, fa, "center")
            ba = sg(t, t6 + 1.0, t6 + 1.6)
            kf = sg(t, t6 + 1.8, t6 + 4.4); v = int(round(kf * GOAL))
            if kf > 0.005: st.rrect(MX0, MY, max(56, (mx(GOAL) - MX0) * kf), 56, 28, "#ff5c7a", fa)
            if ba > 0.01:                                                          # 合格点の帯は、伸びる棒の上に重ねる
                st.rrect(mx(BAND[0]), MY - 22, mx(BAND[1]) - mx(BAND[0]), 100, 14, "#ffd84d", 0.30 * ba, outline="#ffd84d", ow=3)
                self.T(self.band_lab, (mx(BAND[0]) + mx(BAND[1])) / 2, MY - 40, ba, "center")
            if kf > 0.005:
                tx = lerp(MX0, mx(GOAL), kf)
                d.polygon([(st.X(tx), st.Y(MY + 132)), (st.X(tx - 14), st.Y(MY + 156)), (st.X(tx + 14), st.Y(MY + 156))], fill=(255, 255, 255, 255))
                self.T(self.goal if kf >= 1 else self.tip[v], tx, MY + 200, 1.0, "center")
            la = sg(t, t6 + 4.6, t6 + 5.2)
            if la > 0.01:
                self.T(self.l1, MX0, MY + 290, la)
                self.T(self.l2, MX0, MY + 345, sg(t, t6 + 5.0, t6 + 5.6))
        return st.frame()
