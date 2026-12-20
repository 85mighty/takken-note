# -*- coding: utf-8 -*-
"""シナプスの伝達（神経筋接合部・アセチルコリン）。6ステップ + 導入 + まとめ。
内容は生理学の教科書に共通の流れ: 活動電位 → 電位依存性 Ca2+ チャネル → 小胞の開口分泌 → 受容体に結合 → Na+ 流入で脱分極 → コリンエステラーゼで分解。
実際は 1000 分の数秒の出来事を、ゆっくりにして見せている。"""
import math
from PIL import Image, ImageDraw
from anim.engine import SS, Stage, bezier, clamp, lerp, pill_sprite, quad, rgb, rnd, sg, text_sprite, vgrad

STEPS = ("intro", "ap", "ca", "release", "bind", "excite", "degrade", "summary")   # 台本（spec.anim.script）の並び
NAT = (0, 3, 7, 11, 16, 20, 24, 28, 31)                                              # 場面がもともと持つ区切り（秒）
CHIPS = ("①活動電位", "②Ca{2+}流入", "③放出", "④結合", "⑤興奮", "⑥分解")
VES = ((400, 740), (540, 715), (680, 740), (320, 840), (465, 835), (615, 835), (760, 840))   # 下の4つが放出される
REC = (300, 420, 540, 660, 780)
BIND = {(0, 0): 0, (0, 1): 0, (0, 2): 1, (1, 0): 1, (1, 1): 2, (1, 2): 2, (2, 0): 3, (2, 1): 3, (3, 0): 4, (3, 1): 4}   # (小胞, 粒) → 結合する受容体
LABELS = (("軸索", 496, 452, 470), ("軸索終末", 600, 285, 712), ("シナプス小胞", 702, 400, 740), ("Ca{2+}チャネル", 893, 220, 812),
          ("シナプス間隙", 977, 275, 985), ("受容体", 1061, 278, 1055), ("シナプス後細胞", 1183, 200, 1200))                # (文字, 文字の高さ（場面の座標）, 指す先 x, y)
DESC = ("電気の信号が軸索の終末に届く", "Ca{2+}チャネルが開き、Ca{2+}が入る", "小胞が膜と融合して放出（開口分泌）", "アセチルコリンが受容体に結合", "Na{+}が流れ込み、脱分極する", "コリンエステラーゼが分解する")
LOOP = ("ap", "ca", "release", "bind", "excite", "degrade")                           # 1枚で長く話すとき、くり返して見せてよいステップ
LEGEND = (("Ca{2+}", "#ff9f43", 0.5), ("アセチルコリン", "#3fe08a", 11), ("Na{+}", "#ff6fa3", 20), ("分解酵素（コリンエステラーゼ）", "#b58cff", 24))
BG0, BG1 = "#0f1e3d", "#16295a"
BG_RGB = (15, 30, 61)

