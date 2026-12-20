# -*- coding: utf-8 -*-
"""オームの法則を水の流れで。左に水そう（水の高さ＝電圧）と管（管の細さ＝抵抗）、右に電気の回路（電源・抵抗・電流）。
数字が変わると、水位・管の太さ・流れの速さと、回路の電流が同時に変わる。下に「V ＝ I × R」と今の数字。
spec の data: {"title": "…", "sub": "…", "seq": [{"V": 100, "R": 20, "t": "見出し", "d": "下の一言", "hot": "V|R|I"}, …（1〜6 個）],
              "fin": {"t": "…", "d": "…"}}   I は V ÷ R で計算する（data には書かない）。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。部分の名前を付け、今変わった量を黄色の枠で目立たせる。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 3.8, 5.0
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"
CV, CI, CR = "#ff9f43", "#4fd1ff", "#c39bff"                                   # 電圧・電流・抵抗の色
WATER = "#3d8bff"

def _seq(data): return (data or {}).get("seq") or [{"V": 100, "R": 20, "t": "", "d": ""}]

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("ohm: seq は 1〜6 個")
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

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.seq = [dict(V=float(x["V"]), R=float(x["R"]), t=x.get("t", ""), d=x.get("d", ""), hot=x.get("hot", "")) for x in _seq(data)]
        self.vmax = max(x["V"] for x in self.seq); self.rmin = min(x["R"] for x in self.seq)
        self.imax = max(x["V"] / x["R"] for x in self.seq)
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
        self.ox, self.oy = (100, top + 110) if wide else (40, 190)
        K = lambda px: px * k; self.K = K
        T = lambda s, px, c="#ffffff", b=True: text_sprite(s, K(px), c, b)
        self.n_tank = {False: T("水の高さ ＝ 電圧", 34, "#e8eefc"), True: T("水の高さ ＝ 電圧", 36, YEL)}
        self.n_pipe = {False: T("管の細さ ＝ 抵抗", 34, "#e8eefc"), True: T("管の細さ ＝ 抵抗", 36, YEL)}
        self.n_flow = {False: T("流れる水 ＝ 電流", 34, "#e8eefc"), True: T("流れる水 ＝ 電流", 36, YEL)}
        self.n_src, self.n_res, self.n_cur = T("電源", 36, "#e8eefc"), T("抵抗", 36, "#e8eefc"), T("電流", 36, "#e8eefc")
        self.s_water, self.s_elec = T("水で考える", 38, "#9fb2e0"), T("電気の回路", 38, "#9fb2e0")
        self.rows = []
        for j, it in enumerate(self.seq + [data.get("fin") or {"t": "V ＝ I × R", "d": "I ＝ V ÷ R ／ R ＝ V ÷ I"}]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), K(50), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), K(38), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.s_title = _fit(data.get("title") or "オームの法則", K(84), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "電圧・電流・抵抗を水の流れで", K(48), (960 if not wide else 660) * k, YEL)
        self._cache = {}
        self.fin_lines = [self._formula_parts(p) for p in (("V", "＝", "I", "×", "R"), ("I", "＝", "V", "÷", "R"), ("R", "＝", "V", "÷", "I"))]

    # ---- 文字 ----
    def P(self, p): return (p[0] + self.ox, p[1] + self.oy)
    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x + self.ox) / SS, st.Y(y + self.oy) / SS, a, align)
    def TA(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)
    def sp(self, s, px, c):
        key = (s, px, c)
        if key not in self._cache: self._cache[key] = text_sprite(s, self.K(px), c)
        return self._cache[key]
    def _formula_parts(self, parts, px=60):
        col = {"V": CV, "I": CI, "R": CR}
        return [self.sp(p, px, col.get(p, "#ffffff")) for p in parts]
    def _row_of(self, sps, cx, y, a=1.0, gap=14):
        k = self.k; ws = [s.tw / SS / k for s in sps]; x = cx - (sum(ws) + gap * (len(sps) - 1)) / 2
        for s, wv in zip(sps, ws): self.T(s, x, y, a); x += wv + gap

    def _line(self, pts, color, w, a=1.0):
        if a <= 0.01 or len(pts) < 2: return
        st = self.st; ps = st.pts([self.P(p) for p in pts]); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.line(ps, fill=col, width=st.lw(w), joint="curve")

    def _rect(self, x, y, w, h, r, color, a=1.0, outline=None, ow=2):
        X, Y = self.P((x, y)); self.st.rrect(X, Y, w, h, r, color, a, outline=outline, ow=ow)

    def _hl(self, x, y, w, h, a=1.0):
        """今変わった量を囲む黄色い枠（中は塗らない）"""
        if a <= 0.01: return
        st = self.st; X, Y = self.P((x, y))
        st.d.rounded_rectangle([st.X(X), st.Y(Y), st.X(X + w), st.Y(Y + h)], radius=st.R(14), outline=rgb(YEL) + (int(255 * clamp(a)),), width=st.lw(6))

    # ---- 水 ----
    def _water(self, V, R, I, hot, a, tr):
        hv, hr, hi = hot == "V", hot == "R", hot == "I"
        self._rect(0, 40, 470, 480, 24, CARD, 0.55 * a, outline=LINE, ow=3); self.T(self.s_water, 235, 82, a, "center")
        x0, x1, yb, ytop = 30, 160, 470, 150                                        # 水そう
        lvl = (yb - ytop - 20) * clamp(V / self.vmax) * 0.95 + 20
        self._rect(x0, yb - lvl, x1 - x0, lvl, 10, WATER, 0.85 * a)
        self._line([(x0, ytop), (x0, yb), (x1, yb), (x1, ytop)], "#e8eefc", 6, a)
        if hv: self._hl(x0 - 14, yb - lvl - 14, x1 - x0 + 28, lvl + 28, a)
        self.T(self.n_tank[hv], 20, ytop - 22, a)
        th = max(14.0, min(70.0, 70.0 * self.rmin / R))                             # 管（細いほど抵抗が大きい）
        py = yb - 30; xs, xe = x1, 450
        self._rect(xs, py - th / 2 - 6, xe - xs, th + 12, 8, "#c9d3e6", a)
        self._rect(xs, py - th / 2, xe - xs, th, 6, WATER, a)
        if hr: self._hl(xs - 8, py - th / 2 - 18, xe - xs + 16, th + 36, a)
        self.T(self.n_pipe[hr], 305, py - 50, a, "center")
        sp = 60 + 260 * I / self.imax; n = 7                                       # 流れる水（速さ＝電流）
        for j in range(n):
            x = xs + 10 + ((tr * sp + j * (xe - xs) / n) % (xe - xs - 20))
            X, Y = self.P((x, py)); self.st.dot(X, Y, max(4, th * 0.2), "#e8f3ff", a * 0.9)
        if hi: self._hl(xs - 8, py - th / 2 - 18, xe - xs + 16, th + 36, a)
        self.T(self.n_flow[hi], 305, py + 70, a, "center")

    # ---- 回路 ----
    def _circuit(self, V, R, I, hot, a, tr):
        hv, hr, hi = hot == "V", hot == "R", hot == "I"
        self._rect(530, 40, 470, 480, 24, CARD, 0.55 * a, outline=LINE, ow=3); self.T(self.s_elec, 765, 82, a, "center")
        L, Rt, Tp, Bt = 600, 940, 170, 450
        loop = [(L, Tp), (Rt, Tp), (Rt, Bt), (L, Bt), (L, Tp)]
        self._line(loop, "#e8eefc", 7, a)
        self._rect(L - 34, 260, 68, 100, 10, "#1b2d5e", a)                          # 電源（電池の記号）
        self._line([(L - 30, 290), (L + 30, 290)], CV, 8, a); self._line([(L - 16, 330), (L + 16, 330)], CV, 8, a)
        if hv: self._hl(L - 46, 248, 92, 124, a)
        self.T(self.n_src, L + 50, 300, a); self.T(self.sp(f"{_num(V)}V", 46, CV), L + 50, 352, a)
        rx = (L + Rt) / 2                                                           # 抵抗（ギザギザ）
        self._rect(rx - 80, Tp - 26, 160, 52, 8, "#1b2d5e", a)
        zz = [(rx - 70 + i * 17.5, Tp + (0 if i in (0, 8) else (-18 if i % 2 else 18))) for i in range(9)]
        self._line(zz, CR, 7, a)
        if hr: self._hl(rx - 92, Tp - 38, 184, 76, a)
        self.T(self.n_res, rx - 70, Tp - 44, a); self.T(self.sp(f"{_num(R)}Ω", 46, CR), rx + 10, Tp - 44, a)
        per = 2 * (Rt - L) + 2 * (Bt - Tp); n = 16; sp = 80 + 320 * I / self.imax  # 電流（粒が回る）
        for j in range(n):
            d = (tr * sp + j * per / n) % per; segs = [(Rt - L), (Bt - Tp), (Rt - L), (Bt - Tp)]
            pts = [((L, Tp), (Rt, Tp)), ((Rt, Tp), (Rt, Bt)), ((Rt, Bt), (L, Bt)), ((L, Bt), (L, Tp))]
            for sl, (p, q) in zip(segs, pts):
                if d <= sl:
                    f = d / sl; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; break
                d -= sl
            X, Y = self.P((x, y)); self.st.dot(X, Y, 8, CI, a)
        cx, cy = Rt - 110, (Tp + Bt) / 2 + 20                              # 電流の値（真ん中に大きく）
        if hi: self._hl(cx - 90, cy - 66, 180, 110, a)
        self.T(self.n_cur, cx, cy - 22, a, "center"); self.T(self.sp(f"{_num(I)}A", 54, CI), cx, cy + 26, a, "center")

    def _formula(self, V, R, I, a):
        y = 590
        self._row_of(self._formula_parts(("V", "＝", "I", "×", "R"), 52), 250, y, a)
        nums = [self.sp(f"{_num(V)}V", 52, CV), self.sp("＝", 52, "#ffffff"), self.sp(f"{_num(I)}A", 52, CI), self.sp("×", 52, "#ffffff"), self.sp(f"{_num(R)}Ω", 52, CR)]
        self._row_of(nums, 720, y, a)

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
            s0 = self.seq[0]; I0 = s0["V"] / s0["R"]; a = sg(lt, 0.8, 1.6)
            self._water(s0["V"], s0["R"], I0, "", a, r); self._circuit(s0["V"], s0["R"], I0, "", a, r)
            if self.wide:
                self.TA(self.s_title, 1520, 380 + self.top / 2, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, 1520, 470 + self.top / 2, sg(lt, 0.5, 1.1), "center")
            else:
                self.TA(self.s_title, self.dw / 2, 100, sg(lt, 0.1, 0.7), "center"); self.TA(self.s_sub, self.dw / 2, 160, sg(lt, 0.5, 1.1), "center")
            return st.frame()
        k = min(j, n) - 1; cur = self.seq[k]; prev = self.seq[k - 1] if k > 0 else cur
        u = sg(lt, 0.3, 1.1) if (j <= n and k > 0) else 1.0
        V = prev["V"] + (cur["V"] - prev["V"]) * u; R = prev["R"] + (cur["R"] - prev["R"]) * u; I = V / R
        hot = cur["hot"] if j <= n else ""
        if not hot and j <= n and k > 0:
            hot = "V" if cur["V"] != prev["V"] else ("R" if cur["R"] != prev["R"] else "")
        fa = 0.35 if j > n else 1.0
        self._water(V, R, I, hot, fa, r); self._circuit(V, R, I, hot, fa, r)
        if j > n:                                                                   # まとめ: 3つの式
            a = sg(lt, 0.2, 0.8); self._rect(150, 150, 700, 330, 28, NAVY, 0.94 * a, outline=YEL, ow=5)
            for i, parts in enumerate(self.fin_lines): self._row_of(parts, 500, 240 + i * 96, sg(lt, 0.4 + i * 0.4, 0.9 + i * 0.4))
            self._formula(V, R, I, 1.0)
        else: self._formula(V, R, cur["V"] / cur["R"] if u >= 0.999 else I, 1.0)
        self._header(j - 1, sg(lt, 0.0, 0.4) if j <= n else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()
