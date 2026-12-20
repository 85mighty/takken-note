# -*- coding: utf-8 -*-
"""長い動画のスライド1枚から、宣伝用のショート (縦 1080×1920) を作る。
  python3 shorts.py specs/R8_menjo.json 4 [--hook "5問免除は誰が使える？"]
  過去の動画 (specs/_archive) にも使える。音声つきのスライドがなければ、その1枚だけ音声を作る。
画面: 上=フック（大きな文字）／中=スライド／字幕（大きめ）。
YouTube ショートの画面UIに隠れる所には何も置かない: 上 240px（時計・ノッチ・検索ボタン）／下 480px（チャンネル名・タイトル・ボタン）／左右 56px（縦長の端末では左右が切れる）
出力: out/<outdir>/shorts/<name>_s04.mp4 と .txt（タイトル・概要欄。本編のURLは videos.json から）
"""
import argparse, json, os, re, subprocess, sys

def subs_plain(t): return (t or "").replace("【", "").replace("】", "")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SW, SH = 1080, 1920
SAFE_T, BOT, MX = 240, 480, 56      # ショートのUIに隠れる範囲: 上・下・左右（ここには文字を置かない）
TOP, SLIDE_Y = 500, 500            # フック帯の下端（フックの文字は SAFE_T〜TOP の間）・スライドの位置
CW = SW - 2 * MX                   # 中身の幅
SUB_MAXC = 11                      # 字幕1枚の最大文字数（TTS に入れる印の位置と、字幕の区切りを同じにする）
PHOTO_H, PHOTO_MIN, PHOTO_GAP = 330, 240, 12   # short_photo（写真）の高さ: スライドを幅いっぱいに入れた残りを写真に使う（PHOTO_MIN〜PHOTO_H）。フックの下・スライドの上
SUB_ROOM = 190                     # スライドの下に残す字幕のぶん
ZONE = SH - TOP - BOT - SUB_ROOM   # フック帯の下〜字幕の上: 写真とスライドを置ける高さ
NAVY = (26, 61, 124)
ANIM_TOP, ANIM_H = 430, 820         # spec.anim（コードで描くアニメーション）を置く場所: フック帯（SAFE_T〜ANIM_TOP）のすぐ下から、字幕の上まで
ANIM_BG = (15, 30, 61)

def spec_path(name):
    for d in ("specs", os.path.join("specs", "_archive")):
        p = os.path.join(HERE, d, name + ".json")
        if os.path.exists(p): return p
    return None

def _font(size, bold=True):
    import subs
    from PIL import ImageFont
    return ImageFont.truetype(subs.font_path("BIZ UDPゴシック Bold" if bold else "BIZ UDPゴシック Regular"), size, index=0)

def _wrap(d, text, fnt, maxw):
    """幅に収まるように折る。改行（\n）はそのまま行の区切りにする"""
    import subs
    lines = []
    for para in text.split("\n"):
        cur = ""
        for c in subs._split(para, 9) if len(para) > 9 else [para]:
            if d.textlength(cur + c, font=fnt) > maxw and cur: lines.append(cur); cur = c
            else: cur += c
        if cur: lines.append(cur)
    return lines

def _trim(sl):
    """余白を切る（中身の周り 30px だけ残す）→ 幅いっぱいに広げたとき文字が大きくなる"""
    from PIL import ImageOps
    bb = ImageOps.invert(sl.convert("L")).point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb: return sl
    return sl.crop((max(0, bb[0] - 30), max(0, bb[1] - 30), min(sl.size[0], bb[2] + 30), min(sl.size[1], bb[3] + 30)))

