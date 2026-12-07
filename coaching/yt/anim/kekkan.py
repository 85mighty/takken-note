# -*- coding: utf-8 -*-
"""欠陥クイズ（電気工事士 技能試験）。絵の横にものさしが出て「これは欠陥？」→ 基準の線が引かれて、欠陥／欠陥ではない が出る。
spec の data: {"items": [{"kind": "sleeve_top", "mm": 3, "limit": 5, "defect": false, "q": "スリーブの上に心線 3mm", "rule": "5mm以上で欠陥", "name": "スリーブの上"}, …],
              "title": "欠陥クイズ", "sub": "これは欠陥？", "key": "まとめの一言"}
kind = sleeve_top（スリーブの上端から心線）／sleeve_bottom（スリーブの下端から心線）／sheath（外装をむいた所の絶縁被覆の長さ）／push（差込口から心線。label で器具の名前）
ステップ = intro → q1, a1, q2, a2, … → summary（問いと答えを別の文にする → 声と絵が合う）。数字は試験センター『欠陥の判断基準』のものだけを data に入れること。"""
import math
from anim.engine import SS, Stage, clamp, font, lerp, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_Q, T_A, T_SUM = 2.5, 3.2, 2.8, 5.0
YEL, NAVY, CARD, LINE, RED, GRN = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391", "#ff5c5c", "#2fbf71"
INS = ("#22262e", "#f4f4f4")

def _items(data): return (data or {}).get("items") or []

def plan(data):
    n = len(_items(data))
    if not 1 <= n <= 6: raise ValueError("kekkan: items は 1〜6 個")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n):
        steps += [f"q{i + 1}", f"a{i + 1}"]; nat += [nat[-1] + T_Q, nat[-1] + T_Q + T_A]
    steps.append("summary"); nat.append(nat[-1] + T_SUM)
    return tuple(steps), tuple(nat), ()

