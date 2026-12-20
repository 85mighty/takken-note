# -*- coding: utf-8 -*-
"""複線図の描き方（電気工事士 技能試験）。単線図 → ①器具を並べる → ②白（接地側）を引く → ③黒（非接地側）を引く → ④スイッチからランプへ → 接続点に印と圧着マーク。
回路は一般的な例（電源・ジョイントボックス・ランプレセプタクル・スイッチ・コンセント）。特定の候補問題の正解図ではない。
spec の data（どれも省略できる）: {"title": "複線図の描き方", "sub": "4ステップ", "steps": [{"t": "器具を並べる", "d": "単線図と同じ位置に"}, …4個], "fin": {"t": "…", "d": "…"}}
ステップ = intro → s1 → s2 → s3 → s4 → fin（1ステップに1文 → 声と線が合う）。絵には部分の名前を付け、今引いている線を太く光らせる。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
STEPS = ("intro", "s1", "s2", "s3", "s4", "fin")
DUR = (3.0, 3.5, 4.2, 4.2, 3.6, 5.0)
YEL, NAVY, CARD, LINE, EDGE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391", "#c5cee0"
WHT, BLK, RET = "#ffffff", "#14171d", "#6fc3ff"
DEF = [{"t": "器具を並べる", "d": "単線図と同じ位置に描く"}, {"t": "白をランプとコンセントへ", "d": "接地側の線（白）"},
       {"t": "黒をスイッチとコンセントへ", "d": "非接地側の線（黒）"}, {"t": "スイッチからランプへ", "d": "ケーブルに残った色でつなぐ"}]
FIN = {"t": "接続点に印と圧着マーク", "d": "1.6mm 3本は小・2本は○"}

def plan(data=None):
    nat = [0.0]
    for d in DUR: nat.append(nat[-1] + d)
    return STEPS, tuple(nat), ()

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

def _hop(x0, x1, y, xc, r=18, n=10):
    """左から右へ進む線が xc で別の線をまたぐ（つながっていない印の小さな山）"""
    return [(x0, y), (xc - r, y)] + [(xc - r * math.cos(math.pi * i / n), y - r * math.sin(math.pi * i / n)) for i in range(1, n)] + [(xc + r, y), (x1, y)]

# 絵の中の座標（幅 900 × 高さ 600）
SRC = (0, 220, 140, 180)                                                          # 電源の箱 x, y, w, h
LAMP, OUT, RAD = (435, 60), (435, 540), 52
SW = (748, 200, 104, 180)                                                          # スイッチの箱
BOX, BOXR = (435, 300), 128
JW, JB, JR = (400, 270), (470, 350), (470, 230)
W_WIRES = ([(140, 270), JW], [JW, (400, 112)], [JW, (400, 488)])
B_WIRES = (_hop(140, 470, 350, 400), [JB, (748, 350)], [JB, (470, 488)])
R_WIRES = ([(748, 230), JR], [JR, (470, 112)])

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.wide = wide = layout == "wide"
        dw, dh = (1920, 834) if wide else (1080, 820)
        k = self.k = min(w / dw, h / dh)
        self.st = st = Stage(w, h, k, (w - dw * k) / 2, (h - dh * k) / 2)
        self.base = base = vgrad(st.size, "#0f1e3d", "#16295a")
        self.dw, self.dh = dw, dh; top = 0
        if wide and title:
            from PIL import ImageDraw
            d = ImageDraw.Draw(base, "RGBA"); ts = _fit(title, 56 * k, 1780 * k, "#ffffff")
            base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
            d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb(LINE), width=4); top = 100
        self.top = top
        self.ox, self.oy = (170, 122 + top) if wide else (90, 168)                 # 絵の左上（横長は右の一覧が見出しの代わり）
        self.hx = dw / 2                                                           # 見出しの中心（縦長）
        K = lambda px: px * k
        items = (data.get("steps") or DEF)[:4]; fin = data.get("fin") or FIN
        self.rows = [dict(t=it.get("t", ""), d=it.get("d", "")) for it in items] + [dict(t=fin.get("t", ""), d=fin.get("d", ""))]
        for j, r in enumerate(self.rows):
            lab = f"ステップ{j + 1}" if j < 4 else "仕上げ"
            r["pill"] = text_sprite(lab, K(36), NAVY)
            r["head"] = _fit(r["t"], K(56), (1000 if not wide else 980) * k, "#ffffff")
            r["hint"] = _fit(r["d"], K(42), 1000 * k, YEL)
            r["row_t"] = _fit(("①②③④"[j] + " " if j < 4 else "● ") + r["t"], K(42), 610 * k, "#ffffff")
            r["row_d"] = _fit(r["d"], K(34), 610 * k, "#c9d6f5", False)
        self.s_title = _fit(data.get("title") or "複線図の描き方", K(88), (940 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "4ステップで描く", K(54), (940 if not wide else 660) * k, YEL)
        self.s_tan = text_sprite("単線図", K(40), "#c9d6f5")
        T = lambda s, px, c="#ffffff": text_sprite(s, K(px), c)
        self.n_src, self.n_R, self.n_i = T("電源", 44), T("R", 54), T("イ", 40)
        self.n_lamp, self.n_sw, self.n_out, self.n_box = T("ランプ", 38), T("スイッチ", 38), T("コンセント", 38), T("ジョイントボックス", 34, "#c9d6f5")
        self.t_n = {False: T("接地側（白）", 36, "#e8eefc"), True: T("接地側（白）", 36, YEL)}
        self.t_l = {False: T("非接地側（黒）", 34, "#e8eefc"), True: T("非接地側（黒）", 34, YEL)}
        self.t_uke = {False: T("受金ねじ部", 32, "#e8eefc"), True: T("受金ねじ部", 36, YEL)}
        self.t_w = {False: T("W", 36, "#e8eefc"), True: T("W", 40, YEL)}
        self.m_sho, self.m_maru = T("小", 44, NAVY), T("○", 44, NAVY)

    # ---- 部品 ----
    def P(self, p): return (p[0] + self.ox, p[1] + self.oy)
    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x + self.ox) / SS, st.Y(y + self.oy) / SS, a, align)
    def TR(self, sp, x, y, a=1.0):                                                  # 右端をそろえる
        self.T(sp, x - sp.tw / SS / self.k, y, a)
    def TA(self, sp, x, y, a=1.0, align="left"):                                    # 画面全体の座標
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def _line(self, pts, color, w, a=1.0):
        if a <= 0.01 or len(pts) < 2: return
        st = self.st; ps = st.pts([self.P(p) for p in pts]); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.line(ps, fill=col, width=st.lw(w), joint="curve")
        R = st.R(w / 2)
        for X, Y in (ps[0], ps[-1]): st.d.ellipse([X - R, Y - R, X + R, Y + R], fill=col)

    def _wire(self, pts, u, color, a=1.0, hot=False):
        """線を u（0〜1）の所まで引く。ふちを付けて、黒い線も紺の地で見えるようにする。hot = 今引いている線（太く）"""
        if u <= 0.001 or a <= 0.01: return
        seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; goal = sum(seg) * clamp(u); out = [pts[0]]
        for i, L in enumerate(seg):
            if goal >= L: out.append(pts[i + 1]); goal -= L
            else:
                f = goal / L if L else 0; out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)); break
        w = 13 if hot else 11
        if hot: self._line(out, YEL, w + 14, a * 0.35)
        self._line(out, EDGE, w + (9 if color == BLK else 6), a); self._line(out, color, w, a)

    def _joint(self, p, a, pulse=0.0):
        x, y = self.P(p); st = self.st
        if pulse > 0.01: st.glow(x, y, 46, YEL, a * pulse * 0.8)
        st.dot(x, y, 15, YEL, a, outline=NAVY, ow=4)

    def _mark(self, p, sp, a, r):
        if a <= 0.01: return
        x, y = self.P(p); st = self.st; k = 0.7 + 0.3 * clamp(a * 1.4)
        st.dot(x, y, 36 * k * (1 + 0.04 * math.sin(r * 4)), YEL, a, outline="#ffffff", ow=4); self.T(sp, p[0], p[1] + 16, a, "center")

    def _devices(self, a, names):
        """器具（電源・ランプ・スイッチ・コンセント）とジョイントボックス。names = 名前を出す度合い"""
        st = self.st; x, y, w, h = SRC; X, Y = self.P((x, y))
        st.rrect(X, Y, w, h, 18, CARD, a, outline="#aeb9cf", ow=5); self.T(self.n_src, x + w / 2, y + h / 2 + 16, a, "center")
        cx, cy = self.P(BOX); n = 36                                                # ジョイントボックス（点線の円）
        for i in range(n):
            if i % 2: continue
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            st.d.line([(st.X(cx + BOXR * math.cos(a0)), st.Y(cy + BOXR * math.sin(a0))), (st.X(cx + BOXR * math.cos(a1)), st.Y(cy + BOXR * math.sin(a1)))], fill=rgb("#7f93c8") + (int(255 * a),), width=st.lw(5))
        for c, sp, dy in ((LAMP, self.n_R, 20), (OUT, None, 0)):                     # ランプ（R）とコンセント
            X, Y = self.P(c); st.dot(X, Y, RAD, "#2a3f7a", a, outline="#ffffff", ow=5)
            if sp: self.T(sp, c[0], c[1] + dy, a, "center")
            else:
                for dx in (-16, 16): st.rrect(X + dx - 5, Y - 22, 10, 44, 4, "#ffffff", a)
        x, y, w, h = SW; X, Y = self.P((x, y))                                       # スイッチ
        st.rrect(X, Y, w, h, 16, "#2a3f7a", a, outline="#ffffff", ow=5); st.dot(X + w / 2 - 16, Y + h / 2, 15, "#ffffff", a); self.T(self.n_i, x + w / 2 + 6, y + h / 2 + 14, a)
        if names > 0.01:
            na = a * names
            self.T(self.n_lamp, LAMP[0] + RAD + 22, LAMP[1] + 14, na); self.T(self.n_out, OUT[0] + RAD + 22, OUT[1] + 14, na)
            self.T(self.n_sw, SW[0] + SW[2] / 2, SW[1] - 16, na, "center")
            self._line([(524, 392), (556, 438)], "#7f93c8", 3, na); self.T(self.n_box, 560, 470, na)

    def _single(self, a):
        """単線図: 器具とボックスを1本の線で結ぶ"""
        for p, q in (((140, 310), (BOX[0] - BOXR, 310)), ((435, 112), (435, 300 - BOXR)), ((435, 488), (435, 300 + BOXR)), ((748, 290), (BOX[0] + BOXR, 290))):
            self._line([p, q], "#c9d6f5", 6, a)

    def _header(self, j, a, hint_a=1.0):
        if self.wide: return
        st = self.st; r = self.rows[j]; cx = self.hx; y = 16 + self.top
        st.rrect(cx - 110, y, 220, 56, 28, YEL, a); self.TA(r["pill"], cx, y + 42, a, "center")
        self.TA(r["head"], cx, y + 124, a, "center")
        if not self.wide: self.TA(r["hint"], self.dw / 2, 806, a * hint_a, "center")

    def _rows(self, cur, a=1.0):
        """横長: 右にステップの一覧。今のステップを黄色い枠で"""
        st = self.st; x0, y0, rw, rh = 1180, 132 + self.top / 2, 680, 126
        for j, r in enumerate(self.rows):
            on = j <= cur; y = y0 + j * rh
            st.rrect(x0, y, rw, rh - 14, 20, CARD, a * (1.0 if on else 0.4), outline=YEL if j == cur else LINE, ow=5 if j == cur else 3)
            if on: self.TA(r["row_t"], x0 + 24, y + 52, a); self.TA(r["row_d"], x0 + 26, y + 96, a)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; nat = self.nat
        st.begin(self.base)
        j = 0
        for i in range(len(STEPS)):
            if t >= nat[i]: j = i
        lt = t - nat[j]
        if j == 0:                                                                  # intro: 題名 → 単線図
            a = sg(lt, 0.9, 1.6)
            self._devices(a * 0.9, 0.0); self._single(a * 0.9)
            self.T(self.s_tan, 600, 560, a)
            if self.wide: self.TA(self.s_title, 1520, 400 + self.top / 2, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, 1520, 500 + self.top / 2, sg(lt, 0.5, 1.1), "center")
            else: self.TA(self.s_title, self.hx, 110, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, self.hx, 806, sg(lt, 0.5, 1.1), "center")
            return st.frame()
        fade1 = 1 - sg(lt, 0.2, 1.0) if j == 1 else 0.0                             # s1: 単線が消えて、名前が出る
        self._devices(1.0, sg(lt, 0.6, 1.4) if j == 1 else 1.0)
        if fade1 > 0.01: self._single(fade1 * 0.9)
        # 線: ②白 → ③黒 → ④スイッチ返り。今のステップの線は太く光らせる
        def prog(k, i, n):                                                          # ステップ k の i 本目（1本目のあとに残りを同時に引く）
            if j > k: return 1.0
            if j < k: return 0.0
            return sg(lt, 0.3, 1.5) if i == 0 else sg(lt, 1.5, 2.9)
        for k, wires, col in ((2, W_WIRES, WHT), (3, B_WIRES, BLK), (4, R_WIRES, RET)):
            for i, pts in enumerate(wires): self._wire(pts, prog(k, i, len(wires)), col, 1.0, hot=(j == k))
        # 端子の名前と色の文字
        if j >= 2:
            a = sg(lt, 0.2, 0.8) if j == 2 else 1.0; hot = j == 2
            self.T(self.t_n[hot], 152, 322, a)
            a2 = sg(lt, 1.6, 2.4) if j == 2 else 1.0
            self.TR(self.t_uke[hot], 380, 150, a2); self.TR(self.t_w[hot], 380, 470, a2)
        if j >= 3:
            a = sg(lt, 0.2, 0.8) if j == 3 else 1.0; hot = j == 3
            self.T(self.t_l[hot], 150, 400, a)
        # 接続点（●）: 線が着いたら出る。仕上げで光り、圧着マークが出る
        pul = (0.5 + 0.5 * math.sin(r * 4.0)) if j == 5 else 0.0
        for k, p in ((2, JW), (3, JB), (4, JR)):
            a = 1.0 if j > k else (sg(lt, 1.3, 1.7) if j == k else 0.0)
            if a > 0.01: self._joint(p, a, pul)
        if j == 5:
            for i, (p, sp) in enumerate((((338, 214), self.m_sho), ((536, 408), self.m_sho), ((540, 178), self.m_maru))):
                self._mark(p, sp, sg(lt, 0.8 + i * 0.5, 1.2 + i * 0.5), r)
        self._header(j - 1, sg(lt, 0.0, 0.4) if lt < 0.4 else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()