def render_narrow(G, title, sub, body, name="sh_narrow", photo_h=0):
    """縦動画用: スライドを幅 1080px のページで描き直す（表が折り返されて文字が大きくなる）。
    余白を切って「幅いっぱい（CW）」に広げたときの高さが、置ける高さに収まる中で、文字がいちばん大きい倍率を選ぶ。
    photo_h>0（写真入り）: 写真のぶんを引いた高さに収める。題名はフックと重なるので出さない。
    自由配置の要素(ov)があるときは座標が合わないので None（従来の 16:9 を使う）"""
    if "class='ov" in body: return None
    body = body.replace("class='two'", "class='two-narrow'")              # 縦では2列を上下に積む
    body = G.ILL_RE.sub("", body)                                           # 縦ではイラストを外して字幕の場所を空ける
    head = f"<h1>{G.E(title)}</h1>" if title and not photo_h else ""      # 縦では小見出しは出さない。写真入りは題名も出さない（すぐ上のフックと同じ内容）
    avail = ZONE - (photo_h + PHOTO_GAP if photo_h else 0)             # フック帯と字幕の間から、写真のぶんを引く
    import vkit as V, subs
    oldW, oldst = G.W, V.SUB_STYLE; G.W = CW
    st = subs.load_style(V.SUB_STYLE)
    if st.get("slide_theme") == "kokuban": V.SUB_STYLE = dict(st, slide_theme="paper")   # 縦では黒板の枠が合わないので紙だけ
    try:
        best = small = None
        for sc in ((1.0, 0.9, 0.8, 0.7, 0.6) if "class='huge" in body else (1.4, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6)):   # 大きい倍率から。大文字の場面はこれ以上大きくすると折り返す
            im, ch, png = G._render_once(head, body, name, sc)
            cut = _trim(im.crop((0, 0, CW, min(im.size[1], ch + 40))))
            fh = int(cut.size[1] * CW / cut.size[0])                        # 幅いっぱいに広げたときの高さ
            if fh <= avail: best = (cut, fh, png, sc); break
            if small is None or fh < small[1]: small = (cut, fh, png, sc)
        if best is None and small and small[1] <= avail * 1.3: best = small    # 少しはみ出すだけなら、縦用を少し縮めて使う（16:9 に戻すより文字が大きい）
        if best is None: return None
        cut, fh, png, sc = best
    finally:
        G.W = oldW; V.SUB_STYLE = oldst
    cut.save(png)
    return png

CHAR_H = 608                       # 話すキャラクター（16:9 → 1080×608）を下部に置くときの高さ

