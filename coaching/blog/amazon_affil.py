#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Amazon JP 어필리에이트 링크/상품박스 빌더 (seido-note.com 등 WP 공용)

- Associates tag: cch137907-22 (링크에 공개적으로 들어가는 값, 비밀 아님)
- 상품 검색 링크 방식: 특정 ASIN 재고/절판 리스크 없이, 클릭 후 24시간 내
  장바구니 담긴 모든 적격 구매에 커미션이 적용되는 Amazon 기본 규칙을 이용.
- dp 링크(특정 상품)도 asin= 으로 지원.
- 규약: 박스마다 아소시에이트 고지문 포함, rel="nofollow sponsored noopener".
"""
from urllib.parse import quote

TAG = "cch137907-22"

def search_url(keywords: str, tag: str = TAG) -> str:
    """아마존JP 검색결과 어필리에이트 링크"""
    return f"https://www.amazon.co.jp/s?k={quote(keywords)}&tag={tag}"

def dp_url(asin: str, tag: str = TAG) -> str:
    """특정 상품(ASIN) 어필리에이트 링크"""
    return f"https://www.amazon.co.jp/dp/{asin}?tag={tag}"

def item_link(label: str, url: str) -> str:
    return (
        "<li style='margin:0 0 8px;list-style:none;'>"
        f"<a href='{url}' target='_blank' rel='nofollow sponsored noopener' "
        "style='display:inline-block;background:#ff9900;color:#111;font-weight:700;"
        "padding:9px 16px;border-radius:999px;text-decoration:none;font-size:0.92em;"
        "box-shadow:0 1px 3px rgba(0,0,0,.15);'>"
        f"{label} →</a></li>"
    )

def product_box(heading: str, items, note: str = "", site_name: str = "制度ノート") -> str:
    """
    seido 하우스 스타일 아마존 상품 박스.
    items: [(label, url), ...]  (url은 search_url()/dp_url() 산출물)
    note: 박스 안 보조 설명 한 줄(선택)
    """
    lis = "".join(item_link(l, u) for l, u in items)
    note_html = (
        f"<p style='font-size:0.88em;color:#555;margin:0 0 10px;'>{note}</p>" if note else ""
    )
    return (
        "<div class='sn-amzn-box' style='border:1px solid #f0d9a8;border-radius:12px;"
        "padding:16px 18px;margin:1.8em 0;background:#fffaf0;'>"
        f"<p style='font-weight:800;margin:0 0 8px;font-size:1.02em;'>🛒 {heading}</p>"
        f"{note_html}"
        f"<ul style='margin:0;padding:0;'>{lis}</ul>"
        "<p style='font-size:0.78em;color:#999;margin:10px 0 0;'>"
        f"※Amazonのアソシエイトとして、{site_name}は適格販売により収入を得ています。</p>"
        "</div>"
    )

def product_card(title: str, img: str, url: str, button_label: str = "Amazonで見る") -> str:
    """상품 이미지+제목+큰 버튼 카드 (v2.1). 버튼은 카드 가로 전체(flex 줄바꿈).
    class sn-buy: 사이트 CSS에 샤인 애니메이션이 있으면 빛 효과(없어도 일반 버튼으로 동작)."""
    return (
        "<div style='display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start;background:#fff;"
        "border:1px solid #eee;border-radius:10px;padding:14px;margin:0 0 12px;'>"
        f"<a href='{url}' target='_blank' rel='nofollow sponsored noopener' "
        "style='flex:0 0 96px;display:block;'>"
        f"<img src='{img}' alt='{title}' loading='lazy' "
        "style='width:96px;height:auto;border-radius:6px;display:block;'></a>"
        "<div style='flex:1;min-width:0;'>"
        f"<p style='font-weight:700;font-size:0.92em;margin:0;line-height:1.55;'>{title}</p>"
        "</div>"
        "<div style='flex:1 1 100%;'>"  # wpautop이 <a>를 <p>로 감싸는 것 방지용 블록 래퍼
        f"<a href='{url}' target='_blank' rel='nofollow sponsored noopener' class='sn-buy' "
        "style='display:block;background:#ff9900;color:#111;font-weight:800;"
        "padding:14px 12px;border-radius:10px;text-decoration:none;font-size:1em;"
        "text-align:center;box-shadow:0 2px 5px rgba(0,0,0,.18);'>"
        f"🛒 {button_label} →</a></div>"
        "</div>"
    )

def outline_link(label: str, url: str) -> str:
    """보조 검색 링크(아웃라인 버튼, v2)"""
    return (
        "<p style='margin:0 0 4px;'>"
        f"<a href='{url}' target='_blank' rel='nofollow sponsored noopener' "
        "style='display:block;border:2px solid #ff9900;color:#b26a00;font-weight:700;"
        "padding:11px 12px;border-radius:10px;text-decoration:none;font-size:0.95em;"
        f"text-align:center;background:#fff;'>{label} →</a></p>"
    )

def product_box_v2(heading: str, cards_html: str, extra_html: str = "",
                   note: str = "", site_name: str = "制度ノート") -> str:
    """이미지 카드형 아마존 박스 (v2). cards_html = product_card()들, extra_html = outline_link() 등."""
    note_html = (
        f"<p style='font-size:0.88em;color:#555;margin:0 0 10px;'>{note}</p>" if note else ""
    )
    return (
        "<div class='sn-amzn-box' style='border:1px solid #f0d9a8;border-radius:12px;"
        "padding:16px 18px;margin:1.8em 0;background:#fffaf0;'>"
        f"<p style='font-weight:800;margin:0 0 8px;font-size:1.02em;'>🛒 {heading}</p>"
        f"{note_html}{cards_html}{extra_html}"
        "<p style='font-size:0.78em;color:#999;margin:10px 0 0;'>"
        f"※Amazonのアソシエイトとして、{site_name}は適格販売により収入を得ています。"
        "商品の価格・在庫は商品ページでご確認ください。</p>"
        "</div>"
    )

DISCLOSURE = "Amazonのアソシエイトとして、制度ノートは適格販売により収入を得ています。"
