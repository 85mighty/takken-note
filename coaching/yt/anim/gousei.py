# -*- coding: utf-8 -*-
"""直列と並列（合成抵抗）。電源と抵抗2つの回路。直列は1本の道に2つ、並列は2本の道に1つずつ。電流の粒が流れ、
抵抗ごとの電圧・電流と、下に合成抵抗と全体の電流の式が出る。
spec の data: {"title": "…", "sub": "…", "seq": [{"mode": "s"（直列）| "p"（並列）, "V": 60, "R": [20, 30], "t": "見出し", "d": "下の一言"}, …（1〜6 個）],
              "fin": {"t": "…", "d": "…", "lines": ["直列：足す", "並列：和分の積", …]}}   数字（合成抵抗・電流・電圧）は場面が計算する。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。部分の名前と数字を付け、今のつなぎ方を黄色の札で示す。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 4.2, 5.0
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"
CV, CI, CR = "#ff9f43", "#4fd1ff", "#c39bff"                                   # 電圧・電流・抵抗の色

def _seq(data): return (data or {}).get("seq") or [{"mode": "s", "V": 60, "R": [20, 30], "t": "", "d": ""}]

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("gousei: seq は 1〜6 個")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n): steps.append(f"s{i + 1}"); nat.append(nat[-1] + T_STEP)
    steps.append("fin"); nat.append(nat[-1] + T_FIN)
    return tuple(steps), tuple(nat), ()

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

def _num(x):
    x = round(float(x), 2)
    return f"{int(x)}" if x == int(x) else f"{x:g}"

def calc(it):
    """合成抵抗 R、全体の電流 I、抵抗ごとの (電圧, 電流)"""
    V = float(it["V"]); r1, r2 = (float(x) for x in it["R"][:2])
    if it.get("mode") == "p":
        R = r1 * r2 / (r1 + r2); return R, V / R, [(V, V / r1), (V, V / r2)]
    R = r1 + r2; I = V / R; return R, I, [(I * r1, I), (I * r2, I)]

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.seq = _seq(data); self.calc = [calc(x) for x in self.seq]
        self.imax = max(max(c[1], max(b[1] for b in c[2])) for c in self.calc)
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
        self.ox, self.oy = (90, top + 96) if wide else (40, 196)
        self.K = K = lambda px: px * k; self._cache = {}
        T = lambda s, px, c="#ffffff", b=True: text_sprite(s, K(px), c, b)
        self.n_src = T("電源", 34, "#e8eefc")
        self.tag = {"s": T("直列", 44, NAVY), "p": T("並列", 44, NAVY)}
        self.rows = []
        fin = data.get("fin") or {"t": "直列は足す・並列は小さくなる", "d": ""}
        for j, it in enumerate(self.seq + [fin]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), K(50), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), K(38), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.fin_lines = [_fit(x, K(46), 880 * k, "#ffffff") for x in (fin.get("lines") or ["直列：合成抵抗 ＝ R1 ＋ R2", "並列：合成抵抗 ＝ (R1 × R2) ÷ (R1 ＋ R2)", "並列にすると、合成抵抗は小さくなる"])]
        self.s_title = _fit(data.get("title") or "直列と並列", K(84), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "合成抵抗の計算", K(48), (960 if not wide else 660) * k, YEL)

    # ---- 文字・線 ----
    def P(self, p): return (p[0] + self.ox, p[1] + self.oy)
    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x + self.ox) / SS, st.Y(y + self.oy) / SS, a, align)
    def TA(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)
    def sp(self, s, px, c):
        key = (s, px, c)
        if key not in self._cache: self._cache[key] = text_sprite(s, self.K(px), c)
        return self._cache[key]
    def _row_of(self, parts, cx, y, a=1.0, gap=12):
        k = self.k; ws = [s.tw / SS / k for s in parts]; x = cx - (sum(ws) + gap * (len(parts) - 1)) / 2
        for s, wv in zip(parts, ws): self.T(s, x, y, a); x += wv + gap
    def _line(self, pts, color, w, a=1.0):
        if a <= 0.01 or len(pts) < 2: return
        st = self.st; ps = st.pts([self.P(p) for p in pts]); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.line(ps, fill=col, width=st.lw(w), joint="curve")
    def _rect(self, x, y, w, h, r, color, a=1.0, outline=None, ow=2):
        X, Y = self.P((x, y)); self.st.rrect(X, Y, w, h, r, color, a, outline=outline, ow=ow)

    def _res_h(self, cx, y, a):
        """横向きの抵抗（ギザギザ）"""
        self._rect(cx - 74, y - 26, 148, 52, 8, "#1b2d5e", a)
        self._line([(cx - 66 + i * 16.5, y + (0 if i in (0, 8) else (-18 if i % 2 else 18))) for i in range(9)], CR, 7, a)
    def _res_v(self, x, cy, a):
        self._rect(x - 26, cy - 74, 52, 148, 8, "#1b2d5e", a)
        self._line([(x + (0 if i in (0, 8) else (-18 if i % 2 else 18)), cy - 66 + i * 16.5) for i in range(9)], CR, 7, a)

    def _dots(self, path, I, tr, a, n):
        """電流の粒（速さ＝電流）"""
        seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; L = sum(seg)
        if L <= 0: return
        sp = 70 + 300 * I / self.imax
        for j in range(n):
            d = (tr * sp + j * L / n) % L
            for (p, q), sl in zip(zip(path, path[1:]), seg):
                if d <= sl:
                    f = d / sl if sl else 0; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; break
                d -= sl
            X, Y = self.P((x, y)); self.st.dot(X, Y, 8, CI, a)

    def _circuit(self, it, cal, a, tr, dim=1.0):
        R, I, br = cal; mode = it.get("mode", "s"); r1, r2 = it["R"][:2]; V = it["V"]
        L, Tp, Bt = 120, 130, 430; a = a * dim
        self._rect(0, 60, 1000, 420, 24, CARD, 0.5 * a, outline=LINE, ow=3)
        # つなぎ方の札
        X, Y = self.P((30, 78)); self.st.rrect(X, Y, 130, 62, 31, YEL, a); self.T(self.tag[mode], 95, 126, a, "center")
        # 電源
        if mode == "p":
            Rt = 860; xa, xb = 520, 860
            self._line([(L, Tp), (xb, Tp), (xb, Bt), (L, Bt), (L, Tp)], "#e8eefc", 7, a); self._line([(xa, Tp), (xa, Bt)], "#e8eefc", 7, a)
            cy = (Tp + Bt) / 2; self._res_v(xa, cy, a); self._res_v(xb, cy, a)
            for x, rr, (bv, bi), nm in ((xa, r1, br[0], "R1"), (xb, r2, br[1], "R2")):
                self.TA_right(self.sp(f"{nm} {_num(rr)}Ω", 38, CR), x - 40, cy - 22, a)
                self.TA_right(self.sp(f"{_num(bv)}V", 36, CV), x - 40, cy + 24, a); self.TA_right(self.sp(f"{_num(bi)}A", 36, CI), x - 40, cy + 68, a)
            self._dots([(L, Bt), (L, Tp), (xa, Tp), (xa, Bt), (L, Bt)], br[0][1], tr, a, 9)
            self._dots([(xa, Tp), (xb, Tp), (xb, Bt), (xa, Bt)], br[1][1], tr, a, 7)
            for p in ((xa, Tp), (xa, Bt)):
                X, Y = self.P(p); self.st.dot(X, Y, 10, "#ffffff", a)
        else:
            Rt = 860; x1, x2 = 400, 680
            self._line([(L, Tp), (Rt, Tp), (Rt, Bt), (L, Bt), (L, Tp)], "#e8eefc", 7, a)
            self._res_h(x1, Tp, a); self._res_h(x2, Tp, a)
            for x, rr, (bv, bi), nm in ((x1, r1, br[0], "R1"), (x2, r2, br[1], "R2")):
                self.T(self.sp(f"{nm} {_num(rr)}Ω", 38, CR), x, Tp + 76, a, "center"); self.T(self.sp(f"{_num(bv)}V", 36, CV), x, Tp + 122, a, "center")
            self._dots([(L, Bt), (L, Tp), (Rt, Tp), (Rt, Bt), (L, Bt)], I, tr, a, 16)
        self._rect(L - 34, 230, 68, 100, 10, "#1b2d5e", a)                          # 電源（電池の記号）
        self._line([(L - 30, 260), (L + 30, 260)], CV, 8, a); self._line([(L - 16, 300), (L + 16, 300)], CV, 8, a)
        self.T(self.n_src, L + 46, 268, a); self.T(self.sp(f"{_num(V)}V", 44, CV), L + 46, 318, a)
        self.T(self.sp(f"全体 {_num(I)}A", 40, CI), L + 46, 392, a)

    def TA_right(self, sp, x, y, a=1.0):
        self.T(sp, x - sp.tw / SS / self.k, y, a)

    def _formula(self, it, cal, a):
        R, I, _br = cal; r1, r2 = (_num(x) for x in it["R"][:2]); W = "#ffffff"
        if it.get("mode") == "p": s1 = f"合成抵抗 ＝ ({r1}×{r2}) ÷ ({r1}＋{r2}) ＝ "
        else: s1 = f"合成抵抗 ＝ {r1} ＋ {r2} ＝ "
        self._row_of([self.sp(s1, 44, W), self.sp(f"{_num(R)}Ω", 48, CR)], 500, 536, a, gap=4)
        self._row_of([self.sp(f"全体の電流 ＝ {_num(it['V'])}V ÷ {_num(R)}Ω ＝ ", 44, W), self.sp(f"{_num(I)}A", 48, CI)], 500, 596, a, gap=4)

    def _header(self, j, a):
        if self.wide: return
        st = self.st; r = self.rows[j]; cx = self.dw / 2; y = 10
        st.rrect(cx - 110, y, 220, 54, 27, YEL, a); self.TA(r["pill"], cx, y + 41, a, "center")
        self.TA(r["head"], cx, y + 116, a, "center")
        if r["hint"]: self.TA(r["hint"], cx, y + 168, a, "center")

    def _rows(self, cur):
        st = self.st; n = len(self.rows); x0, rw = 1180, 690; rh = min(124, (self.dh - 40 - self.top) / n); y0 = 20 + self.top
        for j, r in enumerate(self.rows):
            on = j <= cur; y = y0 + j * rh
            st.rrect(x0, y, rw, rh - 12, 20, CARD, 1.0 if on else 0.4, outline=YEL if j == cur else LINE, ow=5 if j == cur else 3)
            if on:
                self.TA(r["row_t"], x0 + 22, y + (48 if r["row_d"] else (rh - 12) / 2 + 14), 1.0)
                if r["row_d"]: self.TA(r["row_d"], x0 + 24, y + 90, 1.0)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; nat = self.nat; n = len(self.seq)
        st.begin(self.base)
        j = 0
        for i in range(len(self.steps)):
            if t >= nat[i]: j = i
        lt = t - nat[j]
        if j == 0:                                                                  # intro
            self._circuit(self.seq[0], self.calc[0], sg(lt, 0.8, 1.6), r)
            if self.wide:
                self.TA(self.s_title, 1520, 380 + self.top / 2, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, 1520, 470 + self.top / 2, sg(lt, 0.5, 1.1), "center")
            else:
                self.TA(self.s_title, self.dw / 2, 100, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, self.dw / 2, 160, sg(lt, 0.5, 1.1), "center")
            return st.frame()
        k = min(j, n) - 1; it, cal = self.seq[k], self.calc[k]
        if j > n:                                                                   # まとめ
            self._circuit(it, cal, 1.0, r, dim=0.3)
            a = sg(lt, 0.2, 0.8); nl = len(self.fin_lines); h = 70 + nl * 84
            self._rect(40, 270 - h / 2, 920, h, 28, NAVY, 0.95 * a, outline=YEL, ow=5)
            for i, spx in enumerate(self.fin_lines): self.T(spx, 500, 270 - h / 2 + 88 + i * 84, sg(lt, 0.4 + i * 0.4, 0.9 + i * 0.4), "center")
        else:
            a = sg(lt, 0.0, 0.5) if (k > 0 and self.seq[k - 1].get("mode") != it.get("mode")) or k == 0 else 1.0
            self._circuit(it, cal, max(a, 0.0), r)
            self._formula(it, cal, sg(lt, 0.9, 1.5))
        self._header(j - 1, sg(lt, 0.0, 0.4) if j <= n else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()
