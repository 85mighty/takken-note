# -*- coding: utf-8 -*-
"""コードで描くアニメーション（ショート用）。場面 = anim/<名前>.py。
spec の "anim": {"scene": "synapse", "script": [["intro", "読み上げ"], ...]} で使う（shorts.py が呼ぶ）。
ブラウザも外部サービスも使わない: PIL で 1 コマずつ描いて ffmpeg に流す → VPS でそのまま動く・お金がかからない・文字が崩れない。"""
import importlib

SCENES = ("synapse", "takken_exam", "takken_road", "flow", "assyaku", "kekkan", "fukusen", "quiz", "sanro", "ohm", "gousei", "sansen", "breaker", "rouden")

def get(name):
    if name not in SCENES: raise ValueError(f"anim: 場面 '{name}' はありません（使えるもの: {', '.join(SCENES)}）")
    return importlib.import_module(f"anim.{name}")

def steps_of(mod, data=None):
    """(ステップ名, 区切りの時刻, くり返してよいステップ)。中身を data で受け取る場面（flow など）は mod.plan(data)"""
    if hasattr(mod, "plan"): return mod.plan(data)
    return mod.STEPS, mod.NAT, getattr(mod, "LOOP", ())

def render(scene, out, cues, total, w, h, fps, log=print, first=0, layout="tall", title="", loop=False, data=None):
    """cues = 各ステップの開始時刻（秒）。読み上げの長さに合わせて、場面の進み方を伸び縮みさせる。
    first = cues[0] が場面の何番目のステップか（本編では 1 枚で 1 ステップだけ見せることがある）。
    1 ステップにかける時間は、もとの長さの 2.5 倍まで（それより長く話す間は、最後の形で止めて粒だけ揺らす）。
    loop=True: 話が長いステップは、止めずに何回かくり返して見せる（LOOP にあるステップだけ）。data = 場面に渡す中身（flow の items など）"""
    from anim import engine
    mod = get(scene) if isinstance(scene, str) else scene
    STEPS, NAT, LOOPS = steps_of(mod, data)
    if first + len(cues) > len(STEPS): raise ValueError(f"anim: ステップの数が合いません（場面 {len(STEPS)} / 台本 {first}+{len(cues)}）")
    sc = mod.Scene(w, h, layout=layout, title=title, **({"data": data} if data is not None else {}))
    plan = []
    for k, c in enumerate(cues):
        end = cues[k + 1] if k + 1 < len(cues) else total; span = max(0.2, end - c)
        n0, n1 = NAT[first + k], NAT[first + k + 1]; nat = n1 - n0
        reps = max(1, int(span // (nat * 2.2 + 1.5))) if loop and STEPS[first + k] in LOOPS else 1
        L = span / reps; play = min(L - (1.2 if reps > 1 else 0), nat * 2.5)
        plan.append((c, L, max(0.2, play), n0, nat))
    ends = [cues[k + 1] if k + 1 < len(cues) else total for k in range(len(cues))]
    def frame(t):
        k = 0
        for i, c in enumerate(cues):
            if t >= c: k = i
        c, L, play, n0, nat = plan[k]; tl = max(0.0, t - c)
        rep = int(tl // L); u0 = min(0.5, 0.75 / nat) if rep else 0.0             # 2回目からは、前のステップの名残りが消える所を飛ばして始める
        u = 1.0 if t >= ends[k] else u0 + (1 - u0) * engine.clamp((tl - rep * L) / play)   # くり返しの各回: play 秒で動かし、残りは最後の形で止める
        return sc.draw(n0 + u * nat, first + k, tr=t)
    n = engine.encode(out, w, h, fps, total, frame)
    log(f"  애니메이션: {mod.__name__.split('.')[-1]} · {n}프레임 · {total:.0f}초")
    return out
