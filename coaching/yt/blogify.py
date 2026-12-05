# -*- coding: utf-8 -*-
"""spec から WordPress (takken.ekunblog.com) の記事を作って発行する。
  python3 blogify.py specs/R8_xxx.json            … coaching/blog/<slug>.html を作るだけ
  python3 blogify.py specs/R8_xxx.json --publish  … 画像を上げて発行し、記事URLを spec に保存
記事の形: 導入 → YouTube 埋め込み → スライドごとに 見出し・イラスト・要点・解説 → 動画への誘導・関連動画
"""
import argparse, html, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "coaching", "blog"))
BLOG_DIR = os.path.join(ROOT, "coaching", "blog")
CHANNEL = "https://www.youtube.com/@nippon-real"

INLINE = {
    "key": "background:#fff3c4;border-left:6px solid #e0a800;padding:12px 16px;font-weight:bold;margin:1em 0;",
    "note": "color:#666;font-size:0.9em;",
    "big": "font-size:2.2em;font-weight:bold;color:#c0392b;text-align:center;margin:0.5em 0;",
}
TD = {"hi": "background:#ffe8e4;font-weight:bold;", "lo": "background:#e8f0ff;", "c": "text-align:center;"}

def _p(text):
    return f"<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->"

SEIDO_DROP = re.compile(r"こんにちは、NIPPONリアルです。|[^。]*チャンネル登録[^。]*。|(?:ご覧いただき、)?ありがとうございました。|受験される皆さん、応援しています。|[^。]*概要欄[^。]*。|[^。]*本編で[^。]*。")
SEIDO_WORDS = (("このチャンネルの", "当サイトの"), ("このチャンネルで", "当サイトで"), ("この動画", "この記事"), ("今日は、", "この記事では、"))

def _speech_paras(speech, plain=False):
    """読み上げ文を 2〜3文ずつの段落に。plain（seido-note.com）= 動画のあいさつ・チャンネルの案内を外し、記事のことばに直す"""
    t = (speech or "").replace("【", "").replace("】", "")
    if plain:
        t = SEIDO_DROP.sub("", t)
        for x, y in SEIDO_WORDS: t = t.replace(x, y)
    sents = [s for s in re.split(r"(?<=。)", t) if s.strip()]
    out, cur = [], ""
    for s in sents:
        cur += s
        if len(cur) > 110: out.append(cur); cur = ""
    if cur: out.append(cur)
    return [_p(html.escape(x.strip())) for x in out]

def _table(m):
    """表 → スマホでは行ごとのカードに畳める表（各セルに data-label、幅指定は外す）"""
    inner = m.group(1)
    rows = re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", inner)
    heads, out = [], []
    for ri, row in enumerate(rows):
        cls = "now" if re.search(r"<tr class='now'", inner[inner.find(row) - 40: inner.find(row)]) else ""
        cells = re.findall(r"<t([hd])([^>]*)>([\s\S]*?)</t[hd]>", row)
        if ri == 0 and all(k == "h" for k, _a, _t in cells):
            heads = [re.sub(r"<[^>]+>", "", t).strip() for _k, _a, t in cells]
            out.append("<thead><tr>" + "".join(f"<th>{t}</th>" for _k, _a, t in cells) + "</tr></thead><tbody>"); continue
        tds = []
        for ci, (k, attrs, t) in enumerate(cells):
            c = " ".join(x for x in ("hi", "lo", "c") if f"'{x}'" in attrs or f" {x}" in attrs or f"{x} " in attrs)
            lab = heads[ci] if ci < len(heads) else ""
            tag = "th" if k == "h" else "td"
            tds.append(f"<{tag} class='{c}' data-label='{html.escape(lab)}'>{t}</{tag}>")
        out.append(f"<tr class='{cls}'>" + "".join(tds) + "</tr>")
    body = "".join(out) + ("</tbody>" if heads else "")
    return f"<div class='tk-tbl-wrap'><table class='tk-tbl'>{body}</table></div>"

