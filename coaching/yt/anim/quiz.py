# -*- coding: utf-8 -*-
"""選択式クイズ（ショートをたくさん作るための場面）。問い → 選択肢 → 正解が光って、理由（と出典）が出る。
spec の data: {"title": "欠陥？セーフ？", "sub": "意外とセーフ編", "key": "まとめの一言",
              "items": [{"q": "問い（\\n で改行可、2行まで）", "choices": ["欠陥", "セーフ"], "a": 1,
                         "why": "理由（2行まで）", "src": "出典（例: 欠陥の判断基準 12-5）", "sum": "一覧に出す短い形（省略可）"}, …]}
ステップ = intro → q1, a1, … → summary（問いと答えを別の文にする → 声と絵が合う）。items は 1〜6 個、choices は 2〜3 個。
正解の色: 欠陥・失格・使えない・NG は赤、セーフ・OK・使える は緑、そのほかは黄（item の "color" で red/green/yellow/white/black を指定できる）。
文字: 問い 56px、選択肢 60px、理由 44px、出典 34px（出来上がり 1080 幅で）。"""
import math
from anim.engine import SS, Stage, clamp, font, rgb, sg, text_sprite, vgrad

VERSION = 1
T_INTRO, T_Q, T_A, T_SUM = 2.5, 3.4, 3.6, 5.0
YEL, NAVY, CARD, LINE, RED, GRN = "#ffd84a", "#0f1e3d", "#1b2d5e", "#3b5391", "#ff5c5c", "#2fbf71"
NAMED = {"red": RED, "green": GRN, "yellow": YEL, "white": "#f4f4f4", "black": "#22262e"}
NG_WORDS = ("欠陥", "失格", "使えない", "NG", "✕", "×", "だめ", "ダメ", "受験できない")
OK_WORDS = ("セーフ", "OK", "使える", "○", "欠陥ではない", "できる", "問題なし")

def _items(data): return (data or {}).get("items") or []

def plan(data):
    n = len(_items(data))
    if not 1 <= n <= 6: raise ValueError("quiz: items は 1〜6 個")
    for it in _items(data):
        if not 2 <= len(it.get("choices") or []) <= 3: raise ValueError("quiz: choices は 2〜3 個")
        if not 0 <= int(it.get("a", 0)) < len(it["choices"]): raise ValueError("quiz: a が choices の範囲外")
    steps, nat = ["intro"], [0.0, T_INTRO]
    for i in range(n):
        steps += [f"q{i + 1}", f"a{i + 1}"]; nat += [nat[-1] + T_Q, nat[-1] + T_Q + T_A]
    steps.append("summary"); nat.append(nat[-1] + T_SUM)
    return tuple(steps), tuple(nat), ()

def _w(s, px, bold=True): return font(px * SS, bold).getlength(s) / SS

def _wrap(s, px, maxw, bold=True):
    """2行まで。\\n があればそこで切る。なければ『、』や空白の近くで切る"""
    if "\n" in s: return s.split("\n")[:2]
    if _w(s, px, bold) <= maxw: return [s]
    best = None
    for i in range(1, len(s)):
        a, b = s[:i], s[i:]
        if _w(a, px, bold) > maxw: break
        good = a[-1] in "、。）」 　" or b[0] in "（「"
        if _w(b, px, bold) <= maxw and (best is None or good or abs(len(a) - len(b)) < abs(len(best[0]) - len(best[1])) and not best[2]):
            best = (a, b, good)
    return [best[0], best[1]] if best else [s]

def _lines(s, px, maxw, color, bold=True, minpx=30):
    """2行に収まるまで小さくして、文字の絵（行ごと）を返す"""
    while px > minpx:
        ls = _wrap(s, px, maxw, bold)
        if all(_w(l, px, bold) <= maxw for l in ls): break
        px -= 2
    return [text_sprite(l, px, color, bold) for l in _wrap(s, px, maxw, bold)], px

def _fit1(s, px, maxw, color, bold=True):
    while px > 26 and _w(s, px / 1.0, bold) > maxw: px -= 2
    return text_sprite(s, px, color, bold)

LIGHT = ("#f4f4f4", YEL, "#ffffff")
def _ink(fill): return NAVY if fill in LIGHT else "#ffffff"                     # 正解の札の上の文字の色

def _color(it, text):
    c = it.get("color")
    if c: return NAMED.get(c, c)
    if any(w in text for w in OK_WORDS) and not any(text.startswith(w) for w in ("使えない",)): return GRN
    if any(w in text for w in NG_WORDS): return RED
    return YEL