def term_path():
    p = [(450, 380), (450, 590)]
    p += bezier((450, 590), (450, 660), (220, 640), (220, 760)); p.append((220, 880))
    p += quad((220, 880), (220, 940), (280, 940)); p.append((800, 940))
    p += quad((800, 940), (860, 940), (860, 880)); p.append((860, 760))
    p += bezier((860, 760), (860, 640), (630, 660), (630, 590)); p.append((630, 380))
    return p

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title=""):
        """layout: tall = ショート（上に札の列・下に色の説明）／ wide = 本編 16:9（右にステップの一覧と説明）"""
        self.wide = wide = layout == "wide"
        if wide: S = (h - 24 - 14) / 1020; st = Stage(w, h, S, 380 - 100 * S, 24 - 380 * S); LX, LP = 70, 30
        else: S = 0.69; st = Stage(w, h, S, 276.0, 70 - 380 * S); LX, LP = 84, 28
        self.st = st; W, H = st.size
        self.poly = st.pts(term_path())
        self.term_mask = Image.new("L", (W, H), 0); ImageDraw.Draw(self.term_mask).polygon(self.poly, fill=255)
        cb = [st.X(160), st.Y(1030), st.X(920), st.Y(1400)]
        self.cell_mask = Image.new("L", (W, H), 0); ImageDraw.Draw(self.cell_mask).rounded_rectangle(cb, radius=st.R(46), fill=255)
        base = vgrad((W, H), BG0, BG1)
        base.paste(vgrad((W, H), "#e9917a", "#bd5a44").crop((0, int(cb[1]), W, int(cb[3]))).resize((W, H)), (0, 0), self.cell_mask)
        base.paste(vgrad((W, int(st.Y(940) - st.Y(380))), "#7fb0f2", "#3c6ec2").resize((W, H)), (0, 0), self.term_mask)   # 軸索終末は上から下へ濃くなる
        d = ImageDraw.Draw(base)
        d.rounded_rectangle(cb, radius=st.R(46), outline=rgb("#ffe0d6"), width=st.lw(6))
        self._outline(d, "#d6e6ff", 6)
        cap = text_sprite("（筋細胞など）", 20, "#ffe9e2", bold=False)
        base.paste(cap.im, (int(st.X(540) - cap.tw / 2 - cap.x0), int(st.Y(1370) - cap.base)), cap.im)
        self.base0 = base
        lab = base.copy(); d = ImageDraw.Draw(lab, "RGBA")
        for s, ly, tx, ty in LABELS:
            sp = text_sprite(s, LP, "#e3ecff"); y = st.Y(ly) / SS
            lab.paste(sp.im, (int(LX * SS - sp.x0), int(y * SS - sp.base)), sp.im)
            px, py = st.X(tx), st.Y(ty)
            d.line([(LX * SS + sp.tw + 8 * SS, (y - 10) * SS), (px, py)], fill=(255, 255, 255, 150), width=3)
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 255, 255, 255))
        self.base1 = lab
        states = {"off": ("#ffffff", "#aebfe6", 0.16), "done": ("#ffffff", "#12224a", 0.85), "on": ("#ffd84d", "#12224a", 1.0)}
        if wide:                                                               # 右の欄: 題名・ステップの一覧（札 + ひとこと）・色の説明
            x0 = self.px0 = int(st.X(960) / SS) + 70; cw, chh, cp = 250, 54, 28
            self.chip_xy = [(x0, 136 + i * 96) for i in range(6)]
            self.desc = [{k: text_sprite(s, 27, c, bold=(k == "on")) for k, c in (("on", "#ffffff"), ("off", "#8296c4"))} for s in DESC]
            tp_ = 46
            while tp_ > 30 and text_sprite(title or " ", tp_, "#ffffff").tw / SS > w - x0 - 40: tp_ -= 2
            ts_ = text_sprite(title, tp_, "#ffffff") if title else None
            for bimg in (base, lab):
                if ts_: bimg.paste(ts_.im, (int(x0 * SS - ts_.x0), int(84 * SS - ts_.base)), ts_.im)
                ImageDraw.Draw(bimg).line([(x0 * SS, 106 * SS), ((w - 50) * SS, 106 * SS)], fill=rgb("#3b5391"), width=4)
            lg = [(x0, 136 + 6 * 96 + 28), (x0 + 250, 136 + 6 * 96 + 28), (x0, 136 + 6 * 96 + 72), (x0 + 250, 136 + 6 * 96 + 72)]; lgp = 24
        else:
            cw, chh, cp = (w - 88 - 5 * 8) / 6, 46, 24
            self.chip_xy = [(44 + i * (cw + 8), 12) for i in range(6)]
            lg, lgp = None, 22
        self.chips = [{k: pill_sprite(t, cp, cw, chh, bg, fg, a) for k, (bg, fg, a) in states.items()} for t in CHIPS]
        self.tag = pill_sprite("活動電位 ↓", 26 if not wide else 30, 190 if not wide else 220, 50 if not wide else 58, "#ffd84d", "#12224a")
        self.fire = text_sprite("興奮！", 62 * S / 0.69, "#fffbe0", stroke=5, stroke_color="#9a3a22")
        self.legend = [text_sprite(s, lgp, "#e3ecff", bold=False) for s, _c, _t in LEGEND]
        if lg is None:                                                         # 縦: 下に1列（出てくる順に左から）
            lg, lx = [], 44
            for sp in self.legend: lg.append((lx, 806)); lx += 26 + sp.tw / SS + 24
        self.legend_xy = lg
        bh = max(2, int(st.R(80))); bw = int(cb[2] - cb[0])
        g = Image.linear_gradient("L").resize((bw, bh // 2), Image.BILINEAR).point(lambda v: int(v * 0.9))
        self.band = Image.new("L", (bw, bh // 2 * 2), 0); self.band.paste(g, (0, 0)); self.band.paste(g.transpose(Image.FLIP_TOP_BOTTOM), (0, bh // 2))
        self.cell_fill = self.cell_mask.crop((int(cb[0]), int(cb[1]), int(cb[2]), int(cb[3]))); self.cb = cb

    def _outline(self, d, color, w, a=1.0):
        p = self.poly + [self.poly[0]]
        d.line(p, fill=rgb(color) + (int(255 * a),), width=self.st.lw(w), joint="curve")

    # ---- 動くもの ----
    def ves_pos(self, i, t):
        x, y = VES[i]
        r = self.tr
        if i < 3: return x + 4 * math.sin(r * 0.9 + i), y + 5 * math.sin(r * 0.7 + i * 2)
        k = sg(t, 11.2, 12.6)
        return x + 3 * math.sin(r * 0.9 + i) * (1 - k), lerp(y + 4 * math.sin(r * 0.7 + i * 2) * (1 - k), 898, k)

    def ach(self, j, k, t):
        n = j * 6 + k; vx, vy = self.ves_pos(j + 3, t)
        r = self.tr; ang = k * math.pi / 3 + j * 0.35 + r * 0.4; sx, sy = vx + 20 * math.cos(ang), vy + 20 * math.sin(ang)
        tr = 13.0 + k * 0.14 + j * 0.1
        cx, cy = VES[j + 3][0] + (rnd(n) - 0.5) * 170, 962 + rnd(n + 50) * 48
        jx, jy = 8 * math.sin(r * 1.3 + n), 5 * math.cos(r * 1.1 + n * 2)
        kr = sg(t, tr, tr + 1.4); x, y = lerp(sx, cx + jx, kr), lerp(sy, cy + jy, kr)
        b = BIND.get((j, k))
        if b is not None:
            bx, by = REC[b] + (9 if k % 2 else -9), 1021
            kb = sg(t, 16.4 + rnd(n) * 0.6, 18.0 + rnd(n) * 0.3); ku = sg(t, 24.6 + rnd(n) * 0.5, 25.6 + rnd(n) * 0.5)
            x, y = lerp(lerp(x, bx, kb), cx + jx, ku), lerp(lerp(y, by, kb), cy + jy - 10, ku)
        td = (26.0 if b is not None else 25.2) + rnd(n + 7) * 1.6
        return x, y, td, sg(t, tr, tr + 0.3)

    def rec_open(self, i, t): return sg(t, 17.9 + i * 0.05, 18.5 + i * 0.05) * (1 - sg(t, 25.4, 26.2))

    def draw(self, t, step, tr=None):
        """t = 場面の時刻（NAT の目盛り）、step = いまのステップ番号、tr = 実際の時刻（止めて見せている間も、粒がゆらゆら動くように）"""
        self.tr = r = t if tr is None else tr
        st = self.st; la = sg(t, 0.3, 1.4)
        st.begin(self.base1 if la >= 0.999 else self.base0 if la <= 0.001 else Image.blend(self.base0, self.base1, la))
        d = st.d
        # 興奮（シナプス後細胞が光る）
        e = sg(t, 20.8, 22.3) * (1 - sg(t, 24.0, 24.7))
        if e > 0.01:
            cb = self.cb
            st.alpha("#fff27a", self.cell_fill, cb[0], cb[1], 0.38 * e)
            for w_ in range(3):
                ph = (r / 1.5 + w_ / 3) % 1
                st.alpha("#ffffff", self.band, cb[0], st.Y(1040 + ph * 360) - self.band.size[1] / 2, 0.55 * e * (1 - ph), clip=self.cell_mask)
            st.text(self.fire, (st.X(540)) / SS, (st.Y(1300)) / SS, e, align="center")
        # 活動電位（軸索を下りてくる光）
        a = sg(t, 3, 3.4) * (1 - sg(t, 6.2, 7.0)); yp = lerp(330, 830, clamp((t - 3) / 3.1))
        if a > 0.01:
            st.glow(540, yp, 300, "#fff68c", a, clip=self.term_mask)
            self._outline(d, "#d6e6ff", 6)
        a2 = sg(t, 4.6, 5.4) * (1 - sg(t, 6.3, 7.0))
        if a2 > 0.01: self._outline(d, "#fff27a", 10, a2)
        # Ca2+ チャネル
        o = sg(t, 7.3, 8) * (1 - sg(t, 10.9, 11.6))
        for x in (220, 860):
            if o > 0.01: st.glow(x, 800, 44, "#fff27a", 0.75 * o)
            dd = 14 * o; col = "#ffcf6b" if o > 0.3 else "#f0a23c"
            st.rrect(x - 19, 770 - dd, 38, 24, 8, col, outline="#7a4a00"); st.rrect(x - 19, 806 + dd, 38, 24, 8, col, outline="#7a4a00")
        # Ca2+
        for sd in range(2):
            for q in range(9):
                n = sd * 20 + q; dr = -1 if sd else 1; wx = 860 if sd else 220
                x = wx - dr * (30 + rnd(n) * 80) + 4 * math.sin(r * 1.7 + n); y = 725 + rnd(n + 3) * 150 + 4 * math.cos(r * 1.4 + n); al = 1.0
                if q < 6:
                    tc = 7.9 + q * 0.3; k1, k2 = sg(t, tc, tc + 0.6), sg(t, tc + 0.6, tc + 1.4)
                    ix, iy = wx + dr * (70 + rnd(n + 9) * 150), 735 + rnd(n + 11) * 130
                    x, y = lerp(lerp(x, wx, k1), ix, k2), lerp(lerp(y, 800, k1), iy, k2); al = 0.0 if t > 11.6 else 1 - sg(t, 11.0, 11.6)
                st.dot(x, y, 12, "#ff9f43", al, outline="#ffffff")
        # シナプス小胞
        for i in range(7):
            x, y = self.ves_pos(i, t); al, op = 1.0, 0.0
            if i >= 3: op, al = sg(t, 12.6, 13.4), 1 - sg(t, 14.6, 15.8)
            if al <= 0.01: continue
            A = int(255 * al)
            if op > 0.01: d.line([(st.X(x - 30 * op), st.Y(940)), (st.X(x + 30 * op), st.Y(940))], fill=rgb("#3c6ec2") + (A,), width=st.lw(9))
            gap = math.degrees(0.75 * op); box = [st.X(x - 44), st.Y(y - 44), st.X(x + 44), st.Y(y + 44)]
            if gap > 0.5: d.chord(box, 90 + gap, 450 - gap, fill=(244, 248, 255, int(245 * al)))
            else: d.ellipse(box, fill=(244, 248, 255, int(245 * al)))
            d.arc(box, 90 + gap, 450 - gap, fill=rgb("#a9c7f7") + (A,), width=st.lw(5))
            if i < 3 or t < 11:
                for k in range(6):
                    ang = k * math.pi / 3 + (i * 0.5 if i < 3 else (i - 3) * 0.35) + r * 0.4
                    st.dot(x + 20 * math.cos(ang), y + 20 * math.sin(ang), 9, "#2fbf71")
        # 受容体
        for i, rx in enumerate(REC):
            b = self.rec_open(i, t); dd = 6 * b
            if b > 0.01: st.glow(rx, 1040, 56, "#fff27a", 0.8 * b)
            col = "#fff0a0" if b > 0.4 else "#ffd766"
            st.rrect(rx - 24 - dd, 1010, 15, 68, 6, col, outline="#7a5a00"); st.rrect(rx + 9 + dd, 1010, 15, 68, 6, col, outline="#7a5a00")
            if b < 0.6: d.rectangle([st.X(rx - 9), st.Y(1042), st.X(rx + 9), st.Y(1050)], fill=rgb("#b8862a") + (int(255 * (1 - b / 0.6)),))
        # Na+
        if 19.6 < t < 25:
            for i, rx in enumerate(REC):
                for m in range(6):
                    n = 300 + i * 10 + m; ts = 20.2 + m * 0.5 + i * 0.07
                    if t < ts - 0.6: continue
                    k1, k2 = sg(t, ts, ts + 0.5), sg(t, ts + 0.5, ts + 1.3)
                    sx, sy = rx + (rnd(n) - 0.5) * 70, 972 + rnd(n + 1) * 20; ex, ey = rx + (rnd(n + 2) - 0.5) * 110, 1150 + rnd(n + 3) * 150
                    x, y = lerp(lerp(sx, rx, k1), ex, k2), lerp(lerp(sy, 1040, k1), ey, k2)
                    al = sg(t, ts - 0.6, ts - 0.2) * (1 - sg(t, ts + 1.3, ts + 1.7))
                    if al <= 0.01: continue
                    st.dot(x, y, 13, "#ff6fa3", al, outline="#ffffff"); A = int(255 * al)
                    d.rectangle([st.X(x - 7), st.Y(y - 1.8), st.X(x + 7), st.Y(y + 1.8)], fill=(255, 255, 255, A)); d.rectangle([st.X(x - 1.8), st.Y(y - 7), st.X(x + 1.8), st.Y(y + 7)], fill=(255, 255, 255, A))
        # アセチルコリン
        if t >= 11:
            for j in range(4):
                for k in range(6):
                    x, y, td, rel = self.ach(j, k, t); kd = sg(t, td, td + 0.9)
                    if kd >= 1: continue
                    if kd > 0:                                                     # 分解: 2つに割れて消える（コリンと酢酸）
                        sp = 20 * kd; st.dot(x - sp, y - sp * 0.4, 8, "#9df0bd", 1 - kd); st.dot(x + sp, y + sp * 0.4, 8, "#2fbf71", 1 - kd)
                    elif rel < 0.5: st.dot(x, y, 9, "#2fbf71")
                    else: st.dot(x, y, 11, "#3fe08a", outline="#ffffff")
        # 分解酵素
        en = sg(t, 24.0, 24.9) * (1 - sg(t, 28.4, 29.4))
        if en > 0.01:
            for i, (ex, dr) in enumerate(((250, -1), (545, 1), (835, -1))):
                x, y = ex + 26 * math.sin(r * 1.5 + i * 2), 987 + 7 * math.cos(r * 1.9 + i)
                mo = math.degrees(0.25 + 0.3 * abs(math.sin(r * 5 + i))); rot = 0 if dr > 0 else 180; A = int(255 * en)
                d.pieslice([st.X(x - 26), st.Y(y - 26), st.X(x + 26), st.Y(y + 26)], rot + mo, rot - mo + 360, fill=rgb("#b58cff") + (A,), outline=(255, 255, 255, A), width=st.lw(2.5))
        # 上の札（いまどのステップか）
        for i in range(6):
            k = "on" if (step == i + 1 or step == 7) else "done" if step > i + 1 else "off"
            cx, cy = self.chip_xy[i]; st.paste(self.chips[i][k], cx * SS, cy * SS)
            if self.wide: st.text(self.desc[i]["on" if k == "on" else "off"], cx + 4, cy + 54 + 30)
        if a > 0.01:
            ty = min(st.Y(700), max(st.Y(410), st.Y(yp))) / SS
            st.paste(self.tag, (st.X(630) / SS + 36) * SS, ty * SS - self.tag.size[1] / 2, a)
        # 色の説明（出てきた順に現れる）
        for (s, col, ts), sp, (lx, ly) in zip(LEGEND, self.legend, self.legend_xy):
            al = sg(t, ts, ts + 0.6)
            if al <= 0.01: break
            A = int(255 * al); cx, cy = (lx + 10) * SS, (ly - 8) * SS
            d.ellipse([cx - 9 * SS, cy - 9 * SS, cx + 9 * SS, cy + 9 * SS], fill=rgb(col) + (A,), outline=(255, 255, 255, A), width=3)
            st.text(sp, lx + 26, ly, al)
        return st.frame()