def _web_imgs(body, image_url):
    """本文の {{img:…}}（会社ロゴなど）→ 上げた画像の <img>。上げられない時は消す"""
    import imgsearch
    if "{{img:" not in (body or ""): return body
    def rep(m):
        q = m.group(1).strip(); opts = dict(kv.split("=", 1) for kv in (m.group(2) or "").split(",") if "=" in kv)
        try:
            p = imgsearch.resolve(q, opts.get("kind", "logo"))
            u = image_url(p) if (p and image_url) else None
        except Exception as e:
            print("  로고 이미지를 올리지 못했습니다:", q, e, flush=True); u = None
        return f"<img src=\"{u}\" alt=\"{html.escape(q)}\" style=\"height:{int(opts.get('h', 36))}px;vertical-align:middle;margin-right:8px\"/>" if u else ""
    return imgsearch.TOKEN.sub(rep, body)

def _convert(body):
    """スライドの HTML をブログ用に。見た目は takken-tweaks.php の CSS（tk-*）で整える"""
    b = body or ""
    b = re.sub(r"<div class='two'>", "<div class='tk-two'>", b)
    b = re.sub(r"<div class='key'>", "<div class='tk-key'>", b)
    b = re.sub(r"<p class='note'>", "<p class='tk-note'>", b)
    b = re.sub(r"<div class='big'>", "<div class='tk-big'>", b)
    b = re.sub(r"<ul class='steps'>", "<ul class='tk-steps'>", b)
    b = re.sub(r"<ol class='steps'>", "<ol class='tk-steps'>", b)
    b = re.sub(r"<div class='cover'>", "<div class='tk-cover'>", b)
    b = re.sub(r"<div class='huge'[^>]*>", "<div class='tk-huge'>", b)             # 大文字の場面 → 記事では箇条書きサイズ（動画用の font-size は捨てる）
    b = re.sub(r"<span class='rbox'>", "<span class='tk-rbox'>", b)
    b = re.sub(r"<span class='rvl'[^>]*>", "<span>", b)
    b = re.sub(r"<table>([\s\S]*?)</table>", _table, b)
    b = re.sub(r"\s*\n\s*", "\n", b)
    return f"<!-- wp:html -->\n{b.strip()}\n<!-- /wp:html -->" if b.strip() else ""

def _plain_table(inner):
    rows = re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", inner); head, body = "", []
    for ri, row in enumerate(rows):
        cells = re.findall(r"<t([hd])[^>]*>([\s\S]*?)</t[hd]>", row)
        fix = lambda t: re.sub(r"<(/?)b>", r"<\1strong>", t).strip()
        if ri == 0 and all(k == "h" for k, _t in cells): head = "<thead><tr>" + "".join(f"<th>{fix(t)}</th>" for _k, t in cells) + "</tr></thead>"
        else: body.append("<tr>" + "".join(f"<td>{fix(t)}</td>" for _k, t in cells) + "</tr>")
    return f"<!-- wp:table -->\n<figure class=\"wp-block-table\"><table>{head}<tbody>{''.join(body)}</tbody></table></figure>\n<!-- /wp:table -->"

def _convert_plain(body):
    """tk-* の CSS がないサイト（seido-note.com）用: 表は WordPress の表ブロック、要点は太字の段落、アニメーションのスライドは番号つきの一覧に"""
    b = body or ""; out = []
    m = re.search(r"data-json='([^']+)'", b)
    if "class='anim" in b and m:
        try: items = json.loads(html.unescape(m.group(1))).get("items") or []
        except Exception: items = []
        li = []
        for it in items:
            if it.get("t"): li.append(f"<li><strong>{html.escape(it['t'])}</strong>" + (f"：{html.escape(it['d'])}" if it.get("d") else "") + "</li>")
            elif it.get("w"): li.append(f"<li>{html.escape(' ＋ '.join(str(x) + 'mm' for x in it['w']))} → <strong>{html.escape(str(it.get('a', '')))}</strong></li>")
        return ("<!-- wp:list {\"ordered\":true} -->\n<ol class=\"wp-block-list\">\n" + "\n".join(li) + "\n</ol>\n<!-- /wp:list -->") if li else ""
    for mm in re.finditer(r"<table>([\s\S]*?)</table>|<div class='key'>([\s\S]*?)</div>", b):
        if mm.group(1) is not None: out.append(_plain_table(mm.group(1)))
        elif "概要欄" not in mm.group(2): out.append(_p("<strong>ポイント：</strong>" + re.sub(r"<(/?)b>", r"<\1strong>", mm.group(2).strip())))
    return "\n\n".join(out)

