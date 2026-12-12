# -*- coding: utf-8 -*-
"""数字の読みをひらがなにする（ElevenLabs 用）。ElevenLabs は「8200円」を「はちせん…」と読むことがあるので、
送る前に「はっせんにひゃくえん」のように書き換える。字幕は元の文のまま（この変換は読み上げにだけ使う）。
単位ごとの音の変化（いっ・はっ・じゅっ・ぴゃく・ぜん など）と、日付・月・時刻・分数・小数・%・万・億を扱う。"""
import re

VERSION = 1                                  # 読みを直したら上げる（声の名前に入るので、TTS とスライド動画が作り直しになる）

D = ["", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"]
HYAKU = ["", "ひゃく", "にひゃく", "さんびゃく", "よんひゃく", "ごひゃく", "ろっぴゃく", "ななひゃく", "はっぴゃく", "きゅうひゃく"]
SEN = ["", "せん", "にせん", "さんぜん", "よんせん", "ごせん", "ろくせん", "ななせん", "はっせん", "きゅうせん"]

def _u4(n):
    """1〜9999"""
    s = SEN[n // 1000] + HYAKU[n // 100 % 10]
    t, o = n // 10 % 10, n % 10
    if t: s += ("" if t == 1 else D[t]) + "じゅう"
    return s + D[o]

def num(n):
    if n == 0: return "ゼロ"
    out = ""
    for unit, name in ((10 ** 12, "ちょう"), (10 ** 8, "おく"), (10 ** 4, "まん")):
        if n >= unit:
            q = n // unit; out += ("いっ" if q == 1 and name == "ちょう" else _u4(q)) + name; n %= unit
    return out + (_u4(n) if n else "")

def _soku(n, head):
    """促音（っ）になる単位: 1・6・8・10 の後で い→いっ など。head = 単位の読み"""
    k = num(n)
    o, t = n % 10, n % 100
    if o == 1 and t != 11 or (o == 1 and t == 11): k = k[:-2] + "いっ"
    elif o == 6: k = k[:-2] + "ろっ"
    elif o == 8: k = k[:-2] + "はっ"
    elif o == 0 and n % 100 != 0 and n % 10 == 0: k = k[:-3] + "じゅっ"
    return k + head

def _h_unit(n, plain, p):
    """ふん/ぷん・ほん/ぽん 型（1・3・4・6・8・10 で半濁音）"""
    o = n % 10
    if o in (1, 6, 8) or (o == 0 and n % 100 != 0): return _soku(n, p)
    if o in (3, 4): return num(n) + p
    return num(n) + plain

DAY = {1: "ついたち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか", 6: "むいか", 7: "なのか", 8: "ようか", 9: "ここのか", 10: "とおか",
       14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか"}

def counter(n, c):
    if c == "円": return (num(n)[:-2] + "よ" if n % 10 == 4 else num(n)) + "えん"
    if c in ("点",): return _soku(n, "てん") if n % 10 in (1, 8, 0) and n % 100 != 0 else num(n) + "てん"
    if c in ("回", "か月", "ヶ月", "カ月", "個", "階", "冊", "歳", "才", "週間", "か所", "カ所"):
        if c in ("歳", "才") and n == 20: return "はたち"
        h = {"回": "かい", "か月": "かげつ", "ヶ月": "かげつ", "カ月": "かげつ", "個": "こ", "階": "かい", "冊": "さつ", "歳": "さい", "才": "さい",
             "週間": "しゅうかん", "か所": "かしょ", "カ所": "かしょ"}[c]
        return _soku(n, h) if n % 10 in (1, 6, 8, 0) and n % 100 != 0 else num(n) + h
    if c == "分": return _h_unit(n, "ふん", "ぷん")
    if c == "本": return _h_unit(n, "ほん", "ぽん")
    if c == "人": return {1: "ひとり", 2: "ふたり"}.get(n) or ((num(n)[:-2] + "よ") if n % 10 == 4 else num(n)) + "にん"
    if c in ("時", "時間"):
        o = n % 10; k = num(n)
        if o == 4: k = k[:-2] + "よ"
        elif o == 7: k = k[:-2] + "しち"
        elif o == 9: k = k[:-3] + "く"
        return k + ("じ" if c == "時" else "じかん")
    if c == "月": return {4: "しがつ", 7: "しちがつ", 9: "くがつ"}.get(n) or num(n) + "がつ"
    if c == "日": return DAY.get(n) or ((num(n)[:-2] + "しち") if n % 10 == 7 else num(n)) + "にち"
    if c in ("年", "年度", "年間"):
        k = (num(n)[:-2] + "よ") if n % 10 == 4 else num(n)
        return k + {"年": "ねん", "年度": "ねんど", "年間": "ねんかん"}[c]
    if c in ("万", "億", "万円", "億円", "万人"): return num(n) + {"万": "まん", "億": "おく", "万円": "まんえん", "億円": "おくえん", "万人": "まんにん"}[c]
    return None

COUNTERS = ["万円", "億円", "万人", "か月", "ヶ月", "カ月", "週間", "年度", "年間", "時間", "か所", "カ所", "円", "点", "回", "個", "階", "冊", "歳", "才", "分", "本", "人", "時", "月", "日", "年", "万", "億"]
_NUM = r"(\d{1,3}(?:,\d{3})+|\d+)"

def yomi(s):
    def i(x): return int(x.replace(",", ""))
    s = re.sub(r"(\d{1,2}):(\d{2})", lambda m: counter(int(m.group(1)), "時") + ("" if m.group(2) == "00" else counter(int(m.group(2)), "分")), s)   # 13:00
    s = re.sub(r"(\d+)月(\d+)日", lambda m: counter(int(m.group(1)), "月") + counter(int(m.group(2)), "日"), s)                                  # 日付
    s = re.sub(r"(?<![\d月])1日(?!間)", "いちにち", s)                                                                                               # 1日1時間 → いちにち
    s = re.sub(r"(\d+)分の(\d+)", lambda m: num(int(m.group(1))) + "ぶんの" + num(int(m.group(2))), s)                                           # 4分の3
    s = re.sub(r"(\d+)\.(\d+)\s*(%|％)", lambda m: num(int(m.group(1))) + "てん" + "".join(D[int(c)] or "ゼロ" for c in m.group(2)) + "パーセント", s)
    s = re.sub(r"(\d+)\s*(%|％)", lambda m: num(int(m.group(1))) + "パーセント", s)
    s = re.sub(r"(\d+)\.(\d+)", lambda m: (num(int(m.group(1))) if int(m.group(1)) else "れい") + "てん" + "".join(D[int(c)] or "ゼロ" for c in m.group(2)), s)
    s = re.sub(r"(?<=[ぁ-んァ-ヶ一-龥])〜(?=[ぁ-んァ-ヶ一-龥])", "から", s)
    s = re.sub(_NUM + "(" + "|".join(COUNTERS) + ")", lambda m: counter(i(m.group(1)), m.group(2)) or m.group(0), s)
    s = re.sub(_NUM, lambda m: num(i(m.group(1))), s)
    return s
