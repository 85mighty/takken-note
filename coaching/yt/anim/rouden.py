# -*- coding: utf-8 -*-
"""漏電遮断器が漏電を見つけるしくみ。左に電源、行きの線と帰りの線が漏電遮断器（中に零相変流器の輪）を通って、右の器具へ。
漏電がなければ 行き＝帰り（差 0）→ 動作しない。器具から大地へ電気がもれると 帰りが減る → 差が定格感度電流以上 → 0.1秒以内に遮断。
spec の data: {"title": "…", "sub": "…",
              "seq": [{"kind": "ok",   "I": 10, "t": "見出し", "d": "下の一言"},                 # 漏電なし → 差 0 → 動作しない
                      {"kind": "leak", "I": 10, "leak": 30, "sens": 30, "t": "…", "d": "…"},   # 漏電 leak[mA] ≧ 定格感度電流 sens[mA] → 遮断
                      {"kind": "over", "I": 40, "t": "…", "d": "…"}, …（1〜6 個）],             # 使いすぎ（行き＝帰り）→ 差 0 → 漏電ではない
              "fin": {"lines": ["…", "…", "…"]}}
leak < sens はエラー（「動作しない」とは言い切れないので場面では扱わない）。sens の既定は 30mA、動作時間の表示は 0.1秒以内（高速形）。
ステップ = intro → s1 … sN → fin（1ステップに1文 → 声と絵が合う）。部品に名前を付け、今話している所を黄色で示す。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, lerp, text_sprite, vgrad

VERSION = 1
T_INTRO, T_STEP, T_FIN = 3.0, 4.8, 5.0
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"
CI, CR, RED, GRN, HOT = "#4fd1ff", "#c39bff", "#ff5b5b", "#57e39b", "#ff9f43"   # 電流・器具・危険・入・熱

def _seq(data): return (data or {}).get("seq") or [{"kind": "ok", "I": 10, "t": "", "d": ""}]

def _num(x):
    s = f"{float(x):.3f}".rstrip("0").rstrip(".")
    return s or "0"

def limit(it):
    """(行き[A], 帰り[A], 差[mA])"""
    kind = it.get("kind", "ok"); I = float(it.get("I", 10))
    if I <= 0: raise ValueError("rouden: I は 0 より大きく")
    if kind in ("ok", "over"): return I, I, 0.0
    leak = float(it.get("leak", 30)); sens = float(it.get("sens", 30))
    if leak < sens: raise ValueError("rouden: kind=leak は leak ≧ sens（定格感度電流）")
    return I, I - leak / 1000.0, leak

def plan(data=None):
    n = len(_seq(data))
    if not 1 <= n <= 6: raise ValueError("rouden: seq は 1〜6 個")
    for it in _seq(data):
        if it.get("kind", "ok") not in ("ok", "leak", "over"): raise ValueError("rouden: kind は ok / leak / over")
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
        for j, it in enumerate(self.seq + [dict(t=fin.get("t") or "行きと帰りの差を見る", d=fin.get("d", ""))]):
            lab = f"ステップ{j + 1}" if j < len(self.seq) else "まとめ"
            r = dict(pill=T(lab, 34, NAVY), head=_fit(it.get("t", ""), self.K(50), (1000 if not wide else 980) * k, "#ffffff"),
                     hint=_fit(it.get("d", ""), self.K(38), 1000 * k, YEL) if it.get("d") else None)
            r["row_t"] = _fit(("①②③④⑤⑥"[j] + " " if j < len(self.seq) else "● ") + it.get("t", ""), self.K(40), 640 * k, "#ffffff")
            r["row_d"] = _fit(it.get("d", ""), self.K(32), 640 * k, "#c9d6f5", False) if it.get("d") else None
            self.rows.append(r)
        self.fin_lines = [_fit(x, self.K(46), 880 * k, "#ffffff") for x in (fin.get("lines") or ["漏電なし → 差は 0", "漏電 → 帰りが減る", "差を見つけて、すぐに遮断"])]
        self.s_title = _fit(data.get("title") or "漏電遮断器", self.K(84), (960 if not wide else 660) * k, "#ffffff")
        self.s_sub = _fit(data.get("sub") or "漏電を見つけるしくみ", self.K(48), (960 if not wide else 660) * k, YEL)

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

    def _ring(self, cx, cy, rx, ry, color, a, w=7):
        if a <= 0.01: return
        st = self.st; X, Y = self.P((cx, cy)); col = rgb(color) + (int(255 * clamp(a)),)
        st.d.ellipse([st.X(X - rx), st.Y(Y - ry), st.X(X + rx), st.Y(Y + ry)], outline=col, width=st.lw(w))

    def _circuit(self, it, cal, a, tr, lt=9.0, dim=1.0, intro=False):
        kind = it.get("kind", "ok"); a = a * dim
        XS, Tp, Bt, XR = 110, 180, 410, 850; BX, BW, RX = 244, 316, 312            # 電源の x・行きの線・帰りの線・器具の x・遮断器の箱・輪の x
        GX, GY = 950, 440                                                          # 大地の記号
        self._rect(0, 60, 1000, 420, 24, CARD, 0.5 * a, outline=LINE, ow=3)
        Ig, Ib, dm = cal if cal else (0.0, 0.0, 0.0)
        leak, over = kind == "leak", kind == "over"
        la = sg(lt, 0.5, 1.1) if leak and not intro else 0.0                       # 漏電の線が出る
        trip = sg(lt, 2.9, 3.25) if leak and not intro else 0.0
        hlb = not intro
        # 漏電遮断器の箱（線より先に描く）
        self._rect(BX, Tp - 52, BW, Bt - Tp + 104, 18, "#22366e", a, outline=YEL if hlb else "#e8eefc", ow=6 if hlb else 4)
        self.T(self.sp("漏電遮断器", 40, YEL if hlb else "#e8eefc"), BX + BW / 2, Tp - 66, a, "center")
        # 電線（行き＝上、帰り＝下）
        wc = self._mix("#e8eefc", HOT, sg(lt, 0.6, 1.4)) if over and not intro else "#e8eefc"
        self._wire([(XS, 251), (XS, Tp), (XR, Tp), (XR, 238)], wc, a)
        self._wire([(XR, 342), (XR, Bt), (XS, Bt), (XS, 339)], wc, a)
        # 電流の粒
        if not intro:
            fa = a * (1 - trip)
            path = [(XS, 251), (XS, Tp), (XR, Tp), (XR, Bt), (XS, Bt), (XS, 339)]
            self._dots(path, 300 if over else 200, tr, fa, 16 if over else 9, HOT if over else CI)
            if leak: self._dots([(XR + 30, 290), (GX, 290), (GX, GY - 6)], 150, tr, fa * la, 3, RED)
        # 零相変流器（行きと帰りをまとめて囲む輪）
        zc = RED if (leak and not intro and sg(lt, 1.5, 2.0) > 0.5) else (YEL if hlb else "#e8eefc")
        self._ring(RX, (Tp + Bt) / 2, 40, (Bt - Tp) / 2 + 34, zc, a)
        self.T(self.sp("零相変流器", 36, zc if zc != "#e8eefc" else "#c9d6f5"), RX + 58, 262, a)
        px0 = BX + BW - 150
        if trip < 0.99: self._rect(px0, 300, 70, 62, 12, GRN, a * (1 - trip)); self.T(self.sp("入", 42, NAVY), px0 + 35, 346, a * (1 - trip), "center")
        if trip > 0.01: self._rect(px0, 300, 70, 62, 12, RED, a * trip); self.T(self.sp("切", 42, "#ffffff"), px0 + 35, 346, a * trip, "center")
        # 電源
        X, Y = self.P((XS, 295)); st = self.st
        st.dot(X, Y, 44, "#1b2d5e", a, outline="#e8eefc", ow=4)
        self._line([(XS - 22 + i * 4.4, 295 - 13 * math.sin(i / 10 * 2 * math.pi)) for i in range(11)], "#e8eefc", 5, a)
        self.T(self.sp("電源", 34, "#e8eefc"), XS + 50, 248, a)
        # 器具
        self._rect(XR - 30, 238, 60, 104, 10, "#1b2d5e", a, outline=RED if la > 0.5 else CR, ow=5 if la > 0.5 else 4)
        self._line([(XR + (0 if i in (0, 6) else (-16 if i % 2 else 16)), 248 + i * 14) for i in range(7)], CR, 7, a)
        self.T(self.sp("器具", 38, "#ffffff"), XR + 6, Tp - 24, a, "center")
        # 大地（いつも見せる）と 漏電の線
        ga = a * (1.0 if leak and not intro else 0.45)
        for i, hw in enumerate((34, 22, 10)): self._line([(GX - hw, GY + i * 11), (GX + hw, GY + i * 11)], "#c9d6f5", 6, ga)
        self.T(self.sp("大地", 34, "#c9d6f5"), GX - 82, GY + 28, ga, "center")
        if leak and not intro:
            self._line([(XR + 30, 290), (lerp(XR + 30, GX, clamp(la * 2)), 290)], RED, 8, a)
            if la > 0.5: self._line([(GX, 290), (GX, lerp(290, GY - 4, clamp(la * 2 - 1)))], RED, 8, a)
            self.T(self.sp("漏電", 42, RED), 928, 268, a * la, "center")
        if intro: return
        # 行き・帰りの電流
        b = sg(lt, 0.4, 0.9)
        self.T(self.sp(f"行き {_num(Ig)}A", 40, "#ffffff"), 672, Tp - 24, a * b, "center")
        self.T(self.sp(f"帰り {_num(Ib)}A", 40, RED if leak and sg(lt, 1.2, 1.6) > 0.5 else "#ffffff"), 672, Bt - 24, a * b, "center")
        # まん中の表示（差）
        c2 = sg(lt, 1.6, 2.2)
        if leak: self.T(self.sp(f"差 {_num(dm)}mA", 54, RED), 688, 314, a * c2, "center")
        else: self.T(self.sp("差 0", 54, GRN), 688, 314, a * c2, "center")

    def _formula(self, it, cal, a):
        kind = it.get("kind", "ok"); W = "#ffffff"; Ig, Ib, dm = cal
        if kind == "leak":
            self._row_of([self.sp(f"行き {_num(Ig)}A − 帰り {_num(Ib)}A ＝ ", 42, W), self.sp(f"差 {_num(dm)}mA", 48, RED)], 500, 536, a, gap=4)
            self._row_of([self.sp("差を見つけて → ", 44, W), self.sp("0.1秒以内に遮断", 48, YEL)], 500, 596, a, gap=4)
        elif kind == "over":
            self._row_of([self.sp(f"行き {_num(Ig)}A − 帰り {_num(Ib)}A ＝ ", 42, W), self.sp("差 0", 48, GRN)], 500, 536, a, gap=4)
            self._row_of([self.sp("使いすぎは、漏電ではない", 44, "#c9d6f5")], 500, 596, a)
        else:
            self._row_of([self.sp(f"行き {_num(Ig)}A − 帰り {_num(Ib)}A ＝ ", 42, W), self.sp("差 0", 48, GRN)], 500, 536, a, gap=4)
            self._row_of([self.sp("漏電なし → ", 44, W), self.sp("動作しない", 48, GRN)], 500, 596, a, gap=4)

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
