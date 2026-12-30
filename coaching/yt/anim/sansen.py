# -*- coding: utf-8 -*-
"""単相3線式（中性線）。左に変圧器、右へ3本の線（電圧線 黒・中性線 白・電圧線 赤）。上と中の間に器具A、中と下の間に器具B。
電圧（100V・100V・200V）、中性線に流れる電流（AとBの差）、中性線が切れたときの電圧のかたより を順に見せる。
spec の data: {"title": "…", "sub": "…",
              "seq": [{"kind": "volt", "t": "見出し", "d": "下の一言"},                       # 電圧だけ（器具なし）
                      {"kind": "load", "IA": 10, "IB": 10, "t": "…", "d": "…"},            # 器具AとBの電流 → 中性線は差
                      {"kind": "cut",  "IA": 20, "IB": 5,  "t": "…", "d": "…"}, …（1〜6 個）],  # 中性線が切れた → 200V を分け合う
              "fin": {"lines": ["…", "…", "…"]}}   数字（中性線の電流・切れたときの電圧）は場面が計算する。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。線と器具に名前を付け、今話している所を黄色で示す。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 4.4, 5.0
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"
CV, CI, CR, RED = "#ff9f43", "#4fd1ff", "#c39bff", "#ff5b5b"                   # 電圧・電流・器具・危険
WK, WW, WR = "#10151f", "#ffffff", "#ff4d4d"                                   # 黒・白・赤の線
VLINE = 100.0                                                                  # 外側の線と中性線の間の電圧

def _seq(data): return (data or {}).get("seq") or [{"kind": "volt", "t": "", "d": ""}]

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("sansen: seq は 1〜6 個")
    for it in _seq(data):
        if it.get("kind", "volt") not in ("volt", "load", "cut"): raise ValueError("sansen: kind は volt / load / cut")
        if it.get("kind") in ("load", "cut") and not (float(it.get("IA", 0)) > 0 and float(it.get("IB", 0)) > 0): raise ValueError("sansen: IA・IB は 0 より大きい数")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n): steps.append(f"s{i + 1}"); nat.append(nat[-1] + T_STEP)
    steps.append("fin"); nat.append(nat[-1] + T_FIN)
    return tuple(steps), tuple(nat), ()

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

def _num(x):
    x = round(float(x), 1)
    return f"{int(x)}" if x == int(x) else f"{x:g}"

def calc(it):
    """kind=load: (IA, IB, 中性線の電流, 向き +1=変圧器へ戻る／-1=変圧器から出る)。kind=cut: (直列の電流, Aの電圧, Bの電圧)"""
    kind = it.get("kind", "volt")
    if kind == "volt": return None
    ia, ib = float(it["IA"]), float(it["IB"])
    if kind == "load": return ia, ib, abs(ia - ib), (1 if ia >= ib else -1)
    ra, rb = VLINE / ia, VLINE / ib; i = 2 * VLINE / (ra + rb)
    return i, i * ra, i * rb

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.seq = _seq(data); self.calc = [calc(x) for x in self.seq]
        self.imax = max([max(float(x.get("IA", 1)), float(x.get("IB", 1))) for x in self.seq if x.get("kind") in ("load", "cut")] or [1.0])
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
        self.n_tr = T("変圧器", 34, "#e8eefc"); self.n_gnd = T("接地", 32, "#c9d6f5")
        self.n_w = [T("電圧線（黒）", 34, "#e8eefc"), T("中性線（白）", 34, "#ffffff"), T("電圧線（赤）", 34, "#ff9c9c")]
        self.n_w_y = T("中性線（白）", 34, YEL)
        self.n_cut = T("断線", 40, RED)
        self.rows = []
        fin = data.get("fin") or {}
        for j, it in enumerate(self.seq + [dict(t=fin.get("t") or "中性線が電圧を100Vに保つ", d=fin.get("d", ""))]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), K(50), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), K(38), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.fin_lines = [_fit(x, K(46), 880 * k, "#ffffff") for x in (fin.get("lines") or ["外側の線と中性線の間 ＝ 100V", "外側の2本の間 ＝ 200V", "中性線の電流 ＝ A と B の差"])]
        self.s_title = _fit(data.get("title") or "単相3線式", K(84), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "100V と 200V が取れるしくみ", K(48), (960 if not wide else 660) * k, YEL)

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
    def _hl(self, x, y, w, h, r, a, ow=6):
        """黄色の枠（中は塗らない）"""
        if a <= 0.01: return
        st = self.st; X, Y = self.P((x, y))
        st.d.rounded_rectangle([st.X(X), st.Y(Y), st.X(X + w), st.Y(Y + h)], radius=st.R(r), outline=rgb(YEL) + (int(255 * clamp(a)),), width=st.lw(ow))
    def _wire(self, pts, color, a):
        """電線。黒い線は紺の上で見えないので、明るいふちを付ける"""
        self._line(pts, "#aab8dc" if color == WK else "#0b1430", 15, a); self._line(pts, color, 8, a)

    def _dots(self, path, I, tr, a, n):
        seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; L = sum(seg)
        if L <= 0 or I <= 0.001: return
        sp = 60 + 260 * I / self.imax
        for j in range(n):
            d = (tr * sp + j * L / n) % L
            for (p, q), sl in zip(zip(path, path[1:]), seg):
                if d <= sl:
                    f = d / sl if sl else 0; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; break
                d -= sl
            X, Y = self.P((x, y)); self.st.dot(X, Y, 9, CI, a, outline="#0b1430", ow=2)

    def _load(self, x, cy, name, line2, a, hot=False, dim=False):
        """器具（四角にギザギザ）。右に名前と数字"""
        col = RED if hot else CR
        if hot: self.st.glow(*self.P((x, cy)), 120, RED, 0.45 * a)
        self._rect(x - 30, cy - 52, 60, 104, 10, "#1b2d5e", a, outline=col, ow=4)
        self._line([(x + (0 if i in (0, 6) else (-16 if i % 2 else 16)), cy - 42 + i * 14) for i in range(7)], col, 7, a * (0.5 if dim else 1))
        self.T(self.sp(name, 40, "#ffffff"), x + 48, cy - 6, a)
        if line2: self.T(self.sp(line2, 40, RED if hot else CV), x + 48, cy + 42, a)

    def _brace(self, x, y0, y1, label, a, color=CV, px=42):
        if a <= 0.01: return
        self._line([(x - 12, y0), (x, y0), (x, y1), (x - 12, y1)], color, 5, a)
        self.T(self.sp(label, px, color), x + 22, (y0 + y1) / 2 + 15, a)

    def _circuit(self, it, cal, a, tr, lt=9.0, dim=1.0):
        kind = it.get("kind", "volt"); a = a * dim
        L, Tp, Md, Bt, XL = 150, 140, 285, 430, 500; XE = 760 if kind == "volt" else 500
        self._rect(0, 60, 1000, 420, 24, CARD, 0.5 * a, outline=LINE, ow=3)
        # 変圧器（巻線）と接地
        for i in range(6):
            y0 = Tp + i * (Bt - Tp) / 6; self.st.d.arc([self.st.X(self.P((L - 30, 0))[0]), self.st.Y(self.P((0, y0))[1]), self.st.X(self.P((L + 30, 0))[0]), self.st.Y(self.P((0, y0 + (Bt - Tp) / 6))[1])],
                                            90, 270, fill=rgb("#e8eefc") + (int(255 * clamp(a)),), width=self.st.lw(7))
        self.T(self.n_tr, 78, Tp - 34, a, "center")
        self._line([(L, Md), (60, Md), (60, Md + 44)], "#c9d6f5", 5, a)
        for i, hw in enumerate((26, 17, 8)): self._line([(60 - hw, Md + 44 + i * 11), (60 + hw, Md + 44 + i * 11)], "#c9d6f5", 5, a)
        self.T(self.n_gnd, 60, Md + 108, a, "center")
        # 3本の線
        cut = kind == "cut"; ca = sg(lt, 0.3, 0.9) if cut else 0.0
        self._wire([(L, Tp), (XE, Tp)], WK, a); self._wire([(L, Bt), (XE, Bt)], WR, a)
        if cut:
            g0, g1 = 250, 330
            self._wire([(L, Md), (lerp_(g1, g0, ca), Md)], WW, a); self._wire([(g1 + 4, Md), (XE, Md)], WW, a)
            cx = (g0 + g1) / 2 + 4
            self._line([(cx - 22, Md - 22), (cx + 22, Md + 22)], RED, 9, a * ca); self._line([(cx - 22, Md + 22), (cx + 22, Md - 22)], RED, 9, a * ca)
            self.T(self.n_cut, cx, Md + 74, a * ca, "center")
        else:
            self._wire([(L, Md), (XE, Md)], WW, a)
        hlN = kind in ("load", "cut")
        for sp_, y in ((self.n_w[0], Tp), (self.n_w_y if hlN else self.n_w[1], Md), (self.n_w[2], Bt)):
            self.T(sp_, L + 28, y - 20, a)
        for p in ((L, Tp), (L, Md), (L, Bt)):
            X, Y = self.P(p); self.st.dot(X, Y, 9, "#ffffff", a)
        if kind == "volt":
            b = sg(lt, 0.4, 1.0); c = sg(lt, 1.6, 2.2)
            self._brace(590, Tp, Md, "100V", a * b); self._brace(590, Md, Bt, "100V", a * b)
            self._brace(800, Tp, Bt, "200V", a * c, YEL, 52)
            return
        # 器具 A・B
        self._wire([(XL, Tp), (XL, Tp + 22)], WK, a); self._wire([(XL, Bt - 22), (XL, Bt)], WR, a)
        self._line([(XL, Tp + 22), (XL, Bt - 22)], "#e8eefc", 6, a)
        X, Y = self.P((XL, Md)); self.st.dot(X, Y, 10, "#ffffff", a)
        ya, yb = (Tp + Md) / 2, (Md + Bt) / 2
        if kind == "load":
            ia, ib, inn, sgn = cal; b = sg(lt, 0.5, 1.1)
            self._load(XL, ya, "器具A", f"{_num(ia)}A", a); self._load(XL, yb, "器具B", f"{_num(ib)}A", a)
            self._dots([(L, Tp), (XL, Tp), (XL, Md)], ia, tr, a, 8); self._dots([(XL, Md), (XL, Bt), (L, Bt)], ib, tr, a, 8)
            if inn > 0.001: self._dots([(XL, Md), (L, Md)] if sgn > 0 else [(L, Md), (XL, Md)], inn, tr, a, 6)
            self._hl(L + 16, Md - 62, 320, 84, 14, a * b)
            self.T(self.sp(f"{_num(ia)}A", 40, CI), 392, Tp - 20, a); self.T(self.sp(f"{_num(ib)}A", 40, CI), 392, Bt - 20, a)
            self.T(self.sp(f"{_num(inn)}A", 44, YEL), 392, Md - 20, a * b)
            self._brace(800, Tp, Md, "100V", a); self._brace(800, Md, Bt, "100V", a)
        else:
            i, va, vb = cal; b = sg(lt, 1.2, 1.9); hotA, hotB = va > VLINE * 1.1, vb > VLINE * 1.1
            self._load(XL, ya, "器具A", f"{_num(va)}V", a * max(b, 0.01), hot=hotA and b > 0.5, dim=not hotA)
            self._load(XL, yb, "器具B", f"{_num(vb)}V", a * max(b, 0.01), hot=hotB and b > 0.5, dim=not hotB)
            if b < 0.99:
                self._load(XL, ya, "器具A", "100V", a * (1 - b)); self._load(XL, yb, "器具B", "100V", a * (1 - b))
            self._dots([(L, Tp), (XL, Tp), (XL, Bt), (L, Bt)], i, tr, a, 12)
            self.T(self.sp(f"{_num(i)}A", 40, CI), 392, Tp - 20, a * b); self.T(self.sp(f"{_num(i)}A", 40, CI), 392, Bt - 20, a * b)
            self._brace(800, Tp, Bt, "200V", a, YEL, 52)

    def _formula(self, it, cal, a):
        kind = it.get("kind", "volt"); W = "#ffffff"
        if kind == "volt":
            self._row_of([self.sp("外側の線 と 中性線 ＝ ", 44, W), self.sp("100V", 48, CV)], 500, 536, a, gap=4)
            self._row_of([self.sp("外側の2本（黒と赤）＝ ", 44, W), self.sp("200V", 48, YEL)], 500, 596, a, gap=4)
        elif kind == "load":
            ia, ib, inn, _s = cal; hi, lo = max(ia, ib), min(ia, ib)
            self._row_of([self.sp(f"中性線の電流 ＝ {_num(hi)}A − {_num(lo)}A ＝ ", 44, W), self.sp(f"{_num(inn)}A", 48, YEL)], 500, 536, a, gap=4)
            self._row_of([self.sp("A と B が同じなら、中性線は 0A" if inn < 0.001 else "A と B の差だけ、中性線に流れる", 40, "#c9d6f5")], 500, 596, a)
        else:
            i, va, vb = cal
            self._row_of([self.sp("200V を A と B で分け合う → ", 44, W), self.sp(f"A {_num(va)}V・B {_num(vb)}V", 48, RED)], 500, 536, a, gap=4)
            self._row_of([self.sp("100V の器具に、高い電圧がかかる", 40, "#c9d6f5")], 500, 596, a)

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
        if j == 0:                                                                  # intro: 3本の線だけ
            self._circuit({"kind": "volt"}, None, sg(lt, 0.8, 1.6), r, lt=-9.0)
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
            self._circuit(it, cal, 1.0, r, lt=lt)
            self._formula(it, cal, sg(lt, 1.3, 1.9) if it.get("kind") != "cut" else sg(lt, 1.8, 2.4))
        self._header(j - 1, sg(lt, 0.0, 0.4) if j <= n else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()

def lerp_(a, b, k): return a + (b - a) * k