def _raster(path):
    """SVG のイラストは PNG にしてから上げる (WordPress は SVG を受け付けないことが多い)"""
    if not path.endswith(".svg"): return path
    png = path[:-4] + ".png"
    if os.path.exists(png): return png
    from weasyprint import HTML
    with tempfile.TemporaryDirectory() as td:
        pdf = os.path.join(td, "a.pdf")
        HTML(string=f"<html><head><style>@page{{size:800px 450px;margin:0}}body{{margin:0}}</style></head>"
                    f"<body><img src='file://{path}' style='width:800px;height:450px'></body></html>").write_pdf(pdf)
        subprocess.run(["pdftoppm", "-singlefile", "-png", "-r", "96", pdf, png[:-4]], check=True)
    return png

def build(spec, image_url=None):
    """記事の HTML (WordPress ブロック)。image_url(path) を渡すとイラストを入れる"""
    import illust, registry
    reg = registry.load()
    blog = spec.get("blog") or {}
    slides = spec["slides"]
    parts = []
    lead = blog.get("excerpt") or ""
    if lead: parts.append(_p(html.escape(lead)))
    seido = blog.get("site") == "seido"
    if seido:                                                  # seido-note.com: 記事のいちばん上に動画を置く
        parts.append(_p("この記事の内容は、動画でも解説しています。"))
        parts.append("<!--YOUTUBE_EMBED-->")
        if blog.get("note"): parts.append(_p(html.escape(blog["note"])))          # blog.note = 更新日・出典の一言
    if slides and not slides[0].get("title"):                 # 表紙の読み上げを導入に
        parts += _speech_paras(slides[0].get("speech", ""), seido); slides = slides[1:]
    if not seido:
        parts.append(_p("動画でも解説しています。"))
        parts.append("<!--YOUTUBE_EMBED-->")
    for s in slides:
        if s.get("title"):
            parts.append(f"<!-- wp:heading -->\n<h2 class=\"wp-block-heading\">{html.escape(s['title'].replace('｜', '：'))}</h2>\n<!-- /wp:heading -->")
        p = illust.path_for(s)
        if p and image_url:
            try:
                u = image_url(_raster(p))
                parts.append(f"<!-- wp:image {{\"align\":\"center\",\"width\":\"420px\"}} -->\n<figure class=\"wp-block-image aligncenter is-resized\"><img src=\"{u}\" alt=\"\" style=\"width:420px\"/></figure>\n<!-- /wp:image -->")
            except Exception as e:
                print("  일러스트를 올리지 못했습니다:", e, flush=True)
        c = _convert_plain(s.get("body", "")) if seido else _convert(_web_imgs(s.get("body", ""), image_url))
        if c: parts.append(c)
        parts += _speech_paras(s.get("speech", ""), seido)
    if blog.get("sources"):                                    # blog.sources = [["名前", "URL"], …] 公式ページへのリンク
        parts.append("<!-- wp:heading -->\n<h2 class=\"wp-block-heading\">参考（公式ページ）</h2>\n<!-- /wp:heading -->")
        parts.append("<!-- wp:list -->\n<ul class=\"wp-block-list\">\n" + "\n".join(f"<li><a href=\"{u}\" target=\"_blank\" rel=\"noopener\">{html.escape(n)}</a></li>" for n, u in blog["sources"]) + "\n</ul>\n<!-- /wp:list -->")
    parts.append("<!--YOUTUBE_LINK-->")
    rel = []
    for k in spec.get("related") or []:
        v = registry.get(reg, k)
        if v and v.get("url"):
            rel.append(f"<li><a href=\"{v['url']}\" target=\"_blank\" rel=\"noopener\">{html.escape(v.get('label') or v.get('yt_title') or k)}</a></li>")
    if rel:
        parts.append("<!-- wp:heading -->\n<h2 class=\"wp-block-heading\">関連動画</h2>\n<!-- /wp:heading -->")
        parts.append("<!-- wp:list -->\n<ul class=\"wp-block-list\">\n" + "\n".join(rel) + "\n</ul>\n<!-- /wp:list -->")
    what = "資格・年金・給付金の制度は" if seido else "宅建の最新情報は"
    parts.append(_p(f"{what} YouTube チャンネル <a href=\"{CHANNEL}\" target=\"_blank\" rel=\"noopener\">NIPPONリアル</a> でも発信しています。"))
    return "\n\n".join(parts) + "\n"

