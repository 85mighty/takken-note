# -*- coding: utf-8 -*-
"""圧着マーク（リングスリーブの刻印）のクイズ。電線がスリーブに入る → 「刻印は？」 → 圧着して刻印が出る。
spec の data: {"items": [{"w": [1.6, 1.6], "a": "○"}, {"w": [2.0, 1.6, 1.6], "a": "小"}, ...], "title": "圧着マーク クイズ", "sub": "…", "key": "まとめの一言"}
ステップ = intro → q1, a1, q2, a2, … → summary（台本も同じ順番で、問いと答えを別の文にする → 声と絵が合う）。
文字は大きく（問い 60px・答え 110px・一覧 30px 以上）。"""
import math
from anim.engine import SS, Stage, clamp, font, lerp, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_Q, T_A, T_SUM = 2.5, 3.0, 2.5, 5.0
INS = ("#22262e", "#f4f4f4", "#d9413a", "#22262e", "#f4f4f4", "#d9413a")       # 黒・白・赤
YEL, NAVY, CARD, LINE = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391"

def _items(data): return (data or {}).get("items") or []

def plan(data):
    n = len(_items(data))
    if not 1 <= n <= 6: raise ValueError("assyaku: items は 1〜6 個")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n):
        steps += [f"q{i + 1}", f"a{i + 1}"]; nat += [nat[-1] + T_Q, nat[-1] + T_Q + T_A]
    steps.append("summary"); nat.append(nat[-1] + T_SUM)
    return tuple(steps), tuple(nat), ()

def _groups(ws):
    out = []
    for d in sorted(set(ws), reverse=True): out.append((d, sum(1 for x in ws if x == d)))
    return out
def label(ws): return " ＋ ".join(f"{d:.1f}mm {c}本" if len(set(ws)) > 1 else f"{d:.1f}mm × {c}本" for d, c in _groups(ws))
def short(ws): return "＋".join(f"{d:.1f}×{c}" for d, c in _groups(ws))