def background(slide_png, hook, out, long_label="", crop169=True, char_h=0, photo=None):
    """char_h>0 なら、スライドは上部に収め（高さ上限）、下に char_h ぶんの空きを残す（あとで動画を重ねる）。
    photo（画像のパス）があれば、フックのすぐ下に幅いっぱいで置き、スライドはその下に幅いっぱいで入れる。
    写真の高さ = スライドを入れた残り（PHOTO_MIN〜PHOTO_H）→ スライドが主役で、写真は残りの場所"""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (SW, SH), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, SW, TOP], fill=NAVY)
    size = 88
    while True:                                  # フックは SAFE_T〜TOP の間（上はノッチ・検索ボタンに隠れる）に収める
        f = _font(size); lines = _wrap(d, hook, f, CW - 40); lh = int(size * 1.3)
        if (len(lines) <= 3 and lh * len(lines) <= TOP - SAFE_T - 20) or size <= 48: break
        size -= 4
    y = SAFE_T + (TOP - SAFE_T - lh * len(lines)) // 2
    for l in lines:
        d.text(((SW - d.textlength(l, font=f)) / 2, y), l, font=f, fill="white", stroke_width=3, stroke_fill=(10, 25, 60)); y += lh
    sl = Image.open(slide_png).convert("RGB")
    from PIL import ImageOps
    if crop169: sl = sl.crop((0, 0, sl.size[0], min(sl.size[1], int(sl.size[0] * 9 / 16))))
    sl = _trim(sl)                               # 余白を切って文字を大きく
    sl = sl.resize((CW, int(sl.size[1] * CW / sl.size[0])))
    top = SLIDE_Y
    if photo and not char_h:
        try:
            ph = max(PHOTO_MIN, min(PHOTO_H, ZONE - PHOTO_GAP - sl.size[1]))          # スライドを幅いっぱいに入れた残りが写真の高さ
            phi = ImageOps.fit(Image.open(photo).convert("RGB"), (CW, ph), centering=(0.5, 0.4))   # 横長に切り出す（少し上寄り）
            im.paste(phi, (MX, SLIDE_Y)); top = SLIDE_Y + ph + PHOTO_GAP
        except Exception as e:
            print(f"  ※ 쇼츠 사진을 넣지 못했습니다: {str(e)[:100]}", flush=True)
    maxh = SH - BOT - char_h - top - (20 if char_h else SUB_ROOM)                  # 下の安全域と字幕のぶんを残す
    if sl.size[1] > maxh: sl = sl.resize((int(sl.size[0] * maxh / sl.size[1]), maxh))
    im.paste(sl, ((SW - sl.size[0]) // 2, top))
    if char_h:
        d.rectangle([0, SH - BOT - char_h, SW, SH - BOT], fill=(236, 240, 247))     # キャラ動画の下地（動画が来るまでの色）
    else:
        d.line([MX, top + sl.size[1], SW - MX, top + sl.size[1]], fill=(220, 220, 220), width=3)
    d.rectangle([0, SH - BOT + 60, SW, SH], fill=NAVY)                              # 下はチャンネル名・タイトル・ボタンが重なるので、文字は置かず色だけ（白い字が読めるよう濃い色）
    im.save(out)
    return (SH - BOT - char_h) if char_h else top + sl.size[1]

def background_anim(hook, out):
    """アニメーション入りのショートの下地: 上にフック（小さめ）、その下は濃い色だけ（アニメーションの動画と字幕を重ねる）"""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (SW, SH), ANIM_BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, SW, ANIM_TOP], fill=NAVY)
    size = 76
    while True:
        f = _font(size); lines = _wrap(d, hook, f, CW - 40); lh = int(size * 1.28)
        if (len(lines) <= 2 and lh * len(lines) <= ANIM_TOP - SAFE_T - 16) or size <= 44: break
        size -= 4
    y = SAFE_T + (ANIM_TOP - SAFE_T - lh * len(lines)) // 2
    for l in lines:
        d.text(((SW - d.textlength(l, font=f)) / 2, y), l, font=f, fill="white", stroke_width=3, stroke_fill=(10, 25, 60)); y += lh
    im.save(out)
    return ANIM_TOP + ANIM_H

def anim_plan(spec, s, V):
    """spec.anim.script = [[ステップ名, 読み上げ], ...] → (字幕にする文の一覧, 各ステップが始まる文の番号)。
    スタジオで読み上げ（speech）を直してあれば、その文を使い、場面の切り替えは文の数の割合で合わせる"""
    script = [(str(a), str(b)) for a, b in (spec.get("anim") or {}).get("script") or []]
    groups = [V.split_sentences(tx) or [tx] for _n, tx in script]
    sents = [x for g in groups for x in g]; starts, c = [], 0
    for g in groups: starts.append(c); c += len(g)
    speech = (s.get("speech") or "").strip()
    if speech and speech != "".join(tx for _n, tx in script).strip():
        new = V.split_sentences(speech) or [speech]
        if len(new) != len(sents): starts = [min(len(new) - 1, round(k * len(new) / max(1, len(sents)))) for k in starts]
        sents = new
    return sents, starts

