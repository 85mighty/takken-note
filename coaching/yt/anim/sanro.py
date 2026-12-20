# -*- coding: utf-8 -*-
"""3路スイッチ・4路スイッチのしくみ。スイッチを切り替えると電気の通り道が変わり、ランプが点いたり消えたりする。
spec の data: {"four": false（true で 3路 2個の間に 4路 1個）, "title": "…", "sub": "…",
              "seq": [{"s": [1, 1], "t": "見出し", "d": "下の一言"}, …（1〜6 個）], "fin": {"t": "…", "d": "…"}}
  s は各スイッチの向き: 3路は 1 か 3（0 の端子が 1 と 3 のどちらにつながっているか）、4路は "="（まっすぐ）か "x"（入れかえ）。four=true なら [3路, 4路, 3路]。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。部分の名前を付け、電気が通る道を黄色で光らせる。
4路スイッチの端子番号は描かない（施工条件で番号が決められているのは 3路の 0・1・3 だけ）。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 3.6, 5.0
YEL, NAVY, CARD, LINE, EDGE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391", "#c5cee0"
WHT, BLK, TRV = "#ffffff", "#14171d", "#ff7a6b"

def _seq(data): return (data or {}).get("seq") or [{"s": [1, 1], "t": "", "d": ""}]

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("sanro: seq は 1〜6 個")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n): steps.append(f"s{i + 1}"); nat.append(nat[-1] + T_STEP)
    steps.append("fin"); nat.append(nat[-1] + T_FIN)
    return tuple(steps), tuple(nat), ()

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

def _plen(pts): return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
def _at(pts, d):
    for i in range(len(pts) - 1):
        L = math.dist(pts[i], pts[i + 1])
        if d <= L or i == len(pts) - 2:
            f = 0 if L == 0 else min(1.0, d / L); return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
        d -= L
    return pts[-1]

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.seq = _seq(data); self.four = bool(data.get("four"))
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
        self.ox, self.oy = (90, top + 150) if wide else (40, 200)
        K = lambda px: px * k
        # 絵の座標（幅 1000 × 高さ 560）
        self.SRC = (0, 40, 130, 150); self.LAMP, self.R = (840, 80), 50
        self.S1 = {"0": (250, 380), "1": (340, 330), "3": (340, 430)}
        if self.four:
            self.F = {"a": (490, 330), "b": (490, 430), "c": (610, 330), "d": (610, 430)}
            self.S2 = {"0": (850, 380), "1": (760, 330), "3": (760, 430)}
        else:
            self.F = None; self.S2 = {"0": (700, 380), "1": (610, 330), "3": (610, 430)}
        T = lambda s, px, c="#ffffff", b=True: text_sprite(s, K(px), c, b)
        self.n_src, self.n_lamp = T("電源", 44), T("ランプ", 38)
        self.n_on, self.n_off = T("点灯", 46, YEL), T("消灯", 46, "#9fb2e0")
        self.n_3, self.n_4 = T("3路スイッチ", 34, "#e8eefc"), T("4路スイッチ", 34, "#e8eefc")
        self.n_3h, self.n_4h = T("3路スイッチ", 36, YEL), T("4路スイッチ", 36, YEL)
        self.t_num = {c: T(c, 34, "#ffffff") for c in "013"}
        self.n_l, self.n_n = T("非接地側（黒）", 32, "#e8eefc"), T("接地側（白）", 32, "#e8eefc")
        self.rows = []
        for j, it in enumerate(self.seq + [data.get("fin") or {"t": "どのスイッチでも点滅できる", "d": ""}]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), K(52), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), K(42), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.s_title = _fit(data.get("title") or ("3路・4路スイッチのしくみ" if self.four else "3路スイッチのしくみ"), K(80), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "電気の通り道が切り替わる", K(50), (960 if not wide else 660) * k, YEL)

    # ---- 部品 ----
    def P(self, p): return (p[0] + self.ox, p[1] + self.oy)
    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x + self.ox) / SS, st.Y(y + self.oy) / SS, a, align)
    def TA(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def _line(self, pts, color, w, a=1.0):
        if a <= 0.01 or len(pts) < 2: return
        st = self.st; ps = st.pts([self.P(p) for p in pts]); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.line(ps, fill=col, width=st.lw(w), joint="curve")
        R = st.R(w / 2)
        for X, Y in (ps[0], ps[-1]): st.d.ellipse([X - R, Y - R, X + R, Y + R], fill=col)

    def _wire(self, pts, color, a=1.0):
        self._line(pts, EDGE, 11 + (8 if color == BLK else 5), a); self._line(pts, color, 11, a)

    # ---- 回路 ----
    def _wires(self, s):
        """固定の線（向きによらない）: [(点列, 色)]"""
        S1, S2, L = self.S1, self.S2, self.LAMP
        ws = [([(130, 150), (180, 150), (180, 380), S1["0"]], BLK), ([(130, 80), (L[0] - self.R, 80)], WHT),
              ([(L[0] + self.R, 80), (960, 80), (960, 380), S2["0"]], BLK)]
        if self.four:
            F = self.F; ws += [([S1["1"], F["a"]], TRV), ([S1["3"], F["b"]], TRV), ([F["c"], S2["1"]], TRV), ([F["d"], S2["3"]], TRV)]
        else: ws += [([S1["1"], S2["1"]], TRV), ([S1["3"], S2["3"]], TRV)]
        return ws

    def _states(self, s):
        if self.four: return int(s[0]), str(s[1]), int(s[2])
        return int(s[0]), None, int(s[1])

    def _path(self, s):
        """電気が通る道（点列）。通らなければ None"""
        a, f, b = self._states(s); S1, S2, L = self.S1, self.S2, self.LAMP
        p = [(130, 150), (180, 150), (180, 380), S1["0"], S1[str(a)]]
        if self.four:
            F = self.F; e = F["a"] if a == 1 else F["b"]; p.append(e)
            out = (F["c"] if e == F["a"] else F["d"]) if f == "=" else (F["d"] if e == F["a"] else F["c"])
            p.append(out); came = "1" if out == F["c"] else "3"
        else: came = str(a)
        p.append(S2[came])
        if came != str(b): return None
        p += [S2["0"], (960, 380), (960, 80), (L[0] + self.R, 80), (L[0] - self.R, 80), (130, 80)]
        return p

    def _lever(self, c0, ta, tb, u, a=1.0, hot=False):
        """3路スイッチのレバー（0 の端子から 1 か 3 へ）。u で ta→tb に動く"""
        tip = (ta[0] + (tb[0] - ta[0]) * u, ta[1] + (tb[1] - ta[1]) * u)
        if hot: self._line([c0, tip], YEL, 22, 0.4)
        self._line([c0, tip], "#e8eefc", 9, a)
        x, y = self.P(c0); self.st.dot(x, y, 12, YEL if hot else "#e8eefc", a)

    def _switch_box(self, pts, a):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs) - 34, max(xs) + 34, min(ys) - 50, max(ys) + 50
        st = self.st; X, Y = self.P((x0, y0)); st.rrect(X, Y, x1 - x0, y1 - y0, 18, "#22335f", a, outline="#9fb2e0", ow=4)
        return x0, x1, y0, y1

    def _draw(self, s_prev, s_now, u, lit, names, hot_sw):
        """u = 切り替えの進み具合（0〜1）。lit = ランプの明るさ。hot_sw = 今動かしたスイッチの番号"""
        st = self.st; S1, S2 = self.S1, self.S2
        x, y, w, h = self.SRC; X, Y = self.P((x, y))                                # 電源
        st.rrect(X, Y, w, h, 18, CARD, 1.0, outline="#aeb9cf", ow=5); self.T(self.n_src, x + w / 2, y + h / 2 + 16, 1.0, "center")
        b1 = self._switch_box(list(S1.values()), 1.0); b2 = self._switch_box(list(S2.values()), 1.0)
        bf = self._switch_box(list(self.F.values()), 1.0) if self.four else None
        path = self._path(s_now) if u >= 0.999 else None
        if path and lit > 0.01:                                                     # 通る道を光らせる
            self._line(path, YEL, 30, 0.38 * lit)
        for pts, col in self._wires(s_now): self._wire(pts, col)
        pa, fa, qa = self._states(s_prev); pb, fb, qb = self._states(s_now)
        self._lever(S1["0"], S1[str(pa)], S1[str(pb)], u if pa != pb else 1.0, hot=hot_sw == 0)
        self._lever(S2["0"], S2[str(qa)], S2[str(qb)], u if qa != qb else 1.0, hot=hot_sw == (2 if self.four else 1))
        if self.four:                                                               # 4路の中: まっすぐ / 入れかえ
            F = self.F; hot = hot_sw == 1
            for mode, wgt in (("=", (1 - u if fa == "=" else 0) + (u if fb == "=" else 0)), ("x", (1 - u if fa == "x" else 0) + (u if fb == "x" else 0))):
                if fa == fb: wgt = 1.0 if mode == fb else 0.0
                prs = ((F["a"], F["c"]), (F["b"], F["d"])) if mode == "=" else ((F["a"], F["d"]), (F["b"], F["c"]))
                for p, q in prs:
                    if hot and wgt > 0.5: self._line([p, q], YEL, 22, 0.4 * wgt)
                    self._line([p, q], "#e8eefc", 8, wgt)
        for c in (S1["0"], S1["1"], S1["3"], S2["0"], S2["1"], S2["3"]) + ((tuple(self.F.values())) if self.four else ()):
            X, Y = self.P(c); st.dot(X, Y, 9, "#ffffff", 1.0, outline=NAVY, ow=2)
        if path and lit > 0.01:                                                     # 流れる粒
            L = _plen(path)
            for i in range(14):
                d = ((self._t * 190 + i * L / 14) % L); px, py = self.P(_at(path, d)); st.dot(px, py, 7, YEL, lit)
        lx, ly = self.P(self.LAMP)                                                  # ランプ
        if lit > 0.01: st.glow(lx, ly, 120, YEL, 0.75 * lit)
        st.dot(lx, ly, self.R, "#2a3f7a", 1.0, outline="#ffffff", ow=5)
        if lit > 0.01: st.dot(lx, ly, self.R - 6, YEL, lit)
        self.T(self.n_lamp, self.LAMP[0], self.LAMP[1] - self.R - 14, names, "center")
        self.T(self.n_on if lit > 0.5 else self.n_off, self.LAMP[0], self.LAMP[1] + self.R + 52, names, "center")
        # 名前と端子の番号
        for (bx0, bx1, by0, by1), sw, hot in ((b1, 3, hot_sw == 0), (b2, 3, hot_sw == (2 if self.four else 1))) + (((bf, 4, hot_sw == 1),) if self.four else ()):
            sp = (self.n_3h if hot else self.n_3) if sw == 3 else (self.n_4h if hot else self.n_4)
            self.T(sp, (bx0 + bx1) / 2, by1 + 44, names, "center")
        for S, side in ((S1, 1), (S2, -1)):
            self.T(self.t_num["0"], S["0"][0] - 24 * side, S["0"][1] + 12, names, "center")
            self.T(self.t_num["1"], S["1"][0] + 22 * side, S["1"][1] - 14, names, "center")
            self.T(self.t_num["3"], S["3"][0] + 22 * side, S["3"][1] + 36, names, "center")
        self.T(self.n_l, 194, 250, names); self.T(self.n_n, 420, 62, names, "center")

    def _header(self, j, a):
        if self.wide: return
        st = self.st; r = self.rows[j]; cx = self.dw / 2; y = 16
        st.rrect(cx - 110, y, 220, 56, 28, YEL, a); self.TA(r["pill"], cx, y + 42, a, "center")
        self.TA(r["head"], cx, y + 124, a, "center")
        if r["hint"]: self.TA(r["hint"], cx, 806, a, "center")

    def _rows(self, cur):
        st = self.st; n = len(self.rows); x0, rw = 1180, 690; rh = min(124, (self.dh - 40 - self.top) / n); y0 = 20 + self.top
        for j, r in enumerate(self.rows):
            on = j <= cur; y = y0 + j * rh
            st.rrect(x0, y, rw, rh - 12, 20, CARD, 1.0 if on else 0.4, outline=YEL if j == cur else LINE, ow=5 if j == cur else 3)
            if on:
                self.TA(r["row_t"], x0 + 22, y + (48 if r["row_d"] else (rh - 12) / 2 + 14), 1.0)
                if r["row_d"]: self.TA(r["row_d"], x0 + 24, y + 90, 1.0)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; self._t = r; st = self.st; nat = self.nat
        st.begin(self.base)
        j = 0
        for i in range(len(self.steps)):
            if t >= nat[i]: j = i
        lt = t - nat[j]; n = len(self.seq)
        if j == 0:                                                                  # intro: 回路を見せる（まだ点けない）
            s0 = self.seq[0]["s"]; self._draw(s0, s0, 1.0, 0.0, sg(lt, 0.8, 1.6), -1)
            if self.wide:
                self.TA(self.s_title, 1520, 380 + self.top / 2, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, 1520, 470 + self.top / 2, sg(lt, 0.5, 1.1), "center")
            else:
                self.TA(self.s_title, self.dw / 2, 110, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, self.dw / 2, 806, sg(lt, 0.5, 1.1), "center")
            return st.frame()
        k = min(j, n) - 1                                                           # 今のステップの向き
        s_now = self.seq[k]["s"]; s_prev = self.seq[k - 1]["s"] if k > 0 else s_now
        if j > n: s_prev = s_now; u = 1.0
        else: u = sg(lt, 0.3, 0.9) if k > 0 else 1.0
        hot = -1
        if j <= n and k > 0:
            for i, (p, q) in enumerate(zip(s_prev, s_now)):
                if p != q: hot = i
        on = self._path(s_now) is not None
        lit = (sg(lt, 0.9, 1.3) if (k > 0 and j <= n) or j == 1 else 1.0) if on else 0.0
        if j == 1 and on: lit = sg(lt, 0.4, 0.9)
        if not on and k > 0 and j <= n and self._path(s_prev) is not None: lit = 0.0
        self._draw(s_prev, s_now, u, lit, 1.0, hot)
        self._header(j - 1, sg(lt, 0.0, 0.4) if j <= n else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()