class Scene:
    def __init__(self, w=1080, h=820, layout="tall", title="", data=None):
        self.data = data = data or {}; self.items = _items(data); n = self.n = len(self.items)
        self.steps, self.nat, _ = plan(data)
        self.wide = wide = layout == "wide"
        dw, dh = (1920, 834) if wide else (1080, 820)
        k = self.k = min(w / dw, h / dh)
        self.st = st = Stage(w, h, k, (w - dw * k) / 2, (h - dh * k) / 2)
        self.base = base = vgrad(st.size, "#0f1e3d", "#16295a")
        self.dw, self.dh = dw, dh; top = 0
        if wide and title:
            from PIL import ImageDraw
            d = ImageDraw.Draw(base, "RGBA"); ts, _ = _lines(title, 56 * k, 1780 * k, "#ffffff")
            base.paste(ts[0].im, (int(st.X(60) - ts[0].x0), int(st.Y(86) - ts[0].base)), ts[0].im)
            d.line([(st.X(60), st.Y(112)), (st.X(1860), st.Y(112))], fill=rgb(LINE), width=4); top = 100
        self.top = top
        self.cw = 1180 if wide else 1000                                          # 中身の幅
        self.cx = 640 if wide else dw / 2                                         # 中身の中心（横長は右に一覧）
        K = lambda px: px * k
        self.s_title, _ = _lines(data.get("title") or "クイズ", K(86), self.cw * k, "#ffffff")
        self.s_sub, _ = _lines(data.get("sub") or "", K(52), self.cw * k, YEL) if data.get("sub") else ([], 0)
        self.s_key, _ = _lines(data.get("key") or "", K(48), (self.cw if not wide else 1500) * k, YEL) if data.get("key") else ([], 0)
        self.s_qm = text_sprite("？", K(96), YEL)
        self.q = []
        for i, it in enumerate(self.items):
            ch = [str(c) for c in it["choices"]]; a = int(it.get("a", 0)); nc = len(ch)
            bw = (self.cw - 40 * (nc - 1)) / nc
            cs = []
            for j, c in enumerate(ch):
                sp, px = _lines(c, K(64), (bw - 40) * k, "#ffffff")
                acol = _color(it, c)
                dark = [text_sprite(x, px, _ink(acol)) for x in _wrap(c, px, (bw - 40) * k)] if j == a and _ink(acol) != "#ffffff" else None
                cs.append(dict(sp=sp, dark=dark))
            qs, _ = _lines(it.get("q") or "", K(56), self.cw * k, "#ffffff")
            ws, _ = _lines(it.get("why") or "", K(44), (self.cw - 60) * k, YEL)
            src = text_sprite(it["src"], K(34), "#c9d6f5", False) if it.get("src") else None
            summ = it.get("sum") or (it.get('q') or '').replace("\n", "")
            ans = text_sprite(ch[a], K(42), NAVY if _color(it, ch[a]) in LIGHT + (GRN, RED) else "#ffffff"); aw = ans.tw / SS / k + 44
            rw = ((self.dw - 120) if not wide else 1600) - aw - 70
            row = _fit1(summ, K(42), rw * k, "#ffffff")
            self.q.append(dict(num=text_sprite(f"第{i + 1}問", K(38), NAVY), qs=qs, cs=cs, a=a, nc=nc, bw=bw, ws=ws, src=src,
                               acol=_color(it, ch[a]), row=[row], ans=ans, aw=aw))

    def T(self, sp, x, y, a=1.0, align="left"):
        st = self.st; st.text(sp, st.X(x) / SS, st.Y(y) / SS, a, align)

    def _block(self, sps, cx, y, lh, a, align="center"):
        for j, sp in enumerate(sps): self.T(sp, cx, y + j * lh, a, align)

    def _mark(self, x, y, r, ok, a):
        """正解の印（○ か ✓）を線で描く"""
        if a <= 0.01: return
        st = self.st; A = int(255 * clamp(a))
        st.dot(x, y, r, "#ffffff", a)
        pts = [(x - r * 0.5, y + r * 0.02), (x - r * 0.12, y + r * 0.42), (x + r * 0.55, y - r * 0.4)]
        st.d.line(st.pts(pts), fill=rgb(GRN if ok else RED) + (A,), width=st.lw(r * 0.28), joint="curve")

    def _question(self, i, lt, ans):
        """問い・選択肢。ans = 答えの出方（0〜1）"""
        st = self.st; q = self.q[i]; cx = self.cx; y0 = 20 + self.top
        a0 = sg(lt, 0.0, 0.4) if not ans else 1.0
        st.rrect(cx - 90, y0, 180, 56, 28, YEL, a0); self.T(q["num"], cx, y0 + 42, a0, "center")
        nq = len(q["qs"]); self._block(q["qs"], cx, y0 + 156 + (0 if nq > 1 else 36), 76, a0)
        yb = y0 + 300; bh = 170; x0 = cx - self.cw / 2
        for j, c in enumerate(q["cs"]):
            u = sg(lt, 0.5 + j * 0.25, 0.9 + j * 0.25) if not ans else 1.0
            x = x0 + j * (q["bw"] + 40); right = j == q["a"]
            dim = 1 - 0.65 * ans if not right else 1.0
            fill = CARD if not (right and ans) else q["acol"]
            if right and ans > 0.01: st.glow(x + q["bw"] / 2, yb + bh / 2, q["bw"] * 0.62, q["acol"], 0.35 * ans)
            st.rrect(x, yb, q["bw"], bh, 28, CARD, u * dim, outline=YEL if (right and ans) else "#7f93c8", ow=6 if right and ans else 4)
            if right and ans > 0.01: st.rrect(x, yb, q["bw"], bh, 28, fill, u * ans * 0.92)
            n = len(c["sp"]); lh = 68
            col_a = u * dim
            yy = yb + bh / 2 + 22 - (n - 1) * lh / 2
            if c["dark"] and right and ans > 0.01:
                self._block(c["sp"], x + q["bw"] / 2, yy, lh, col_a * (1 - ans)); self._block(c["dark"], x + q["bw"] / 2, yy, lh, col_a * ans)
            else: self._block(c["sp"], x + q["bw"] / 2, yy, lh, col_a)
            if right and ans > 0.01: self._mark(x + q["bw"] - 34, yb + 30, 30 * (0.6 + 0.4 * ans), q["acol"] != RED, ans)
            if right and ans > 0.01 and q["acol"] in ("#22262e", "#f4f4f4"): st.rrect(x, yb, q["bw"], bh, 28, q["acol"], 0, outline=YEL, ow=6)
        return yb + bh

    def draw(self, t, step, tr=None):
        r = t if tr is None else tr; st = self.st; nat = self.nat; n = self.n
        st.begin(self.base); cx = self.cx if self.wide else self.dw / 2
        if t < nat[1]:                                                              # intro
            cxm = self.dw / 2; y = 300 + self.top / 2
            self._block(self.s_title, cxm, y - (len(self.s_title) - 1) * 50, 100, sg(t, 0.1, 0.7))
            if self.s_sub: self._block(self.s_sub, cxm, y + 110, 66, sg(t, 0.6, 1.2))
            u = sg(t, 1.1, 1.6); st.dot(cxm, y + 290, 76 * (0.7 + 0.3 * u), CARD, u, outline=YEL, ow=6)
            self.T(self.s_qm, cxm, y + 290 + 34, u * (0.75 + 0.25 * math.sin(r * 4)), "center")
            return st.frame()
        if t >= nat[-2]:                                                            # summary: 答えの一覧
            lt = t - nat[-2]
            x0, rw = (60, self.dw - 120) if not self.wide else (160, 1600)
            rh = min(118, (self.dh - 50 - self.top - (90 if self.s_key else 0)) / n); y0 = 24 + self.top
            for j, q in enumerate(self.q):
                u = sg(lt, 0.1 + j * 0.15, 0.6 + j * 0.15); y = y0 + j * rh
                st.rrect(x0, y, rw, rh - 14, 22, CARD, u, outline=LINE, ow=3)
                aw = q["aw"]
                st.rrect(x0 + 18, y + (rh - 14) / 2 - 30, aw, 60, 30, q["acol"], u, outline="#8792a8" if q["acol"] in ("#22262e",) else None, ow=3); self.T(q["ans"], x0 + 18 + aw / 2, y + (rh - 14) / 2 + 15, u, "center")
                self.T(q["row"][0], x0 + 40 + aw, y + (rh - 14) / 2 + 15, u)
            if self.s_key: self._block(self.s_key, self.dw / 2, y0 + n * rh + 58, 60, sg(lt, 1.0, 1.6))
            return st.frame()
        i = min(n - 1, int((t - nat[1]) // (T_Q + T_A))); lt = t - nat[1] - i * (T_Q + T_A); q = self.q[i]
        if lt < T_Q:
            yb = self._question(i, lt, 0.0)
            u = sg(lt, 1.4, 1.9); self.T(self.s_qm, cx, yb + 170, u * (0.7 + 0.3 * math.sin(r * 4)), "center")
        else:
            la = lt - T_Q; ans = sg(la, 0.0, 0.5)
            yb = self._question(i, lt, ans)
            a2 = sg(la, 0.7, 1.2)
            if a2 > 0.01 and q["ws"]:
                nw = len(q["ws"]); h = 40 + nw * 60 + (46 if q["src"] else 0)
                st.rrect(cx - self.cw / 2, yb + 44, self.cw, h, 26, NAVY, a2 * 0.92, outline=YEL, ow=4)
                self._block(q["ws"], cx, yb + 44 + 66, 60, a2)
                if q["src"]: self.T(q["src"], cx, yb + 44 + 66 + nw * 60 - 8, a2, "center")
        if self.wide:                                                               # 横長: 右に、答えた問題の一覧
            x0, y0, rw = 1300, 140, 580; rh = min(104, (self.dh - 160) / max(1, n)); done = i + (1 if lt >= T_Q + 1.0 else 0)
            for j in range(n):
                y = y0 + j * rh; on = j < done; qq = self.q[j]
                st.rrect(x0, y, rw, rh - 14, 20, CARD, 1.0 if on else 0.4, outline=YEL if j == i else LINE, ow=5 if j == i else 3)
                if on:
                    aw = qq["ans"].tw / SS / self.k + 36
                    st.rrect(x0 + 14, y + (rh - 14) / 2 - 28, aw, 56, 28, qq["acol"], 1.0); self.T(qq["ans"], x0 + 14 + aw / 2, y + (rh - 14) / 2 + 14, 1.0, "center")
        return st.frame()