def make_anim(spec, G, s, i, hook, log):
    """spec.anim があるショート: スライドの代わりに、コードで描いたアニメーション（anim/<場面>.py）を置く。
    読み上げの TTS で各ステップの開始時刻を測り、その長さに合わせてアニメーションを描く → 声と絵がずれない"""
    import anim, registry, subs, vkit as V
    scene = anim.get((spec.get("anim") or {}).get("scene")); adata = (spec.get("anim") or {}).get("data")
    STEPS = anim.steps_of(scene, adata)[0]
    sents, starts = anim_plan(spec, s, V)
    if len(starts) != len(STEPS): raise SystemExit(f"anim.script は {len(STEPS)} 個（{' / '.join(STEPS)}）必要です。いまは {len(starts)} 個")
    odir = os.path.join(G.OUT, "shorts"); os.makedirs(odir, exist_ok=True)
    base = os.path.join(odir, f"{spec['name']}_s{i:02d}")
    hook = hook or s.get("short_hook") or (s.get("title") or spec.get("label", "")).replace("｜", "\n").split("\n")[0]
    reg = registry.load(); v = registry.get(reg, spec.get("short_target") or spec["name"]) or {}
    mp3 = base + ".mp3"
    tp = G.cached_tts(V.ssml_sentences(sents, maxc=SUB_MAXC), mp3)
    total = V.dur(mp3) + 1.5
    ts = [tp.get(f"s{k}") for k in range(len(sents))]
    if any(x is None for x in ts):                                                   # 印の時刻が取れなかった文があれば、文字数で配分
        lens = [max(1, len(x)) for x in sents]; span = max(1.0, total - 1.5); acc, ts = 0.3, []
        for n in lens: ts.append(acc); acc += span * n / sum(lens)
    cues = [0.0] + [max(0.0, ts[k] - 0.15) for k in starts[1:]]                      # 声より少しだけ早く絵を切り替える
    for k in range(1, len(cues)): cues[k] = max(cues[k], cues[k - 1] + 0.3)
    log(f"  애니메이션 장면: {scene.__name__.split('.')[-1]} · 단계 시작(초) {' '.join(f'{c:.1f}' for c in cues)} · 전체 {total:.1f}초")
    amp4 = base + "_anim.mp4"
    anim.render(scene, amp4, cues, total, SW, ANIM_H, V.FPS, log, data=adata)
    bottom = background_anim(hook, base + "_bg.png")
    st = dict(subs.load_style(spec.get("sub_style")))
    st.update(size=max(58, min(int(st["size"] * 0.8), 72)), max_chars=SUB_MAXC, max_lines=1)
    st["bottom"] = max(BOT + 10, SH - ((bottom + SH - BOT) // 2) - subs.band_height(st) // 2)
    old = V.SUB_STYLE; V.SUB_STYLE = st
    try:
        V.encode_subtitled(base + "_bg.png", mp3, "0", total, sents, tp, base + ".mp4", odir, os.path.basename(base), width=SW, height=SH,
                           layers=[{"type": "video", "file": amp4, "x": 0, "y": ANIM_TOP, "w": SW, "h": ANIM_H, "t": 0}], tune=None)
    finally:
        V.SUB_STYLE = old
    url = v.get("url") or ""
    title = f"{hook.replace(chr(10), '｜')} {spec.get('short_tags') or '#宅建 #宅建士'}"
    desc = (s.get("short_desc") or desc_line(" ".join(sents)) or hook.replace(chr(10), " "))[:70]
    pin = f"詳しくは本編で▶ {url}" if url else "（本編の URL を登録すると、ここに固定コメント用の一文が入ります）"
    tpm = thumb_prompt(spec, dict(s, speech=" ".join(sents)), hook, desc)
    open(base + ".txt", "w", encoding="utf-8").write(f"【タイトル】\n{title}\n\n【概要欄】\n{desc}\n\n【固定コメント】\n{pin}\n\n【ChatGPT サムネイル用プロンプト（9:16）】\n{tpm}\n")
    for f in (mp3, amp4, base + "_bg.png"):
        if os.path.exists(f): os.remove(f)
    log(f"쇼츠 완성 (애니메이션): {base}.mp4  {total:.0f}초")
    return {"video": base + ".mp4", "title": title, "description": desc, "dur": round(total, 1), "url_missing": not url}

_TRANSITION = re.compile(r"^(こんにちは|まず|次に|つぎに|そして|さて|では|最後に|続いて|つづいて|ここで|それでは|今日は|きょうは|[0-9０-９一二三四五六七八九十]+\s*つ[めも目]|[①-⑳]|(第)?[0-9０-９一二三四五六七八九十]+に)")

def desc_line(speech):
    """ショートの概要欄 1 行: 読み上げから「中身のある最初の文」を選ぶ。
    「2つめ、実務です。」「まず結論から。」のような前置き・つなぎの文は飛ばし、【】の強調がある文があればそれを優先する。"""
    sents = [x.strip() for x in re.split(r"(?<=[。！？])", speech or "") if x.strip()]
    good = [x for x in sents if len(subs_plain(x)) >= 12 and not _TRANSITION.match(x)]
    pick = next((x for x in good if "【" in x), None) or (good[0] if good else (sents[0] if sents else ""))
    return subs_plain(pick).strip()

def thumb_prompt(spec, s, hook, desc):
    """ChatGPT に貼るショート用サムネイルのプロンプト（docs/THUMB_STYLE.md・docs/SHORTS_RULES.md の形）。サムネイルは自動では作らない"""
    src = desc + " " + subs_plain(s.get("speech") or "")
    src = re.sub(r"[0-9０-９]+\s*点満点", "", src)                                  # 「100点満点」は数字に数えない
    nums = []
    for n in re.findall(r"[0-9０-９][0-9０-９,，.．]*\s*(?:%|％|点|万円|円|人|時間|か月)", src):
        if n not in nums: nums.append(n)
    big = next((n for n in nums if n.endswith(("%", "％"))), nums[0] if nums else "")   # 割合 → それ以外の順
    label = spec.get("short_badge") or (spec.get("label") or "").replace("【ショート】", "").split("｜")[0].split(" ")[0][:14]
    lines = [x for x in hook.split("\n") if x.strip()]
    pts = []
    for n in nums:
        if n not in pts and n != big: pts.append(n)
        if len(pts) >= 3: break
    return "\n".join([
        "日本の資格試験を扱うYouTubeチャンネルの「ショート動画」用サムネイルを1枚作ってください。縦長9:16（1080×1920）。", "",
        f"【テーマ】\n{desc}", "",
        "【画像内に入れる文字：この表記を一字一句そのまま。ほかの文字・数字は入れない】",
        f"最上部の赤い帯（白文字）：{label}",
        f"その下（白に太い黒フチ）：{next((x for x in lines if x.strip() != label), '')}",
        (f"画面中央・いちばん大きく（黄色に太い黒フチと赤い縁取り、強い影）：{big}" if big else f"画面中央・いちばん大きく（黄色に太い黒フチ）：{lines[-1] if lines else ''}"),
        (f"その下の赤い吹き出し（白文字）：{lines[-1]}" if big and len(lines) > 1 and lines[-1] != next((x for x in lines if x.strip() != label), "") else ""),
        ("小さな情報カード（白地・紺文字・左にチェックマーク）：" + "／".join(pts) if pts else ""),
        "", "【ビジュアルスタイル】",
        "日本の人気資格試験解説YouTubeのような、赤・黄色・濃紺・白・黒の高コントラストなデザイン。文字は極太の日本語ゴシック体。太い黒フチ、細い白フチ、強いドロップシャドウ。",
        "いちばん大きな文字はスマホの小さな画面でも一瞬で読める、画面幅の8割ほどの大きさ。黄色いブラシストローク、集中線、光のアクセントを適度に。", "",
        "【人物・背景】\n中央より下に、テーマに合う表情（驚き・喜び・考え込む）の日本人（写真のようにリアルな上半身）。背景はテーマに関係する場所を少しぼかして。", "",
        "【配置】\n重要な文字は画面の中央寄り。左右それぞれ6%と上下8%には文字を置かない（ショートの画面UIに隠れないように）。", "",
        "【禁止事項】\n誤字、文字化け、指定していない文字・数字、英語、実在企業のロゴ、透かしは入れない。数字を変えたり追加したりしない。"])

def make(path, i, hook=None, log=print, character=None):
    """character=True: Hedra で話すキャラクターを下部に重ねる（None なら spec の short_character に従う）"""
    import build_spec, registry, vkit as V
    spec = json.load(open(path, encoding="utf-8"))
    if character is None: character = bool(spec.get("short_character"))
    G = build_spec.setup(spec)
    s = spec["slides"][i - 1]
    if spec.get("anim"): return make_anim(spec, G, s, i, hook, log)                 # コードで描くアニメーションのショート（スライドの音声動画は使わない）
    key = G.slide_key(s.get("title", ""), s.get("sub", ""), s["_body"], s.get("speech", ""))
    seg, png = os.path.join(G.OUT, f"c_{key}.mp4"), os.path.join(G.OUT, f"c_{key}.png")
    if not os.path.exists(seg) and os.path.exists(os.path.join(G.OUT, f"s{i:02d}.mp4")):   # 前回書き出した本編の同じ番号を使う
        seg = os.path.join(G.OUT, f"s{i:02d}.mp4")
        if os.path.exists(os.path.join(G.OUT, f"s{i:02d}.png")): png = os.path.join(G.OUT, f"s{i:02d}.png")
    if not os.path.exists(seg):
        log(f"슬라이드 {i} 의 음성 영상이 없어서 만듭니다…")
        G.build(only=i, name=spec["name"])
    if not os.path.exists(png):
        png, _h = G.render(s["_body"], s.get("title", ""), s.get("sub", ""), f"sh{i:02d}")
    odir = os.path.join(G.OUT, "shorts"); os.makedirs(odir, exist_ok=True)
    base = os.path.join(odir, f"{spec['name']}_s{i:02d}")
    hook = hook or s.get("short_hook") or (s.get("title") or spec.get("label", "")).replace("｜", "\n").split("\n")[0]
    reg = registry.load(); v = registry.get(reg, spec.get("short_target") or spec["name"]) or {}   # 本編 = short_target の動画（なければ自分）
    if spec.get("short_target") and not v: log(f"※ 本編 {spec['short_target']} が URL 대장에 없습니다 → 링크 없이 만듭니다")
    long_title = v.get("yt_title") or (spec.get("youtube") or {}).get("title") or v.get("label") or spec.get("label", "")
    photo = None                                                                     # short_photo: "ai:説明"（または画像のパス・検索語）→ フックの下に写真を1枚
    if s.get("short_photo") or spec.get("short_photo"):
        photo = build_spec.photo_path({"photo": s.get("short_photo") or spec.get("short_photo")}, log)
        log(f"  쇼츠 사진: {'있음' if photo else '준비 실패 → 사진 없이'}")
    narrow = render_narrow(G, s.get("title", ""), s.get("sub", ""), s["_body"], photo_h=PHOTO_MIN if photo else 0)   # 縦向きに描き直せれば文字が大きい方を使う
    import character as CH
    use_char = bool(character and CH.available() and CH.mascot_path())
    if character and not use_char: log("  ※ 캐릭터 생략: Hedra 키(.hedra_api_key) 또는 마스코트(mascot/default.png)가 없습니다")
    bottom = background(narrow or png, hook, base + "_bg.png", long_title, crop169=not narrow, char_h=CHAR_H if use_char else 0, photo=photo)
    # 音声と字幕の時刻は本編と同じ TTS から。cached_tts は同じ読み上げ文なら本編で作った音声と「文ごとの実測時刻」をそのまま返す
    # （以前は文字数で按分していたため、話す速さが文ごとに違うと字幕が遅れた）
    sents = V.split_sentences(s.get("speech", "")) or [""]
    m4a = base + ".mp3"
    try:
        tp = G.cached_tts(V.ssml_sentences(sents, maxc=SUB_MAXC), m4a)                # 字幕（1枚 SUB_MAXC 字）の区切りごとに印を入れて時刻を実測
        total = V.dur(m4a) + 1.5                                                      # 本編と同じく末尾に 1.5 秒の余白
        log(f"  자막 시각: TTS 실측 ({len(sents)}문장 · 자막 조각 표시 {sum(1 for k in tp if '_' in k)}개)")
    except Exception as e:                                                            # TTS が使えないときだけ従来の按分
        log(f"  TTS 시각을 못 얻어 글자 수로 배분합니다 ({str(e)[:80]})")
        m4a = base + ".m4a"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", seg, "-vn", "-c:a", "aac", "-b:a", "128k", m4a], check=True)
        total = V.dur(m4a)
        lens = [max(1, len(x)) for x in sents]; span = max(1.0, total - 1.5); t, tp = 0.4, {}
        for k, n in enumerate(lens): tp[f"s{k}"] = t; t += span * n / sum(lens)
    layers = []
    if use_char:                                                                       # 話すキャラクター（失敗したら通常のショート）
        try:
            cmp4 = base + "_char.mp4"
            CH.talk(CH.mascot_path(), m4a, cmp4, aspect="16:9", resolution=spec.get("short_character_res") or "540p", log=log)
            layers = [{"type": "video", "file": cmp4, "x": 0, "y": SH - BOT - CHAR_H, "w": SW, "h": CHAR_H, "t": 0}]
        except Exception as e:
            log(f"  ✗ 캐릭터 생성 실패 → 캐릭터 없이 만듭니다: {str(e)[:200]}")
            use_char = False; bottom = background(narrow or png, hook, base + "_bg.png", long_title, crop169=not narrow)
    import subs
    st = dict(subs.load_style(spec.get("sub_style")))
    st.update(size=max(58, min(int(st["size"] * 0.8), 72)), max_chars=SUB_MAXC, max_lines=1)    # 縦は1行・やや小さめ。右のボタン（いいね等）と左右の切れに掛からない幅
    if use_char: st["bottom"] = BOT + 28                                                 # キャラ動画の下端に字幕を重ねる
    else: st["bottom"] = max(BOT + 10, SH - ((bottom + SH - BOT) // 2) - subs.band_height(st) // 2)   # スライドと下の安全域の間の真ん中に字幕（安全域より下には出さない）
    old = V.SUB_STYLE; V.SUB_STYLE = st
    try:
        V.encode_subtitled(base + "_bg.png", m4a, "0", total, sents, tp, base + ".mp4", odir, os.path.basename(base), width=SW, height=SH, layers=layers)
    finally:
        V.SUB_STYLE = old
    url = v.get("url") or ("" if spec.get("short_target") else (spec.get("youtube") or {}).get("url")) or ""
    title = f"{hook.replace(chr(10), '｜')} {spec.get('short_tags') or '#宅建 #宅建士'}"   # ショートの題名: フック + タグ2つだけ（宅建以外は spec.short_tags）
    desc = (s.get("short_desc") or desc_line(s.get("speech") or "") or hook.replace(chr(10), " "))[:70]   # 概要欄は1行だけ（リンクなし）
    pin = f"詳しくは本編で▶ {url}" if url else "（本編の URL を登録すると、ここに固定コメント用の一文が入ります）"
    tp = thumb_prompt(spec, s, hook, desc)
    open(base + ".txt", "w", encoding="utf-8").write(f"【タイトル】\n{title}\n\n【概要欄】\n{desc}\n\n【固定コメント】\n{pin}\n\n【ChatGPT サムネイル用プロンプト（9:16）】\n{tp}\n")
    for f in (m4a, base + ".m4a", base + "_bg.png"):
        if os.path.exists(f): os.remove(f)
    log(f"쇼츠 완성: {base}.mp4  {total:.0f}초" + (" (60초를 넘습니다. 쇼츠는 3분까지 올릴 수 있습니다)" if total > 60 else ""))
    return {"video": base + ".mp4", "title": title, "description": desc, "dur": round(total, 1), "url_missing": not url}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("slide", type=int); ap.add_argument("--hook"); ap.add_argument("--character", action="store_true", help="Hedra の話すキャラクターを重ねる"); ap.add_argument("--no-character", action="store_true")
    a = ap.parse_args()
    p = a.spec if os.path.exists(a.spec) else spec_path(a.spec)
    make(p, a.slide, a.hook, log=lambda m: print(m, flush=True), character=(True if a.character else (False if a.no_character else None)))
