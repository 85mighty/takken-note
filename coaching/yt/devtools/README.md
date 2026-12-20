# devtools — 로컬(클라우드 세션)에서 VPS 없이 확인하는 도구

준비 (한 번): `python3 -m venv /tmp/venv && /tmp/venv/bin/pip install weasyprint==70.0 pillow flask` (pango·ffmpeg·pdftoppm 은 세션에 이미 있음)

- `pv.py <spec이름>` — 모든 슬라이드를 그려 scale 을 출력 (표 슬라이드는 0.8 이상), `$PV_OUT/pv_<이름>.png` 에 한 장으로 모음
- `anim_long_test.py <spec이름> <슬라이드번호>` — 롱폼 1장을 실제로 만든다. TTS 대신 무음 + 글자 수 비례 시각. 결과 `$YT_OUT/<outdir>/<이름>_s<번호>.mp4`
- `anim_test.py <숏폼 spec이름>` — 애니메이션 숏폼을 만든다 (같은 가짜 TTS)

예: `cd coaching/yt && YT_OUT=/tmp/out /tmp/venv/bin/python devtools/anim_long_test.py KANGO_001_shigeki 4`
