# -*- coding: utf-8 -*-
"""コードで描くアニメーション（ショート用）。場面 = anim/<名前>.py。
spec の "anim": {"scene": "synapse", "script": [["intro", "読み上げ"], ...]} で使う（shorts.py が呼ぶ）。
ブラウザも外部サービスも使わない: PIL で 1 コマずつ描いて ffmpeg に流す → VPS でそのまま動く・お金がかからない・文字が崩れない。"""
import importlib

SCENES = ("synapse",)

def get(name):
    if name not in SCENES: raise ValueError(f"anim: 場面 '{name}' はありません（使えるもの: {', '.join(SCENES)}）")
    return importlib.import_module(f"anim.{name}")

def render(scene, out, cues, total, w, h, fps, log=print):
    """cues = 各ステップの開始時刻（秒）。読み上げの長さに合わせて、場面の進み方を伸び縮みさせる"""
    from anim import engine
    mod = get(scene) if isinstance(scene, str) else scene
    if len(cues) != len(mod.STEPS): raise ValueError(f"anim: ステップの数が合いません（場面 {len(mod.STEPS)} / 台本 {len(cues)}）")
    sc = mod.Scene(w, h)
    marks = list(cues) + [total]
    def frame(t):
        tn, k = engine.warp(t, marks, mod.NAT)
        return sc.draw(tn, k)
    n = engine.encode(out, w, h, fps, total, frame)
    log(f"  애니메이션: {mod.__name__.split('.')[-1]} · {n}프레임 · {total:.0f}초")
    return out