def youtube_url(spec):
    import registry
    v = registry.get(registry.load(), spec["name"])
    return (spec.get("youtube") or {}).get("url") or (v or {}).get("url") or ""

def save_html(spec, content):
    slug = (spec.get("blog") or {}).get("slug") or spec["name"].lower().replace("_", "-")
    p = os.path.join(BLOG_DIR, f"{slug}.html")
    open(p, "w", encoding="utf-8").write(content)
    return p

def update_existing(spec, spec_path, log=print):
    """すでにある記事（blog.slug）を扱う。新しい記事は作らない。題・抜粋・アイキャッチ・カテゴリーは変えない。
    blog.embed_only = true … 本文は書きかえず、いちばん上に動画だけを入れる（YouTube URL が要る）
    blog.rewrite = true    … 本文を、この spec のスライドから作った記事に書きかえる（URL があれば動画も入る。なければ動画なしで先に直せる）
    blog.also = ["スラッグ", {"slug": "…", "notice": "先頭に入れるお知らせ（HTML 可）"}] … ほかの記事にも動画（とお知らせ）を入れる
    書きかえる前の本文は、いつも out/_blog_backup/ に残す"""
    import publish_wp, registry, time, urllib.parse
    blog = spec["blog"]; skey = blog.get("site") or "takken"; site = publish_wp.site_url(skey); au = publish_wp.auth(skey)
    yt = youtube_url(spec); rewrite = bool(blog.get("rewrite"))
    if not yt and not rewrite and not any(isinstance(x, dict) and x.get("notice") for x in blog.get("also") or []):
        sys.exit("YouTube URL がまだありません。スタジオで URL を入れてから、もう一度「ブログ発行」を押してください（この記事は動画の埋め込みだけを行います）")
    vid = re.search(r"(?:youtu\.be/|v=|shorts/)([\w-]{6,})", yt) if yt else None; vid = vid.group(1) if vid else (yt or None)
    bdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "_blog_backup")
    def find(slug): return publish_wp.call(site, "posts?" + urllib.parse.urlencode({"slug": slug, "status": "publish,draft,pending,future,private", "context": "edit"}), au)
    def save(p, slug, content, what):
        os.makedirs(bdir, exist_ok=True)
        open(os.path.join(bdir, f"{slug}-{time.strftime('%Y%m%d-%H%M%S')}.html"), "w", encoding="utf-8").write((p.get("content") or {}).get("raw") or "")
        publish_wp.call(site, f"posts/{p['id']}", au, "POST", {"content": content}); log(f"{what}: {p['link']}")
    found = find(blog["slug"])
    if not found: sys.exit(f"記事が見つかりません: {site}/{blog['slug']}/")
    post = found[0]; raw = (post.get("content") or {}).get("raw") or ""
    if rewrite:
        content = publish_wp.fill_youtube(build(spec, image_url=lambda p: publish_wp.upload_media(p, site=site, au=au)), yt)
        save_html(spec, content)
        if content.strip() == raw.strip(): log(f"本文は同じです（変えていません）: {post['link']}")
        else: save(post, blog["slug"], content, "本文を書きかえました" + ("（動画つき）" if yt else "（動画はまだ。URL を入れてもう一度押すと入ります）"))
    elif vid and vid in raw: log(f"この記事にはもう動画が入っています（本文は変えていません）: {post['link']}")
    elif vid: save(post, blog["slug"], _p("この記事の内容は、動画でも解説しています。") + "\n\n" + publish_wp.youtube_embed(yt) + "\n\n" + raw, "記事の先頭に動画を入れました（本文はそのまま）")
    for x in blog.get("also") or []:
        slug, notice = (x.get("slug"), x.get("notice")) if isinstance(x, dict) else (x, None)
        f2 = find(slug)
        if not f2: log(f"※ 記事が見つかりません（飛ばします）: {site}/{slug}/"); continue
        p2 = f2[0]; r2 = (p2.get("content") or {}).get("raw") or ""; head = []; mark = f"<!-- seido-note:notice:{spec['name']} -->"
        if vid and vid not in r2: head += [_p("この記事の内容は、動画でも解説しています。"), publish_wp.youtube_embed(yt)]
        if notice and mark not in r2: head.append(mark + "\n" + _p(notice))
        if head: save(p2, slug, "\n\n".join(head) + "\n\n" + r2, "記事の先頭に" + ("動画" if vid and vid not in r2 else "") + ("お知らせ" if notice and mark not in r2 else "") + "を入れました（本文はそのまま）")
        else: log(f"この記事はもう対応ずみです（変えていません）: {p2['link']}")
    sp = json.load(open(spec_path, encoding="utf-8")); sp.setdefault("blog", {}).update({"url": post["link"]})
    order = ["topic", "script", "draft", "voiced", "uploaded", "blogged"]
    if post.get("status") == "publish" and order.index(sp.get("status", "script")) < order.index("blogged"): sp["status"] = "blogged"
    with open(spec_path + ".tmp", "w", encoding="utf-8") as f: json.dump(sp, f, ensure_ascii=False, indent=1)
    os.replace(spec_path + ".tmp", spec_path)
    reg = registry.load(); registry.upsert(reg, sp["name"], blog_url=post["link"]); registry.save(reg)
    return post["link"]

