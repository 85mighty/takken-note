# 第二種電気工事士 アニメ解説シリーズ（月・水・金）

> **2026-12-07 최우선 규칙**: 먼저 `docs/COUNTDOWN_SERIES.md` 와 `docs/exam_calendar.json` 을 읽는다. 오늘이 어떤 시험의 카운트다운 날(3주 전·1주 전·3일 전·전날·시험 직후·발표일)의 하루 전〜당일이면, 이 시리즈의 주제보다 그 편을 먼저 만든다 (구독은 시험 전 영상에서 는다: 1,000회당 약 7명 vs 예상 영상 1.3명).

2026-12-05 사용자 결정: 「간호 시리즈를 멈추고 電気工事士로 바꿔줘」.
근거: 채널 시청자 = 40〜60대 남성. 電工二種 쇼츠(合図のあとに触ると失格)는 2시간에 980회, 간호 영상은 하루 13〜31회.
- 이 시리즈: 월·수·금 — 주제 목록 `docs/denko_topics.json` (`no` 순서. phase = ginou(12/13까지) → after → gakka(令和9年度 上期 학과))
- 중장년 자격·제도: 화·목·토·일 — `docs/CHUKO_SERIES.md`
- 간호(`docs/KANGO_SERIES.md`)는 멈춤. 이미 만든 영상과 `kango_topics.json` 은 그대로 둔다.

## 매번 하는 일 (예약된 작업이 이 문서를 읽고 실행)
1. `git pull --rebase` → `denko_topics.json` 에서 `status` 가 `todo` 인 가장 작은 `no`. `note` 에 날짜가 있으면 그 날짜에 맞춘다. 시험 직후(12/13 밤 공표)·결과 발표(1/15) 같은 날짜가 있는 주제는 그날의 공식 발표를 확인한 뒤에 만든다.
2. **사실 확인.** 숫자·시각·규칙은 電気技術者試験センター(shiken.or.jp)의 受験案内・「欠陥の判断基準」・「技能試験の概要と注意すべきポイント」・候補問題 PDF, 그리고 법령(e-Gov: 電気工事士法・電気設備技術基準の解釈)에서. PDF 는 WebFetch 가 저장한 파일을 `pdftotext -layout` 로 읽는다. 확인 못 한 것은 말하지 않는다. 출처 URL 을 notes 에.
   - 후보 문제의 「정답 배선도」를 단정해서 그리지 않는다 (施工条件은 당일 문제지에서 정해진다). 일반적인 회로로 「그리는 순서」「원리」를 보여 준다.
   - 계산 문제의 예제는 오리지널로 (과거 문제를 그대로 싣지 않는다).
3. 롱폼 `specs/DENKO2_<NNN>_<slug>.json` (10〜14장, 애니메이션 1〜2장, AI 사진 2장(40〜50대 남성·作業着), 표 슬라이드에 illust, 마지막에 오리지널 確認問題 3문) + 숏폼 `specs/SHORT_DENKO2_<NNN>.json` (애니메이션 우선. `short_target` = 롱폼). `short_tags`: `#第二種電気工事士 #電気工事士`, `short_badge`: `電工二種`, `blog.site` 는 넣지 않는다(takken.ekunblog.com).
4. 애니메이션: 있는 장면(`flow`, `assyaku`)으로 되면 그것을 쓴다. `anim` 칸에 「新しい場面」이라고 적힌 주제는 `anim/<이름>.py` 를 새로 만든다 (`anim/assyaku.py` 를 본뜬다: `plan(data)` → 단계, `Scene.draw(t, step, tr)`, `anim/__init__.py` 의 `SCENES` 에 추가, 글씨 40px 이상, 縦·横 둘 다). 문제와 답을 따로 단계로 나누면 목소리와 그림이 맞는다.
5. 로컬 확인 (devtools/README.md): `pv.py` 표 scale ≥ 0.8, 애니메이션은 장면의 프레임을 몇 장 그려 눈으로 확인 + `anim_test.py` 로 숏폼 1번.
6. jobs: `jobs/<YYYYMMDD>k_DENKO2_<NNN>.json` `{"steps": ["illust", "build"]}` + `jobs/<YYYYMMDD>l_SHORT_DENKO2_<NNN>.json` `{"steps": ["short:1"]}` → `denko_topics.json` 항목 done → commit(트레일러) → push.
7. 사용자에게 한국어 3〜5줄: 번호·주제, 롱폼/숏폼 제목, 재생목록(`playlists` 의 phase 값), 확인할 점. 업로드·썸네일은 사용자가 직접 한다.

## 읽기 (TTS)
- 「刻印は小／中」「小の刻印／中の刻印」은 `vkit.READ` 가 しょう／ちゅう 로 읽는다. 새로 잘못 읽힐 만한 말(記号・単位)은 READ 에 추가한다.
- `mm` 는 「ミリ」, `Ω` 는 「オーム」, `kW` 는 「キロワット」로 speech 에 직접 쓴다.

## 하지 않는 것
- 업로드 자동화, 썸네일 자동 생성, 키를 저장소에. 과거 문제의 전재. 후보 문제 정답의 단정.
