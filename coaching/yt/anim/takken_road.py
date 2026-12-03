# -*- coding: utf-8 -*-
"""宅建の1年の流れ（本編用・横長）: 12月に勉強を始めて、7月に申込み、10月に試験、11月に発表、合格後に登録・宅建士証。
道の上を「あなた」の印が進み、節目ごとにカードが出る。日程は不動産適正取引推進機構の『例年の日程』（試験は10月の第3日曜日）にもとづく。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, clamp, lerp, pill_sprite, rgb, sg, text_sprite, vgrad

STEPS = ("start", "study", "apply", "exam", "result", "register")
NAT = (0, 3.5, 9, 12.5, 16, 19.5, 25)
LOOP = ()
BG_RGB = (15, 30, 61)
RY = 470                                       # 道の高さ
MONTHS = ("12月", "1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月", "1月", "2月", "3月")
def X(m): return 140 + m * 110                  # m = 2026年12月から数えた月

# (ステップ, 月の位置, 上/下, カードの中心 x, 札, 題, 説明の行, 色)
CARDS = (("start", 0, "up", None, "2026年12月〜", "勉強スタート", ("目安は 300〜400時間",), "#4f8ef7"),
         ("study", 3.4, "down", 520, "12月〜6月", "STUDY", ("1日1時間 × 約210日",), "#2fbf71"),
         ("apply", 7, "up", None, "2027年7月", "受験申込み", ("ネット 7月上旬〜下旬", "郵送 7月上旬〜中旬"), "#ff9f43"),
         ("exam", 10, "down", None, "10月17日（日）見込み", "本試験", ("13:00〜15:00・50問",), "#ff5c7a"),
         ("result", 11.8, "up", None, "11月下旬", "合格発表", ("合格率は 17〜19%",), "#2ec4d6"),
         ("register", 13.7, "down", 1640, "合格後", "登録 → 宅建士証", ("実務2年未満は登録実務講習",), "#b58cff"))
WALK = ((0.0, 0), (4.0, 0), (8.6, 6.6), (9.4, 6.6), (10.4, 7), (12.8, 7), (14.2, 10), (16.3, 10), (17.3, 11.8), (19.8, 11.8), (22.8, 15))   # (場面の時刻, 月)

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
            tp = 46
            while tp > 30 and text_sprite(title, tp * k, "#ffffff").tw / SS > 1780 * k: tp -= 2
            ts = text_sprite(title, tp * k, "#ffffff"); base.paste(ts.im, (int(st.X(70) - ts.x0), int(st.Y(84) - ts.base)), ts.im)
        d.line([(st.X(70), st.Y(108)), (st.X(1850), st.Y(108))], fill=rgb("#3b5391"), width=4)
        d.rounded_rectangle([st.X(90), st.Y(RY - 20), st.X(1850), st.Y(RY + 20)], radius=st.R(20), fill=rgb("#2a3f75"), outline=rgb("#4a62a3"), width=st.lw(3))
        self.months = [text_sprite(s, 20 * k, "#dfe8ff") for s in MONTHS]         # 道の上の月（進んだ道の色の上に毎回描く）
        for m, s in ((1, "2027年"), (13, "2028年")):
            sp = text_sprite(s, 20 * k, "#6f82b8", bold=False)
            base.paste(sp.im, (int(st.X(X(m) - 40) - sp.x0), int(st.Y(RY + 48) - sp.base)), sp.im)
        self.base = base
        self.cards = []
        for (sname, m, side, cx, pill, ttl, lines, col) in CARDS:
            cw = 390; ch = 70 + (80 if sname == "study" else 50) + 34 * len(lines) + 12
            cx = cx if cx is not None else min(1850 - cw / 2, max(70 + cw / 2, X(m)))
            y0 = RY - 140 - ch if side == "up" else RY + 75
            ims = {}
            for act in (False, True):
                im = Image.new("RGBA", (int(cw * k * SS), int(ch * k * SS)), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
                dd.rounded_rectangle([2, 2, im.size[0] - 3, im.size[1] - 3], radius=int(22 * k * SS), fill=rgb("#1b2d5e") + (245,),
                                     outline=rgb(col) + ((255,) if act else (150,)), width=int((6 if act else 3) * k * SS))
                pl = pill_sprite(pill, 23 * k, text_sprite(pill, 23 * k, "#000000").tw / SS + 36 * k, 40 * k, "#ffd84d", "#12224a")
                im.alpha_composite(pl, (int(20 * k * SS), int(16 * k * SS)))
                yy = 16 + 40 + 14
                if sname != "study":
                    sp = text_sprite(ttl, 38 * k, "#ffffff"); im.alpha_composite(sp.im, (int(20 * k * SS - sp.x0), int((yy + 40) * k * SS - sp.base))); yy += 52
                else: yy += 80
                for ln in lines:
                    sp = text_sprite(ln, 24 * k, "#c9d6f5", bold=False); im.alpha_composite(sp.im, (int(20 * k * SS - sp.x0), int((yy + 26) * k * SS - sp.base))); yy += 34
                ims[act] = im
            self.cards.append(dict(step=STEPS.index(sname), m=m, side=side, x=cx - cw / 2, y=y0, w=cw, h=ch, col=col, ims=ims))
        self.hours = {v: text_sprite(f"勉強 {v}時間", 46 * k, "#ffffff") for v in range(0, 201, 10)}
        self.you = pill_sprite("あなた", 22 * k, 104 * k, 36 * k, "#ffffff", "#12224a")
        self.goal = text_sprite("宅建士証", 24 * k, "#12224a")

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; k = self.k
        st.begin(self.base); d = st.d
        m = walk_m(t); wx = X(m)
        if wx > X(0) + 1:                                                          # 進んだぶんの道を光らせる
            st.rrect(X(0) - 16, RY - 17, wx - X(0) + 32, 34, 17, "#ffd84d", 0.30)
            st.rrect(X(0) - 6, RY + 13, wx - X(0) + 12, 6, 3, "#ffd84d", 0.95)
        for mm, sp in enumerate(self.months): self.T(sp, X(mm), RY + 8, 1.0, "center")
        for c in self.cards:                                                       # カード
            t0 = NAT[c["step"]]; a = sg(t, t0 + 0.2, t0 + 0.8)
            if a <= 0.01: continue
            px = X(c["m"]); top = c["side"] == "up"
            y1 = c["y"] + (c["h"] if top else 0); y2 = RY - 20 if top else RY + 20      # 点は道のふち（月の字を隠さない）
            d.line([(st.X(px), st.Y(y1)), (st.X(px), st.Y(y2))], fill=rgb(c["col"]) + (int(220 * a),), width=st.lw(4))
            st.dot(px, y2, 10, c["col"], a, outline="#ffffff", ow=3)
            dy = (1 - a) * (24 if top else -24)
            st.paste(c["ims"][c["step"] == step], st.X(c["x"]), st.Y(c["y"] + dy), a)
            if STEPS[c["step"]] == "study":
                kh = sg(t, NAT[1] + 0.6, NAT[1] + 5.0); v = int(kh * 20) * 10
                self.T(self.hours[v], c["x"] + 20, c["y"] + dy + 112, a)
                st.rrect(c["x"] + 20, c["y"] + dy + 124, c["w"] - 40, 12, 6, "#22356b", a)
                if kh > 0.01: st.rrect(c["x"] + 20, c["y"] + dy + 124, (c["w"] - 40) * kh, 12, 6, "#2fbf71", a)
        ga = sg(t, NAT[5] + 3.3, NAT[5] + 4.0)                                    # ゴールの宅建士証
        if ga > 0.01:
            gx, gy = X(15), RY - 250
            st.glow(gx, gy + 38, 120, "#ffd84d", ga * (0.55 + 0.25 * math.sin(r * 3)))
            st.rrect(gx - 70, gy, 140, 84, 12, "#fff6d6", ga, outline="#ffd84d", ow=4)
            st.rrect(gx - 58, gy + 14, 22, 30, 4, "#9fb2e0", ga)
            self.T(self.goal, gx + 14, gy + 54, ga, "center")
        moving = abs(walk_m(t + 0.05) - m) > 0.002                                # あなたの印
        hop = abs(math.sin(r * 9)) * 10 if moving else 3 * math.sin(r * 2.2) + 3
        d.ellipse([st.X(wx - 22), st.Y(RY - 6), st.X(wx + 22), st.Y(RY + 6)], fill=(0, 0, 0, 90))
        py = RY - 58 - hop
        d.polygon([(st.X(wx - 16), st.Y(py + 10)), (st.X(wx + 16), st.Y(py + 10)), (st.X(wx), st.Y(RY - 8 - hop * 0.3))], fill=rgb("#ffd84d") + (255,))
        st.dot(wx, py, 24, "#ffd84d", outline="#ffffff", ow=4); st.dot(wx, py, 9, "#ffffff")
        st.paste(self.you, st.X(wx) - self.you.size[0] / 2, st.Y(py - 72))
        return st.frame()
