# -*- coding: utf-8 -*-
"""配線用遮断器（ブレーカー）が落ちるしくみ。左に電源、上の線に配線用遮断器、右に器具。電流の粒が回る。
流れる電流が定格以下なら動作しない。定格の 1.25 倍・2 倍では、決まった時間のうちに動作して電気を止める。短絡ではすぐに止める。
spec の data: {"title": "…", "sub": "…",
              "seq": [{"kind": "ok",    "In": 20, "I": 15, "t": "見出し", "d": "下の一言"},   # 定格以下 → 動作しない
                      {"kind": "over",  "In": 20, "I": 25, "t": "…", "d": "…"},            # 定格の 1.25 倍 か 2 倍 → 時間は場面が決める
                      {"kind": "short", "In": 20, "t": "…", "d": "…"}, …（1〜6 個）],         # 短絡（ショート）→ すぐに遮断
              "fin": {"lines": ["…", "…", "…"]}}
動作時間（配線用遮断器）: 定格 30A 以下 = 1.25 倍 60 分・2 倍 2 分／30A を超え 50A 以下 = 1.25 倍 60 分・2 倍 4 分。それ以外の倍率・定格はエラー。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。部品に名前を付け、今話している所を黄色で示す。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, lerp, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 4.6, 5.0
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"
CI, CR, RED, GRN, HOT = "#4fd1ff", "#c39bff", "#ff5b5b", "#57e39b", "#ff9f43"   # 電流・器具・危険・入・熱

def _seq(data): return (data or {}).get("seq") or [{"kind": "ok", "In": 20, "I": 15, "t": "", "d": ""}]

def _num(x):
    x = round(float(x), 2)
    return f"{int(x)}" if x == int(x) else f"{x:g}"

def limit(it):
    """(倍率, 動作時間[分])。ok → (倍率, None)。short → (None, 0)"""
    kind = it.get("kind", "ok"); In = float(it.get("In", 20))
    if not 0 < In <= 50: raise ValueError("breaker: 定格 In は 50A 以下")
    if kind == "short": return None, 0
    r = float(it["I"]) / In
    if kind == "ok":
        if r > 1.0 + 1e-9: raise ValueError("breaker: kind=ok は I ≦ In")
        return r, None
    t125, t2 = (60, 2) if In <= 30 else (60, 4)
    if abs(r - 1.25) < 1e-6: return r, t125
    if abs(r - 2.0) < 1e-6: return r, t2
    raise ValueError("breaker: kind=over は 定格の 1.25 倍 か 2 倍 だけ")

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("breaker: seq は 1〜6 個")
    for it in _seq(data):
        if it.get("kind", "ok") not in ("ok", "over", "short"): raise ValueError("breaker: kind は ok / over / short")
        limit(it)
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n): steps.append(f"s{i + 1}"); nat.append(nat[-1] + T_STEP)
    steps.append("fin"); nat.append(nat[-1] + T_FIN)
    return tuple(steps), tuple(nat), ()

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}
        self.steps, self.nat, _ = plan(data)
        self.seq = _seq(data); self.calc = [limit(x) for x in self.seq]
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
        self.K = lambda px: px * k; self._cache = {}
        T = lambda s, px, c="#ffffff", b=True: text_sprite(s, self.K(px), c, b)
        self.rows = []
        fin = data.get("fin") or {}
        for j, it in enumerate(self.seq + [dict(t=fin.get("t") or "ブレーカーは電線を守る", d=fin.get("d", ""))]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), self.K(50), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), self.K(38), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), self.K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), self.K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.fin_lines = [_fit(x, self.K(46), 880 * k, "#ffffff") for x in (fin.get("lines") or ["定格以下 → 動作しない", "定格の1.25倍 → 60分以内", "定格の2倍 → 2分以内（30A以下）"])]
        self.s_title = _fit(data.get("title") or "配線用遮断器", self.K(84), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "ブレーカーが落ちるしくみ", self.K(48), (960 if not wide else 660) * k, YEL)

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
        if a <= 0.01: return
        st = self.st; X, Y = self.P((x, y))
        st.d.rounded_rectangle([st.X(X), st.Y(Y), st.X(X + w), st.Y(Y + h)], radius=st.R(r), outline=rgb(YEL) + (int(255 * clamp(a)),), width=st.lw(ow))
    def _mix(self, c0, c1, k):
        a, b = rgb(c0), rgb(c1); return "#%02x%02x%02x" % tuple(int(lerp(a[i], b[i], clamp(k))) for i in range(3))
    def _wire(self, pts, color, a, w=8):
        self._line(pts, "#0b1430", w + 7, a); self._line(pts, color, w, a)

    def _dots(self, path, speed, tr, a, n, color):
        seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; L = sum(seg)
        if L <= 0 or a <= 0.01: return
        for j in range(n):
            d = (tr * speed + j * L / n) % L
            for (p, q), sl in zip(zip(path, path[1:]), seg):
                if d <= sl:
                    f = d / sl if sl else 0; x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; break
                d -= sl
            X, Y = self.P((x, y)); self.st.dot(X, Y, 9, color, a, outline="#0b1430", ow=2)

    def _clock(self, cx, cy, r, a, color=YEL):
        if a <= 0.01: return
        st = self.st; X, Y = self.P((cx, cy)); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.ellipse([st.X(X - r), st.Y(Y - r), st.X(X + r), st.Y(Y + r)], outline=col, width=st.lw(6))
        self._line([(cx, cy), (cx, cy - r * 0.62)], color, 6, a); self._line([(cx, cy), (cx + r * 0.46, cy + r * 0.2)], color, 6, a)

    def _circuit(self, it, cal, a, tr, lt=9.0, dim=1.0, intro=False):
        kind = it.get("kind", "ok"); a = a * dim; In = float(it.get("In", 20))
        XS, Tp, Bt, XR = 110, 180, 410, 860; BX, BW = 250, 270                      # 電源の x・上の線・下の線・器具の x・遮断器の箱
        self._rect(0, 60, 1000, 420, 24, CARD, 0.5 * a, outline=LINE, ow=3)
        ratio, tmin = cal if cal else (0.0, None)
        over, short = kind == "over", kind == "short"
        t_trip = 3.0 if over else (1.9 if short else 99.0)                           # このステップの中で「切」になる時刻
        trip = sg(lt, t_trip, t_trip + 0.35) if (over or short) and not intro else 0.0
        heat = (sg(lt, 0.6, 1.6) * (1 - trip)) if (over or short) and not intro else 0.0
        wc = self._mix("#e8eefc", RED if (short or (ratio or 0) >= 2) else HOT, heat)
        # 電線（上の線は遮断器の箱の左右で分ける）
        self._wire([(XS, 251), (XS, Tp), (BX, Tp)], "#e8eefc", a)
        if heat > 0.05: self.st.glow(*self.P(((BX + BW + XR) / 2, Tp)), 150, RED if short else HOT, 0.35 * heat * a)
        self._wire([(BX + BW, Tp), (XR, Tp), (XR, 238)], wc, a)
        self._wire([(XR, 342), (XR, Bt), (XS, Bt), (XS, 339)], "#e8eefc", a)
        # 電流の粒
        if not intro:
            flow_a = a * (1 - trip)
            if short: path, sp_, n, col = [(XS, 251), (XS, Tp), (600, Tp), (600, Bt), (XS, Bt), (XS, 339)], 620, 16, RED
            else:
                path = [(XS, 251), (XS, Tp), (XR, Tp), (XR, Bt), (XS, Bt), (XS, 339)]
                sp_, n, col = 120 + 150 * (ratio or 0), (8 if not over else (12 if ratio < 2 else 16)), (CI if not over else (HOT if ratio < 2 else RED))
            self._dots(path, sp_, tr, flow_a, n, col)
            if not short and "I" in it: self.T(self.sp(f"{_num(it['I'])}A", 44, col), 740, Bt - 22, a * sg(lt, 0.3, 0.8), "center")
        # 電源
        X, Y = self.P((XS, 295)); st = self.st
        st.dot(X, Y, 44, "#1b2d5e", a, outline="#e8eefc", ow=4)
        self._line([(XS - 22 + i * 4.4, 295 - 13 * math.sin(i / 10 * 2 * math.pi)) for i in range(11)], "#e8eefc", 5, a)
        self.T(self.sp("電源", 38, "#e8eefc"), XS + 58, 290, a); self.T(self.sp("100V", 36, "#c9d6f5"), XS + 58, 334, a)
        # 配線用遮断器
        hlb = (over or short or kind == "ok") and not intro
        self._rect(BX, Tp - 52, BW, 104, 16, "#22366e", a, outline=YEL if hlb else "#e8eefc", ow=6 if hlb else 4)
        self.T(self.sp("配線用遮断器", 38, YEL if hlb else "#e8eefc"), BX + BW / 2, Tp - 66, a, "center")
        self.T(self.sp(f"定格{_num(In)}A", 40, "#ffffff"), BX + 18, Tp + 15, a)
        px0 = BX + BW - 82
        if trip < 0.99: self._rect(px0, Tp - 30, 64, 60, 12, GRN, a * (1 - trip)); self.T(self.sp("入", 40, NAVY), px0 + 32, Tp + 15, a * (1 - trip), "center")
        if trip > 0.01: self._rect(px0, Tp - 30, 64, 60, 12, RED, a * trip); self.T(self.sp("切", 40, "#ffffff"), px0 + 32, Tp + 15, a * trip, "center")
        # 電線の名前
        self.T(self.sp("電線", 38, YEL if heat > 0.3 else "#e8eefc"), 690, Tp - 26, a, "center")
        # 器具
        da = 0.35 if short else 1.0
        self._rect(XR - 30, 238, 60, 104, 10, "#1b2d5e", a, outline=CR, ow=4)
        self._line([(XR + (0 if i in (0, 6) else (-16 if i % 2 else 16)), 248 + i * 14) for i in range(7)], CR, 7, a * da)
        self.T(self.sp("器具", 38, "#ffffff"), XR - 84, 304, a * da, "center")
        # 短絡の線
        if short and not intro:
            sa = sg(lt, 0.3, 0.8); xs = 600
            self._line([(xs, Tp), (xs, lerp(Tp, Bt, sa))], RED, 9, a)
            self.T(self.sp("短絡", 42, RED), xs + 66, 318, a * sa, "center")
        # まん中の表示（動作時間）
        if intro: return
        cx, cy = 480, 296
        if kind == "ok":
            b = sg(lt, 1.4, 2.0); self.T(self.sp("動作しない", 54, GRN), cx, cy + 20, a * b, "center")
        elif over:
            b = sg(lt, 1.4, 2.0)
            self._clock(cx - 150, cy, 34, a * b); self.T(self.sp(f"{tmin}分以内", 58, YEL), cx + 36, cy + 20, a * b, "center")
            self.T(self.sp("→ 電気を止める", 40, "#ffffff"), cx, cy + 80, a * trip, "center")
        else:
            b = sg(lt, 1.2, 1.8); self.T(self.sp("すぐに遮断", 56, RED), 420, cy + 20, a * b, "center")

    def _formula(self, it, cal, a):
        kind = it.get("kind", "ok"); W = "#ffffff"; In = _num(it.get("In", 20))
        if kind == "ok":
            self._row_of([self.sp(f"流れる電流 {_num(it['I'])}A ≦ 定格 {In}A", 44, W)], 500, 536, a)
            self._row_of([self.sp("定格以下 → ", 44, W), self.sp("動作しない", 48, GRN)], 500, 596, a, gap=4)
        elif kind == "over":
            r, tmin = cal
            self._row_of([self.sp(f"{_num(it['I'])}A ÷ 定格 {In}A ＝ ", 44, W), self.sp(f"{_num(r)}倍", 48, YEL)], 500, 536, a, gap=4)
            self._row_of([self.sp(f"定格の{_num(r)}倍 → ", 44, W), self.sp(f"{tmin}分以内に動作", 48, YEL)], 500, 596, a, gap=4)
        else:
            self._row_of([self.sp("短絡（ショート）→ ", 44, W), self.sp("とても大きな電流", 48, RED)], 500, 536, a, gap=4)
            self._row_of([self.sp("ブレーカーが、すぐに電気を止める", 40, "#c9d6f5")], 500, 596, a)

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
        if j == 0:                                                                  # intro: 回路だけ（部品の名前を見せる）
            self._circuit(self.seq[0], None, sg(lt, 0.8, 1.6), r, intro=True)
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
            self._formula(it, cal, sg(lt, 0.9, 1.5))
        self._header(j - 1, sg(lt, 0.0, 0.4) if j <= n else 1.0)
        if self.wide: self._rows(j - 1)
        return st.frame()