def _fit(s, px, maxw, color, bold=True):
    while px > 24 and font(px * SS, bold).getlength(s) / SS > maxw: px -= 2
    return text_sprite(s, px, color, bold)

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data or {}; self.items = _items(data); n = self.n = len(self.items)
        self.steps, self.nat, _ = plan(data)
        self.wide = wide = layout == "wide"
        dw, dh = (1920, 834) if wide else (1080, 820)
        k = self.k = min(w / dw, h / dh)
        self.st = st = Stage(w, h, k, (w - dw * k) / 2, (h - dh * k) / 2)
        self.base = base = vgrad(st.size, "#0f1e3d", "#16295a")
        self.dw, self.dh = dw, dh
        top = 0
        if wide and title:
            from PIL import ImageDraw
            d = ImageDraw.Draw(base, "RGBA"); ts = _fit(title, 56 * k, 1780 * k, "#ffffff")
            base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
            d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb(LINE), width=4); top = 110
        self.cx = 560 if wide else 540
        self.oy = top if wide else 0                                               # 絵を下げる量
        self.cut = dh if wide else 646                                             # これより下は電線を見せない（縦: 一覧の場所）
        K = lambda px: px * k
        self.s_title = _fit(self.data.get("title") or "圧着マーク クイズ", K(84), (900 if not wide else 1500) * k, "#ffffff")
        self.s_sub = _fit(self.data.get("sub") or "刻印は ○・小・中 のどれ？", K(50), (980 if not wide else 1500) * k, YEL)
        self.s_key = _fit(self.data.get("key") or "", K(56), (1000 if not wide else 1000) * k, YEL) if self.data.get("key") else None
        self.s_qm = text_sprite("？", K(110), YEL)
        self.s_marks = [text_sprite(m, K(80), NAVY) for m in ("○", "小", "中")]
        self.q = []
        for i, it in enumerate(self.items):
            ws = [float(x) for x in it["w"]]; a = str(it["a"])
            self.q.append(dict(ws=ws, a=a,
                num=text_sprite(f"第{i + 1}問", K(38), NAVY),
                lab=_fit(it.get("q") or label(ws), K(62), (1000 if not wide else 1000) * k, "#ffffff"),
                big=text_sprite(a, K(112), NAVY), stamp=text_sprite(a, K(64), "#39424e"),
                chip=_fit(f"{short(ws)} → {a}", K(32), (300 if not wide else 560) * k, "#ffffff"),
                row=_fit(it.get("q") or label(ws), K(50), (640 if not wide else 440) * k, "#ffffff"),
                rmark=text_sprite(a, K(60), NAVY)))

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    # ---- 絵: 電線とリングスリーブ ----
    def _wires(self, q, rise, squeeze, stamp_a, a=1.0):
        st = self.st; cx, oy = self.cx, self.oy; ws = q["ws"]; n = len(ws)
        gap = 46 if n <= 4 else 40 if n == 5 else 34
        sw = max(150, n * gap + 44) * (1 - 0.10 * squeeze); stop, sbot = 262 + oy, 402 + oy
        off = (1 - rise) * 330                                                       # 下から上がってくる
        for j, dia in enumerate(ws):
            x = cx + (j - (n - 1) / 2) * gap * (1 - 0.10 * squeeze)
            iw, cw = (34, 18) if dia >= 2.0 else (26, 13)
            col = INS[j % len(INS)]
            st.rrect(x - iw / 2, 476 + oy + off, iw, 260, 10, col, a, outline="#8792a8", ow=2)   # 絶縁被覆
            st.rrect(x - cw / 2, 240 + oy + off, cw, 240, 5, "#c9793a", a)                        # 心線
            st.rrect(x - cw / 2 + cw * 0.18, 244 + oy + off, max(2, cw * 0.22), 232, 2, "#f0b27a", a * 0.9)
        if self.cut < self.dh:                                                       # 一覧の場所にはみ出した電線を消す
            box = (0, int(st.Y(self.cut)), st.size[0], st.size[1]); st.im.paste(self.base.crop(box), box[:2])
        st.rrect(cx - sw / 2, stop, sw, sbot - stop, 26, "#b9c1cb", a, outline="#e8edf3", ow=4)   # リングスリーブ
        st.rrect(cx - sw / 2 + 10, stop + 10, sw - 20, 20, 10, "#dfe5ec", a * 0.8)
        if squeeze > 0.01:
            fl = math.sin(math.pi * clamp(squeeze)) if squeeze < 1 else 0.0
            if fl > 0.01: st.rrect(cx - sw / 2 - 14, stop - 14, sw + 28, sbot - stop + 28, 34, "#ffffff", 0.55 * fl)
        if stamp_a > 0.01: self.T(q["stamp"], cx, (stop + sbot) / 2 + 24, stamp_a * a, "center")

    def _badge(self, q, mode, u, tr, a=1.0):
        """右の丸: mode 'q' = ？（ゆっくり明滅）、'a' = 答え（ぽんと出る）"""
        st = self.st; x, y = self.cx + (330 if self.wide else 318), 332 + self.oy
        if mode == "q":
            pul = 0.65 + 0.35 * math.sin(tr * 4.0)
            st.dot(x, y, 96, CARD, a * u, outline=YEL, ow=7); self.T(self.s_qm, x, y + 40, a * u * pul, "center")
        else:
            pop = 0.6 + 0.4 * (1 - (1 - clamp(u)) ** 3) + 0.08 * math.sin(math.pi * clamp(u))
            st.glow(x, y, 190, YEL, 0.35 * clamp(u) * a)
            st.dot(x, y, 100 * pop, YEL, a, outline="#ffffff", ow=6); self.T(q["big"], x, y + 42, a * clamp(u * 1.6), "center")

    def _header(self, i, a):
        st = self.st; q = self.q[i]; cx, oy = self.cx, self.oy
        st.rrect(cx - 90, 22 + oy, 180, 58, 29, YEL, a); self.T(q["num"], cx, 66 + oy, a, "center")
        self.T(q["lab"], cx, 168 + oy, a, "center")

    def _list(self, upto, hl=-1, a=1.0, tr=0.0):
        """答えた問題の一覧。縦: 下に 3 列の札／横: 右に行"""
        st = self.st
        if self.wide:
            x0, y0, rw, rh = 1150, 150, 710, min(104, (self.dh - 170) / max(1, self.n))
            for j in range(self.n):
                y = y0 + j * rh; on = j < upto
                st.rrect(x0, y, rw, rh - 14, 20, CARD, a * (1.0 if on else 0.45), outline=YEL if j == hl else LINE, ow=5 if j == hl else 3)
                if on:
                    self.T(self.q[j]["row"], x0 + 28, y + (rh - 14) / 2 + 18, a)
                    st.dot(x0 + rw - 60, y + (rh - 14) / 2, 34, YEL, a); self.T(self.q[j]["rmark"], x0 + rw - 60, y + (rh - 14) / 2 + 22, a, "center")
            return
        cols = 3; cw, ch, gx, gy = 336, 70, 12, 10; x0 = (self.dw - cols * cw - (cols - 1) * gx) / 2; y0 = 656
        for j in range(upto):
            r, c = divmod(j, cols); x, y = x0 + c * (cw + gx), y0 + r * (ch + gy)
            st.rrect(x, y, cw, ch, 18, CARD, a, outline=YEL if j == hl else LINE, ow=4 if j == hl else 3)
            self.T(self.q[j]["chip"], x + cw / 2, y + ch / 2 + 12, a, "center")

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; nat = self.nat; n = self.n
        st.begin(self.base)
        cxm = self.dw / 2
        if t < nat[1]:                                                              # intro
            a = sg(t, 0.1, 0.7); y = 330 + self.oy / 2
            self.T(self.s_title, cxm, y, a, "center"); self.T(self.s_sub, cxm, y + 110, sg(t, 0.6, 1.2), "center")
            for j, m in enumerate(("○", "小", "中")):
                u = sg(t, 1.0 + j * 0.25, 1.5 + j * 0.25); x = cxm + (j - 1) * 220
                st.dot(x, y + 270, 76 * (0.7 + 0.3 * u), YEL, u); self.T(self.s_marks[j], x, y + 270 + 30, u, "center")
            return st.frame()
        if t >= nat[-2]:                                                            # summary
            lt = t - nat[-2]; a = sg(lt, 0.0, 0.6)
            hl = next((j for j, q in enumerate(self.q) if q["a"] == "○"), -1)
            if self.wide:
                self._list(n, hl, 1.0, r)
                if hl >= 0: self._wires(self.q[hl], 1.0, 1.0, 1.0, a); self._badge(self.q[hl], "a", 1.0, r, a)
                if self.s_key: self.T(self.s_key, self.cx, 168 + self.oy, a, "center")
                return st.frame()
            rh = min(126, (self.dh - 40 - (96 if self.s_key else 0)) / n); y0 = 20
            for j, q in enumerate(self.q):
                u = sg(lt, 0.1 + j * 0.15, 0.6 + j * 0.15); y = y0 + j * rh; on = j == hl
                st.rrect(60, y, 960, rh - 14, 22, CARD, u, outline=YEL if on else LINE, ow=6 if on else 3)
                if on: st.rrect(60, y, 960, rh - 14, 22, YEL, 0.10 + 0.08 * math.sin(r * 3.0))
                self.T(q["row"], 100, y + (rh - 14) / 2 + 18, u)
                st.dot(940, y + (rh - 14) / 2, min(40, rh / 2 - 14), YEL, u); self.T(q["rmark"], 940, y + (rh - 14) / 2 + 22, u, "center")
            if self.s_key: self.T(self.s_key, cxm, y0 + n * rh + 62, sg(lt, 1.0, 1.6), "center")
            return st.frame()
        i = min(n - 1, int((t - nat[1]) // (T_Q + T_A))); lt = t - nat[1] - i * (T_Q + T_A); q = self.q[i]
        if lt < T_Q:                                                                # 問い: 電線が入る → ？
            a = sg(lt, 0.0, 0.4)
            self._wires(q, sg(lt, 0.2, 1.4), 0.0, 0.0, 1.0)
            self._header(i, a); self._badge(q, "q", sg(lt, 1.2, 1.7), r)
            self._list(i, -1, 1.0, r)
        else:                                                                       # 答え: 圧着 → 刻印
            la = lt - T_Q
            self._wires(q, 1.0, sg(la, 0.05, 0.45) if la < 0.45 else 1.0, sg(la, 0.4, 0.8), 1.0)
            self._header(i, 1.0); self._badge(q, "a", sg(la, 0.35, 0.9), r)
            self._list(i + (1 if la > 0.9 else 0), i if la > 0.9 else -1, 1.0, r)
        return st.frame()