def _mm(v): return (f"{v:g}") + "mm"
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
        self.dw, self.dh = dw, dh; top = 0
        if wide and title:
            from PIL import ImageDraw
            d = ImageDraw.Draw(base, "RGBA"); ts = _fit(title, 56 * k, 1780 * k, "#ffffff")
            base.paste(ts.im, (int(st.X(60) - ts.x0), int(st.Y(86) - ts.base)), ts.im)
            d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb(LINE), width=4); top = 100
        self.cx = 470 if wide else 350                                             # 絵の中心
        self.oy = top if wide else 0
        K = lambda px: px * k
        self.s_title = _fit(self.data.get("title") or "欠陥クイズ", K(88), (900 if not wide else 1500) * k, "#ffffff")
        self.s_sub = _fit(self.data.get("sub") or "これは欠陥？ 欠陥ではない？", K(50), (980 if not wide else 1500) * k, YEL)
        self.s_key = _fit(self.data.get("key") or "", K(52), 1000 * k, YEL) if self.data.get("key") else None
        self.s_qm = text_sprite("？", K(110), YEL)
        self.s_ng, self.s_ok = text_sprite("✕", K(104), "#ffffff"), text_sprite("○", K(104), "#ffffff")
        self.s_ngt, self.s_okt = text_sprite("欠陥", K(56), RED), _fit("欠陥ではない", K(46), 330 * k, GRN)
        self.s_dev = {}
        self.q = []
        for i, it in enumerate(self.items):
            mm, lim = float(it["mm"]), float(it["limit"]); S = min(60.0, 230.0 / max(mm, lim, 1.0))
            lab = it.get("label") or ("器具" if it.get("kind") == "push" else "")
            if lab and lab not in self.s_dev: self.s_dev[lab] = _fit(lab, K(40), 250 * k, "#ffffff")
            self.q.append(dict(kind=it.get("kind", "sleeve_bottom"), mm=mm, lim=lim, S=S, defect=bool(it.get("defect")), label=lab,
                num=text_sprite(f"第{i + 1}問", K(38), NAVY),
                lab=_fit(it.get("q") or "", K(58), (1000 if not wide else 1000) * k, "#ffffff"),
                val=text_sprite(_mm(mm), K(58), "#ffffff"), lim_s=text_sprite(_mm(lim), K(40), "#ffffff"),
                rule=_fit(it.get("rule") or "", K(54), (1000 if not wide else 1000) * k, YEL),
                row=_fit(f"{it.get('name') or ''}：{it.get('rule') or ''}", K(46), (840 if not wide else 600) * k, "#ffffff")))

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    # ---- 絵 ----
    def _wire2(self, y0, y1, kind, a):
        """2本の線（心線 or 絶縁被覆）を y0〜y1 に描く"""
        st = self.st; cx = self.cx
        for j in (0, 1):
            x = cx + (j - 0.5) * 56
            if kind == "cu":
                st.rrect(x - 8, y0, 16, y1 - y0, 4, "#c9793a", a); st.rrect(x - 5, y0 + 2, 4, max(1, y1 - y0 - 4), 2, "#f0b27a", a * 0.9)
            else:
                st.rrect(x - 15, y0, 30, y1 - y0, 8, INS[j], a, outline="#8792a8", ow=2)

    def _picture(self, q, a=1.0):
        """絵を描いて、測る所の (始点 y, 向き) を返す。向き +1 = 下へ、-1 = 上へ"""
        st = self.st; cx, oy = self.cx, self.oy; L = q["mm"] * q["S"]; kind = q["kind"]
        if kind == "sleeve_top":
            y = 470 + oy                                                             # スリーブの上端
            self._wire2(y - L, y + 10, "cu", a); self._wire2(y + 150, y + 250, "ins", a); self._wire2(y + 120, y + 156, "cu", a)
            st.rrect(cx - 80, y, 160, 130, 24, "#b9c1cb", a, outline="#e8edf3", ow=4); st.rrect(cx - 70, y + 10, 140, 18, 9, "#dfe5ec", a * 0.8)
            return y, -1
        y = 330 + oy                                                                 # 上の物の下端
        if kind == "push":
            st.rrect(cx - 130, y - 150, 260, 150, 18, "#59647a", a, outline="#aeb9cf", ow=4)
            for j in (0, 1): st.dot(cx + (j - 0.5) * 56, y - 20, 13, "#1b2233", a)
            sp = self.s_dev.get(q["label"])
            if sp: self.T(sp, cx, y - 78, a, "center")
            self._wire2(y - 6, y + L, "cu", a); self._wire2(y + L, y + L + 150, "ins", a)
            return y, 1
        st.rrect(cx - 80, y - 130, 160, 130, 24, "#b9c1cb", a, outline="#e8edf3", ow=4); st.rrect(cx - 70, y - 120, 140, 18, 9, "#dfe5ec", a * 0.8)
        self._wire2(y - 150, y - 124, "cu", a)                                       # スリーブの上に少し出た心線
        if kind == "sheath":
            self._wire2(y - 4, y + 14, "cu", a); self._wire2(y + 14, y + 14 + L, "ins", a)
            st.rrect(cx - 62, y + 14 + L, 124, 150, 16, "#aab2bd", a, outline="#e0e5ec", ow=3)   # 外装
            return y + 14, 1
        self._wire2(y - 4, y + L, "cu", a); self._wire2(y + L, y + L + 150, "ins", a)   # sleeve_bottom
        return y, 1

    def _ruler(self, q, y0, dr, grow, lim_a, a=1.0):
        """ものさし（1mm の目もり）と、測った長さ。lim_a > 0 で基準の線"""
        st = self.st; d = st.d; x = self.cx + 150; S = q["S"]; span = max(q["mm"], q["lim"]) * S + 40
        ya, yb = (y0, y0 + span) if dr > 0 else (y0 - span, y0)
        st.rrect(x, ya - 6, 74, yb - ya + 12, 8, "#f6e9b0", a * grow, outline="#d8c56a", ow=3)
        step = 1 if S >= 18 else 5
        for m in range(0, int(span / S) + 1, step):
            yy = y0 + dr * m * S
            if not ya - 2 <= yy <= yb + 2: continue
            big = m % 5 == 0; ln = 34 if big else 18
            d.line([(st.X(x), st.Y(yy)), (st.X(x + ln), st.Y(yy))], fill=rgb("#5a4a10") + (int(255 * a * grow),), width=st.lw(4 if big else 2))
        ye = y0 + dr * q["mm"] * S * grow                                            # 測った長さ（黄色い線と数字）
        d.line([(st.X(x - 34), st.Y(y0)), (st.X(x - 34), st.Y(ye))], fill=rgb(YEL) + (int(255 * a),), width=st.lw(8))
        for yy in (y0, ye): d.line([(st.X(x - 50), st.Y(yy)), (st.X(x - 18), st.Y(yy))], fill=rgb(YEL) + (int(255 * a),), width=st.lw(6))
        self.T(q["val"], x + 90, (y0 + ye) / 2 + 22, a * sg(grow, 0.7, 1.0))
        if lim_a > 0.01:                                                             # 基準の線（赤い点線）
            yl = y0 + dr * q["lim"] * S
            for xx in range(-130, 70, 26):
                d.line([(st.X(self.cx + xx), st.Y(yl)), (st.X(self.cx + xx + 14), st.Y(yl))], fill=rgb(RED) + (int(255 * lim_a),), width=st.lw(6))
            st.rrect(self.cx - 250, yl - 30, 116, 60, 30, RED, lim_a); self.T(q["lim_s"], self.cx - 192, yl + 16, lim_a, "center")

    def _badge(self, q, mode, u, tr, a=1.0):
        st = self.st; x, y = self.cx + (540 if self.wide else 565), 360 + self.oy
        if mode == "q":
            pul = 0.65 + 0.35 * math.sin(tr * 4.0)
            st.dot(x, y, 92, CARD, a * u, outline=YEL, ow=7); self.T(self.s_qm, x, y + 40, a * u * pul, "center")
            return
        col = RED if q["defect"] else GRN; pop = 0.6 + 0.4 * (1 - (1 - clamp(u)) ** 3) + 0.08 * math.sin(math.pi * clamp(u))
        st.glow(x, y, 190, col, 0.35 * clamp(u) * a)
        st.dot(x, y, 98 * pop, col, a, outline="#ffffff", ow=6)
        if q["defect"]: self._cross(x, y, 44, a * clamp(u * 1.6))
        else: self.T(self.s_ok, x, y + 38, a * clamp(u * 1.6), "center")
        self.T(self.s_ngt if q["defect"] else self.s_okt, x, y + 176, a * sg(u, 0.4, 1.0), "center")

    def _cross(self, x, y, r, a):
        """✕（フォントにない場合があるので線で描く）"""
        if a <= 0.01: return
        st = self.st; A = int(255 * clamp(a))
        for sx in (1, -1):
            st.d.line([(st.X(x - r), st.Y(y - sx * r)), (st.X(x + r), st.Y(y + sx * r))], fill=(255, 255, 255, A), width=st.lw(16))

    def _header(self, i, a):
        st = self.st; q = self.q[i]; cx = self.dw / 2 if not self.wide else 620; oy = self.oy
        st.rrect(cx - 90, 20 + oy, 180, 58, 29, YEL, a); self.T(q["num"], cx, 64 + oy, a, "center")
        self.T(q["lab"], cx, 158 + oy, a, "center")

    def _rows(self, upto, hl=-1, a=1.0):
        """横長: 右に、答えた問題の基準を並べる"""
        st = self.st; x0, y0, rw = 1240, 150, 640; rh = min(104, (self.dh - 170) / max(1, self.n))
        for j in range(self.n):
            y = y0 + j * rh; on = j < upto
            st.rrect(x0, y, rw, rh - 14, 20, CARD, a * (1.0 if on else 0.4), outline=YEL if j == hl else LINE, ow=5 if j == hl else 3)
            if on: self.T(self.q[j]["row"], x0 + 24, y + (rh - 14) / 2 + 16, a)

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; nat = self.nat; n = self.n
        st.begin(self.base); cxm = self.dw / 2
        if t < nat[1]:                                                              # intro
            y = 320 + self.oy / 2
            self.T(self.s_title, cxm, y, sg(t, 0.1, 0.7), "center"); self.T(self.s_sub, cxm, y + 110, sg(t, 0.6, 1.2), "center")
            for j, (col, sp) in enumerate(((RED, self.s_ng), (GRN, self.s_ok))):
                u = sg(t, 1.0 + j * 0.3, 1.5 + j * 0.3); x = cxm + (j - 0.5) * 260
                st.dot(x, y + 280, 84 * (0.7 + 0.3 * u), col, u)
                if j == 0: self._cross(x, y + 280, 38, u)
                else: self.T(sp, x, y + 280 + 36, u, "center")
            return st.frame()
        if t >= nat[-2]:                                                            # summary: 基準の一覧
            lt = t - nat[-2]
            if self.wide:
                self._rows(n, -1, 1.0)
                if self.s_key: self.T(self.s_key, 620, 420 + self.oy / 2, sg(lt, 0.2, 0.8) * (0.8 + 0.2 * math.sin(r * 3.0)), "center")
                return st.frame()
            rh = min(126, (self.dh - 40 - (96 if self.s_key else 0)) / n); y0 = 20
            for j, q in enumerate(self.q):
                u = sg(lt, 0.1 + j * 0.15, 0.6 + j * 0.15); y = y0 + j * rh
                st.rrect(60, y, 960, rh - 14, 22, CARD, u, outline=LINE, ow=3)
                st.dot(112, y + (rh - 14) / 2, 14, YEL, u)
                self.T(q["row"], 150, y + (rh - 14) / 2 + 16, u)
            if self.s_key: self.T(self.s_key, cxm, y0 + n * rh + 62, sg(lt, 1.0, 1.6), "center")
            return st.frame()
        i = min(n - 1, int((t - nat[1]) // (T_Q + T_A))); lt = t - nat[1] - i * (T_Q + T_A); q = self.q[i]
        y0, dr = self._picture(q, sg(lt, 0.0, 0.5) if lt < T_Q else 1.0)
        if lt < T_Q:                                                                # 問い: 絵 → ものさし → ？
            self._ruler(q, y0, dr, sg(lt, 0.6, 1.6), 0.0)
            self._header(i, sg(lt, 0.0, 0.4)); self._badge(q, "q", sg(lt, 1.4, 1.9), r)
            if self.wide: self._rows(i)
        else:                                                                       # 答え: 基準の線 → 欠陥／欠陥ではない → 基準の文
            la = lt - T_Q
            self._ruler(q, y0, dr, 1.0, sg(la, 0.1, 0.6))
            self._header(i, 1.0); self._badge(q, "a", sg(la, 0.5, 1.0), r)
            if self.wide: self._rows(i + (1 if la > 1.0 else 0), i if la > 1.0 else -1)
            else: self.T(q["rule"], cxm, 780, sg(la, 0.8, 1.3), "center")
        return st.frame()