def publish(spec_path, draft=False, log=print):
    import publish_wp, registry
    spec = json.load(open(spec_path, encoding="utf-8"))
    blog = spec.setdefault("blog", {})
    if blog.get("embed_only") or blog.get("rewrite"): return update_existing(spec, spec_path, log)
    if not blog.get("slug"): blog["slug"] = spec["name"].lower().replace("_", "-")
    if not blog.get("title"): blog["title"] = (spec.get("youtube") or {}).get("title") or spec.get("label", "")
    skey = blog.get("site") or "takken"; site = publish_wp.site_url(skey)          # blog.site = "seido" → seido-note.com
    au = publish_wp.auth(skey)
    content = build(spec, image_url=lambda p: publish_wp.upload_media(p, site=site, au=au))
    save_html(spec, content)
    yt = youtube_url(spec)
    if not yt: log("※ YouTube URL 이 아직 없어 영상 임베드 없이 발행합니다 (URL 을 넣고 다시 누르면 임베드됩니다)")
    fid = publish_wp.featured_image(yt, [spec.get("label", "")[:12]], blog["slug"], au=au, site=site)    # 動画のサムネイルをアイキャッチに
    cat = blog.get("category") or ((("年金・保険" if "年金" in blog["title"] else "給付金・手当")) if skey == "seido" else None)   # blog.category = カテゴリー名（サイトにあるものだけ使う）
    cats = publish_wp.category_ids(cat, site=site, au=au) if cat else None
    link, action, status, slug = publish_wp.publish(content, blog["title"], blog["slug"], blog.get("excerpt", ""), yt, draft, site=site, au=au, featured=fid, categories=cats)
    log(f"블로그 {action} 완료 ({status}): {link}")
    sp = json.load(open(spec_path, encoding="utf-8"))          # 発行中に編集されていてもよいように読み直す
    sp.setdefault("blog", {}).update({"slug": slug or blog["slug"], "title": blog["title"], "url": link})
    order = ["topic", "script", "draft", "voiced", "uploaded", "blogged"]
    if status == "publish" and order.index(sp.get("status", "script")) < order.index("blogged"): sp["status"] = "blogged"
    with open(spec_path + ".tmp", "w", encoding="utf-8") as f: json.dump(sp, f, ensure_ascii=False, indent=1)
    os.replace(spec_path + ".tmp", spec_path)
    reg = registry.load(); registry.upsert(reg, sp["name"], blog_url=link); registry.save(reg)
    return link

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("--publish", action="store_true"); ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    if a.publish:
        import publish_wp
        try: publish(a.spec, a.draft, log=lambda m: print(m, flush=True))
        except publish_wp.WPError as e: sys.exit(str(e))
    else:
        sp = json.load(open(a.spec, encoding="utf-8")); print("保存:", save_html(sp, build(sp)))
