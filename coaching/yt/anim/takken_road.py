# -*- coding: utf-8 -*-
"""宅建の1年の流れ（本編用・横長）。スマホでも読めるように、いまの節目のカードだけを大きく出す。
道の上を「あなた」の印が進み、通った節目には名前の旗が残る。日程は不動産適正取引推進機構の『例年の日程』（試験は10月の第3日曜日）にもとづく。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, clamp, lerp, pill_sprite, rgb, sg, text_sprite, vgrad

VERSION = 2
STEPS = ("start", "study", "apply", "exam", "result", "register")
NAT = (0, 3.5, 9, 12.5, 16, 19.5, 25)
LOOP = ()
BG_RGB = (15, 30, 61)
RY = 590                                       # 道の高さ
MONTHS = ("12月", "1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月", "1月", "2月", "3月")
def X(m): return 140 + m * 110                  # m = 2026年12月から数えた月

# (ステップ, 月の位置, 旗の名前, カードの札, カードの題, 説明, 色)
CARDS = (("start", 0, "スタート", "2026年12月〜", "勉強スタート", ("目安は 300〜400時間",), "#4f8ef7"),
         ("study", 3.4, "インプット", "12月〜6月", "STUDY", ("1日1時間 × 約210日",), "#2fbf71"),
         ("apply", 7, "申込み", "2027年7月", "受験申込み", ("ネット 7月下旬まで・郵送 7月中旬まで",), "#ff9f43"),
         ("exam", 10, "本試験", "10月17日（日）見込み", "本試験", ("13:00〜15:00・50問",), "#ff5c7a"),
         ("result", 11.8, "発表", "11月下旬", "合格発表", ("合格すると合格証書が届く",), "#2ec4d6"),
         ("register", 13.7, "宅建士証", "合格後", "登録 → 宅建士証", ("実務2年未満は先に登録実務講習",), "#b58cff"))
WALK = ((0.0, 0), (4.0, 0), (8.6, 6.6), (9.4, 6.6), (10.4, 7), (12.8, 7), (14.2, 10), (16.3, 10), (17.3, 11.8), (19.8, 11.8), (22.8, 15))
CW, CX0, CY0 = 1060, 430, 138                   # 大きなカード（いまの節目だけ）

def walk_m(t):
    if t <= WALK[0][0]: return WALK[0][1]
    for (t0, m0), (t1, m1) in zip(WALK, WALK[1:]):
        if t <= t1:
            u = clamp((t - t0) / max(1e-6, t1 - t0)); u = u * u * (3 - 2 * u); return lerp(m0, m1, u)
    return WALK[-1][1]

class Scene:
    def __init__(self, w=1920, h=834, layout="wide", title=""):
        if layout != "wide": raise ValueError("takken_road は横長（本編）専用です")
        k = self.k = min(w / 1920, h / 834)
        self.st = st = Stage(w, h, k, (w - 1920 * k) / 2, 0)
        W, H = st.size
        base = vgrad((W, H), "#0f1e3d", "#16295a"); d = ImageDraw.Draw(base, "RGBA")
        if title:
            tp = 56
            while tp > 36 and text_sprite(title, tp * k, "#ffffff").tw / SS > 1780 * k: tp -= 2
            ts = text_sprite(title, tp * k, "#ffffff"); base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
        d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb("#3b5391"), width=4)
        d.rounded_rectangle([st.X(80), st.Y(RY - 26), st.X(1860), st.Y(RY + 26)], radius=st.R(26), fill=rgb("#2a3f75"), outline=rgb("#4a62a3"), width=st.lw(3))
        for m, s in ((1, "2027年"), (13, "2028年")):
            sp = text_sprite(s, 28 * k, "#8296c4")
            base.paste(sp.im, (int(st.X(X(m) - 40) - sp.x0), int(st.Y(RY - 40) - sp.base)), sp.im)
        self.base = base
        self.months = [text_sprite(s, 28 * k, "#e3ecff") for s in MONTHS]
        self.flags = [{a: text_sprite(f, px * k, c) for a, px, c in (("on", 40, "#ffffff"), ("off", 32, "#b8c7ea"))} for _s, _m, f, *_r in CARDS]
        self.cards = []
        for (sname, m, _f, pill, ttl, lines, col) in CARDS:
            ch = 40 + 54 + 20 + (96 if sname == "study" else 76) + 52 * len(lines) + 10
            im = Image.new("RGBA", (int(CW * k * SS), int(ch * k * SS)), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
            dd.rounded_rectangle([2, 2, im.size[0] - 3, im.size[1] - 3], radius=int(28 * k * SS), fill=rgb("#1b2d5e") + (250,), outline=rgb(col) + (255,), width=int(6 * k * SS))
            pw = text_sprite(pill, 32 * k, "#000000").tw / SS + 44 * k
            im.alpha_composite(pill_sprite(pill, 32 * k, pw, 54 * k, "#ffd84d", "#12224a"), (int(32 * k * SS), int(28 * k * SS)))
            yy = 28 + 54 + 18
            if sname != "study":
                sp = text_sprite(ttl, 64 * k, "#ffffff"); im.alpha_composite(sp.im, (int(32 * k * SS - sp.x0), int((yy + 64) * k * SS - sp.base))); yy += 80
            else: yy += 100
            for ln in lines:
                sp = text_sprite(ln, 40 * k, "#e3ecff"); im.alpha_composite(sp.im, (int(32 * k * SS - sp.x0), int((yy + 42) * k * SS - sp.base))); yy += 52
            self.cards.append(dict(step=STEPS.index(sname), m=m, col=col, im=im, h=ch))
        self.hours = {v: text_sprite(f"勉強 {v}時間", 64 * k, "#ffffff") for v in range(0, 201, 10)}
        self.you = pill_sprite("あなた", 30 * k, 140 * k, 48 * k, "#ffffff", "#12224a")

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; k = self.k
        st.begin(self.base); d = st.d
        m = walk_m(t); wx = X(m)
        if wx > X(0) + 1:                                                          # 進んだぶんの道を光らせる
            st.rrect(X(0) - 22, RY - 23, wx - X(0) + 44, 46, 23, "#ffd84d", 0.30)
            st.rrect(X(0) - 8, RY + 18, wx - X(0) + 16, 7, 3, "#ffd84d", 0.95)
        for mm, sp in enumerate(self.months): self.T(sp, X(mm), RY + 10, 1.0, "center")
        cur = max([i for i, c in enumerate(self.cards) if t >= NAT[c["step"]]] or [0])
        for i, c in enumerate(self.cards):                                         # 通った節目の旗（道の下）
            t0 = NAT[c["step"]]; a = sg(t, t0 + 0.2, t0 + 0.8)
            if a <= 0.01: continue
            px = X(c["m"]); on = i == cur
            d.line([(st.X(px), st.Y(RY + 26)), (st.X(px), st.Y(RY + 60))], fill=rgb(c["col"]) + (int(230 * a),), width=st.lw(4))
            st.dot(px, RY + 26, 13 if on else 10, c["col"], a, outline="#ffffff", ow=3)
            sp = self.flags[i]["on" if on else "off"]
            self.T(sp, min(1880 - sp.tw / SS / k / 2, max(40 + sp.tw / SS / k / 2, px)), RY + 108, a, "center")
        c = self.cards[cur]; t0 = NAT[c["step"]]                                   # いまの節目のカード（大きく）
        a = sg(t, t0 + 0.25, t0 + 0.75)
        if cur > 0 and a < 1:                                                      # 前のカードは先に消す
            p = self.cards[cur - 1]; pa = 1 - sg(t, t0, t0 + 0.25)
            if pa > 0.01: st.paste(p["im"], st.X(CX0), st.Y(CY0), pa)
        if a > 0.01:
            dy = (1 - a) * 24
            st.paste(c["im"], st.X(CX0), st.Y(CY0 + dy), a)
            px = X(c["m"]); bx = min(CX0 + CW - 40, max(CX0 + 40, px))
            d.line([(st.X(bx), st.Y(CY0 + c["h"] + dy)), (st.X(px), st.Y(RY - 26))], fill=rgb(c["col"]) + (int(200 * a),), width=st.lw(4))
            if STEPS[c["step"]] == "study":
                kh = sg(t, NAT[1] + 0.6, NAT[1] + 5.0); v = int(kh * 20) * 10
                self.T(self.hours[v], CX0 + 32, CY0 + dy + 28 + 54 + 18 + 66, a)
                st.rrect(CX0 + 520, CY0 + dy + 28 + 54 + 18 + 30, 480, 22, 11, "#22356b", a)
                if kh > 0.01: st.rrect(CX0 + 520, CY0 + dy + 28 + 54 + 18 + 30, max(22, 480 * kh), 22, 11, "#2fbf71", a)
        ga = sg(t, NAT[5] + 3.3, NAT[5] + 4.0)                                    # ゴールを光らせる
        if ga > 0.01: st.glow(X(15), RY, 110, "#ffd84d", ga * (0.6 + 0.25 * math.sin(r * 3)))
        moving = abs(walk_m(t + 0.05) - m) > 0.002                                # あなたの印
        hop = abs(math.sin(r * 9)) * 12 if moving else 3 * math.sin(r * 2.2) + 3
        d.ellipse([st.X(wx - 26), st.Y(RY - 7), st.X(wx + 26), st.Y(RY + 7)], fill=(0, 0, 0, 90))
        py = RY - 70 - hop
        d.polygon([(st.X(wx - 20), st.Y(py + 12)), (st.X(wx + 20), st.Y(py + 12)), (st.X(wx), st.Y(RY - 10 - hop * 0.3))], fill=rgb("#ffd84d") + (255,))
        st.dot(wx, py, 30, "#ffd84d", outline="#ffffff", ow=5); st.dot(wx, py, 11, "#ffffff")
        st.paste(self.you, st.X(wx) - self.you.size[0] / 2, st.Y(py - 88))
        return st.frame()
