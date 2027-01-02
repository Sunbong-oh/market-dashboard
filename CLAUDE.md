# Brian's 투자노트 (market-dashboard) — 작업 규칙

GitHub Pages 주식 홈페이지(https://sunbong-oh.github.io/market-dashboard/) 저장소. 사용자는 한국어로 대화한다. 답도 한국어로, 쉬운 말로.
어느 채팅(프로젝트·세션)에서 작업하든 이 파일의 규칙을 따른다.

## 세션 구분 (2026-11-12 시작)
- 대화가 길어져 운영을 주제별 세션으로 나눴다: 오전 데일리 · 실시간 수급체크 · 어닝서프라이즈 · 해외주식 리포트 · 전일 강세종목 · Brian's memo · 재무제표 공부.
- 새 세션은 `docs/sessions/README.md`(시작 문구 표)와 `docs/sessions/공통.md`, 자기 주제 문서(`0N_*.md`)를 읽고 시작한다. 끝낼 때 그 문서의 '지금 상태·할 일'을 최신으로 고친다.

## 반영 방식
- 작업 브랜치에서 커밋 → PR → main 에 merge 하면 site.yml 이 홈페이지를 다시 만든다(몇 분 걸림).
- 리포트·실적 카드·홈페이지 갱신은 사용자 검토 없이 merge 해도 된다고 허락받았다.
- merge 할 때는 방금 만든 PR 번호를 그대로 쓴다(추측 금지). expectedHeadSha 는 40자 전체.
- .gitignore 는 화이트리스트다. 새 최상위 파일·폴더는 `!/이름` 줄을 추가해야 올라간다.
- 커밋 메시지·PR 에 모델 이름을 넣지 않는다.

## 리서치 스타일 = KB 스타일 (매번 묻지 말 것)
- 색: 노랑 #F2A900(포인트), 연노랑 #FBE7B0, 먹색 #3D3A35(본문·표 머리), 바탕 #FAF8F3, 보조 글자 #6B665D, 선 #E6E0D2.
- 글꼴 Noto Sans KR. 지면 위에 노란 띠, 아래에 출처·쪽번호. 표 머리는 먹색 바탕 흰 글자.
- 표지 오른쪽 KEY DATA 패널(먹색), 제목 앞 노란 세로 막대, 요점은 노란 네모 글머리.
- 숫자는 출처와 기준 시각을 함께 적는다. 추정·가정은 "가정"이라고 밝힌다. 매수·매도 권유 문구 없이 고지사항을 붙인다.
- 슬라이드(덱)도 같은 색·글꼴.
- **모바일 확인 필수**(사용자 지시 2027-01-02 '누가 이렇게 대충 만들어'): 리포트·자료를 만들면 휴대폰 폭(390px)으로 캡처해서 직접 보고 넘긴다. 확인할 것:
  · 표가 좁아 글자가 세로로 한 자씩 쪼개지거나, 한 칸만 길어 빈 여백이 크게 남지 않는지 → 휴대폰에서는 표를 카드형(항목 제목+판정, 아래 설명 / 숫자는 2~4칸 작은 격자)으로 바꾼다.
  · 차트 글자가 너무 작아지지 않는지 → 휴대폰용으로 폭 420 정도의 SVG 를 따로 그리고(눈금 줄이고 긴 라벨 빼기) `@media (max-width:640px)` 로 바꿔 보인다.
  · 줄 바꿈: 한글은 `word-break: keep-all` 로 단어 중간에서 끊지 않는다. 가로 스크롤이 없어야 한다(scrollWidth = 390).

## 전일 강세종목 리포트 (/strong/) — 글로벌(미국·한국·중국 등), 제목은 시장 이름 없이 "전일 강세종목"
- 파일: `us_strong/YYYY-MM-DD_TICKER.html` (date = 등록일, KST) + `us_strong/index.json` 에 한 줄 추가.
- index.json 항목: date, ticker, exchange, name, nameEn, sector, price, changePct, priceNote, headline, tags, file,
  market{day(전일 미국장 날짜), nasdaq, sp500, source}.
- index.json 에 `pod`(출근길 음성 브리핑에서 읽을 2~3문장: 강세 이유·핵심 숫자·다음 이벤트)도 넣는다. 소리 내어 읽기 좋게 기호·영문 약어를 풀어 쓰고($→달러, EV/EBITDA→풀이), 위스퍼 넘버는 넣지 않는다(공개 피드).
  briefing.py 가 그날(KST) 게시분을 AI 급등락 다음에 읽는다. pod 가 없으면 headline 첫 문장. 음성은 07:00 무렵 만들어지니 그 전에 merge 해야 들어간다(늦으면 12시 전 `trigger-podcast/` 커밋으로 음성만 다시).
  한국시장 종목(region 에 '한국')의 pod 는 kb-market-report 퇴근길 장마감 브리핑(close_briefing.py)도 읽는다: posted 가 오늘(KST)인 항목을 강세 테마 다음에. 퇴근길 음성은 15:58 무렵 만들어지니 그 전에 merge 해야 들어간다(pod 는 '오늘 ○○퍼센트 올라'처럼 장 마감 시점 말투로).
- HTML 은 기존 리포트(예: `us_strong/2026-10-23_ULTA.html`)의 `<style>` 과 구조를 그대로 쓴다: `section.page` > `.ph`(머리) / `.pb`(본문) / `.pf`(출처·쪽번호),
  표지 `.cover` + `.keydata`, 그림은 인라인 SVG(`.chart`). 휴대폰 폭(390px)에서 가로 스크롤이 생기지 않게 확인.
- 강세종목 리포트는 그날의 '강한 상승'을 보여 준다(사용자 지시 2026-11-06). 표지 제목·가격 상자·주가 강세 요약·headline·priceNote·pod 에 전일 폭락을 쓰지 않고, '투매 뒤 반등·되돌림' 같은 표현도 쓰지 않는다. 상승 폭·거래량·동종주 대비 강도·실적·가이던스·현금흐름 같은 강세 근거를 앞세운다(하락 요인은 뒤쪽 리스크 칸에서만).
- **올리는 조건: 그날 종가 기준 +5% 이상 오른 종목만**(사용자 지시 2026-11-12). 요청받아도 장 마감 종가가 +5% 미만이면 올리지 않고 사용자에게 알린다.
- 장전(프리마켓) 급등 종목을 요청받으면 미리 분석해 두고, 미국장 마감(한국시간 새벽) 뒤 종가로 고쳐서 등록일 = 다음 날(KST)로 올린다. 장전에 홈페이지에 먼저 올리지 않는다.
- 주가는 Yahoo Finance 일봉 종가, 재무는 SEC 공시(10-K·10-Q·8-K). 리포트 작성 뒤 주가가 크게 움직였으면 표지에 "작성 후 추가" 상자로 적는다.
- 홈 칸(내리는 시각, 사용자 지시 2026-11-11): 한국도 아시아 시장이다.
  · 아시아(한국·일본·중국·홍콩): 전날 장이 끝난 뒤 올린 리포트는 **다음 평일 오전 09:00(KST)** 에 홈에서 내린다(일본·중국·홍콩은 등록일 09:00).
  · 한국 강세 종목은 장중에 요청받아도 분석만 해 두고, **15:30(장 마감) 이후에** 올린다(사용자 지시 2026-11-11). 그래서 posted 는 항상 15:30 이후이고 다음 평일 09:00에 내려간다.
  · 미국 종목: 등록일 17:00 뒤 해외주식 리포트 아래로 내리고 등록일 22:30(KST)이 지나면 홈에서 뺀다(새 리포트가 없으면 칸이 빈다).
  · 주말 규칙(사용자 지시 2026-12-25, 보완 2026-12-26): 금·토·일에 내릴 것과 월요일 09:00에 내릴 것은 월요일 08:00(KST)에 내린다. 금요일 전일 강세종목이 주말 내내 보이고 월요일 08:00에 내려간다. 월~목 내리는 시각은 그대로. 단 주말 연장은 시장별 가장 최근 기준일(`market.day`, 없으면 등록일) 항목에만 한다. 같은 시장에 더 최신 기준일 항목이 있으면 옛 항목은 원래 시각에 내린다. 한국 제외 아시아는 기준일이 금요일보다 앞이면 연장하지 않는다(금요일에 그 시장이 다시 열려 목요일분이 낡음. 예: 중국 목요일 종가 기준 금요일 등록분은 금요일 09:00에 내리고 금요일 종가 기준 토요일 등록분이 주말에 남음). 한국 목요일분은 금요일 휴장이면 가장 최근 기준일이라 주말 내내 남는다. 명시한 `until`이 있으면 그게 우선. 코드 `_weekend_gone`·`strong_gone`.
  · 보는 사람 브라우저 시각 기준이고 /strong/ 목록엔 남는다. 한국 종목 항목엔 `posted`(올린 시각 KST "YYYY-MM-DD HH:MM")를 꼭 넣는다(없으면 등록일 다음 평일 09:00). 코드 `kr_until`·`strong_gone`.
- 홈 카드 차트(사용자 지시 2026-12-31): 리포트 버튼과 설명 사이에 최근 3개월 일봉·거래량·20일선·60일선을 자동으로 넣는다(`strong_chart.py`, 사이트 만들 때 Yahoo 일봉 → 한국은 네이버 예비). 리포트 올릴 때 따로 할 일은 없지만 `market.day` 와 `price`(그날 종가)가 정확해야 나온다: 기준일 종가가 카드 가격과 2% 넘게 다르면 차트를 뺀다. 홈에만 넣고 /strong/ 목록에는 없다.
- 확인: `python -c "import build_site as b; b.build_strong()"` 가 오류 없이 도는지.

## 차트탐색 (/chart/) — 8일선이 60일선 돌파·정배열로 가는 종목 (사용자 지시 2026-12-21)
- **2026-12-22 사용자 지시로 메뉴에서 뺐다**(주도주 판단은 /leader/ 의 PDF 기준만). 페이지(/chart/)와 chart-scan.yml 은 남아 있다.
- 메뉴 '차트탐색'. 평일 16:20(예비 18:20) KST `chart-scan.yml` → `chart_scan.py` 가 코스피·코스닥 시총 500억↑(ETF·ETN·우선주·스팩 제외, kb flow-live map.json) 네이버 일봉으로 계산 → chart-scan 브랜치 `scan.json`(날짜별 기록 40일) → site.yml 이 `_chart/` 로 받아 `chart_page.py` 가 그린다.
- 조건: 최근 5거래일 안 8일선이 60일선 상향 돌파 + 오늘 8일선>60일선·종가>60일선·8일선 3일 전보다 위. 단계 완성(종가>8>20>60>120)/진행(8>20>60)/초기. 기준값은 chart_scan.py 상수만 고친다.
- 프로젝트 규칙대로 4개 분기 연속 영업적자(study-fin q/)·PBR 25배↑(study-fin fin/ px, KB)는 빼고 '뺀 종목'에 따로 보인다.
- 수동 실행: Actions 에서 chart-scan 실행. 시험: `CHART_SCAN_FILE=<scan.json> python -c "import build_site as b, chart_page; from pathlib import Path; chart_page.build(Path('_site'), b.page)"`

## 주도주 (/leader/) — 주도주 사이클 후보·관심 종목 손절 단계 (사용자 지시 2026-12-22)
- 판정은 첨부 PDF(한규범 「주도주 사이클로 읽는 2027년 투자전략」) 기준만: 후보 = 주봉 정배열 + 내년 실적 델타 플러스 + 업종 또는 네이버 테마 Top 10(정배열 후 1년 안 전부, 최근 4주 새 정배열은 🆕), 탈락 = 델타 음전환·정배열 2년 → 4-13주 DC 경고 → 4-26주 DC 확정. 8일선·60일선 돌파, 4주선 이탈 같은 다른 규칙은 넣지 않는다(사용자 지시 2026-12-22).
- 메뉴 '주도주'. 계산은 **kb-market-report** 저장소 `leader_screen.py`(leader-screen.yml, 평일 16:20 KST, 텔레그램은 금요일만)가 하고 그 저장소 leader-live 브랜치 `latest.json` 에 덮어쓴다.
- `leader_page.py` 는 껍데기만 만들고 보는 사람 브라우저가 raw 주소로 latest.json 을 바로 읽는다 → 홈페이지를 다시 만들지 않아도 매일 최신. 판정 규칙·숫자를 바꾸려면 kb-market-report 쪽을 고친다.
- 관심 종목 기본값 = kb-market-report `leader_watch.json`(텔레그램과 같은 목록). 페이지에서 더하고 뺀 종목은 그 브라우저 localStorage(`leaderWatch`)에만 저장된다.
- 관심 종목 카드에 시장 대비 상대강도(4·13주 종목 수익률 − 코스피/코스닥 수익률, %p)를 참고 정보로 보여 주고 그 순서로 정렬할 수 있다. 판정에는 쓰지 않는다 (사용자 요청 2026-12-23: 관심 종목은 시장 대비 강하게 올라오는 종목).
- 차트 원: 골든크로스(4주선이 13·26주선 상향 돌파) = 노란 원, 데드크로스(하향 돌파, 탈락 신호) = 빨간 원 (사용자 지시 2026-12-22).
- 시험: `python -c "import build_site as b, leader_page; from pathlib import Path; leader_page.build(Path('_site'), b.page)"`

## Brian's memo (/memo/) — 생각거리
- 종목 리포트가 아닌 시장 점검·생각거리 글. 파일: `memo/<YYYY-MM-DD>_<짧은영문>.html`(+ 내려받을 .ppt·.pdf) + `memo/index.json` 에 한 줄.
- index.json 항목: date, title, sub, headline, tags, file, downloads[[버튼 이름, 파일]]. 코드는 build_site.py `build_memo()`.
- site.yml 자동 실행 경로에 memo/ 가 없으므로, 메모만 바꾼 커밋은 `trigger-site/` 에 파일 하나를 같이 넣어 홈페이지를 다시 만든다.
- 생각정리 팟캐스트: memo/ 가 main 에 올라오면 memo-podcast.yml 이 `memo_pod.py` 로 글마다 음성을 만들어 memo-podcast 브랜치 피드에 올린다(출근길 피드와 별도, 구독 https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/memo-podcast/feed.xml). 표·그림 제목·출처 줄은 읽지 않는다.
  · **한 회차(MP3) 크기는 9MB 이하**: GitHub raw 가 10MiB(10,485,760바이트) 넘는 파일을 `audio/mpeg` 가 아닌 `application/octet-stream` 으로 내려 줘 팟캐스트 앱이 그 회차를 못 받는다(2026-11-22 13.4MB 회차가 앱에 안 보임). 그래서 `memo_pod.py` 가 긴 메모를 문단 사이에서 '(1/2부)' '(2/2부)' 회차로 나눠 만든다(약 7.5MB 넘으면 새 회차, 한 회차 최대 9MB≈25분). 글이 그대로라도 9MB 넘는 옛 회차는 다시 만든다. 작업 제한 시간 90분(음성 만들기가 메모 길이만큼 걸림: 48분 원고 ≈ 23분).
- 첫 글: 2026-10-27 "한국만 약한가, 메모리가 약한가"(빌더 /mnt/project-files/kr-weak/, make.sh).

## 오전 데일리 '간밤 미국증시, 왜 올랐나/내렸나'(#why) 칸 (사용자 지시 2026-12-14)
- 데일리 HTML(`archive/daily/<날짜>/index.html`)에 이 칸을 넣을 때는 `<section class="fg" data-hl="짧은 헤드라인" id="why">` 로 쓴다.
- `data-hl` = 이 요약의 핵심 재료 2가지로 만든 20~30자 헤드라인(예: "국제유가 급락과 AI칩 반등으로 나스닥 상승", 내린 날은 "…로 나스닥 하락"). 뉴스 기사 제목 대신 이 문구가 위 헤드라인 카드에 쓰인다. 자세한 내용은 `docs/sessions/01_오전데일리.md`.

## 주요 지표 '야간선물' 카드 (사용자 지시 2026-12-31, 일라이릴리 자리)
- 자료: kb-market-report `kis_night.py`(kis-night.yml, 야간장 18:00~06:00 1분마다, 한국투자증권 오픈API, 그 저장소 Secret `KIS`) → 그 저장소 night-live 브랜치 `night.json`. 읽는 코드 dashboard.py `fetch_night_page()`(예비 차트로그, 2026-12-22 밤부터 자동 접속이 끊김)·us_live.py `night_quote()`.
- 전일 대비는 직전 정규장(주간) 종가 기준. 시세가 멈추면 값 대신 '야간 시세 수신 지연'.

## 출근길 브리핑 검증 (2026-12-17)
- `briefing_check.py` 가 음성 전에 시세와 반대 방향 문장을 빼고, 화~토 06:31 검증 루틴이 `briefing_fix/<날짜>.json` 으로 더 뺀 뒤 음성을 다시 만든다. 기록은 /podcast/checks/(텔레그램 없음). 자세한 내용 `docs/sessions/01_오전데일리.md`.

## 홈 맨 위 고정 그림 (기간 한정, 사용자 지시 2026-12-31)
- "이 차트 홈페이지 상단에 걸어줘"라고 하면 build_site.py `HOME_PINS` 에 한 줄 추가하고 JPG 를 `assets/pin/` 에 넣는다(PC 가로 1200px·휴대폰 세로 480px, 각 2배). `until`(KST)이 되면 보는 사람 브라우저가 내린다.
- "주말 동안"은 월요일 08:00(KST)까지. 첫 항목: 디램 현물가 하락 추세(2027-01-04 08:00 내림).

## 홈 광고 (PC 왼쪽 날개 · 휴대폰 상단 띠)
- 지금: 제이풀 2호점(제주 어린이 전문 수영장) → 네이버 플레이스 https://m.place.naver.com/place/1196127004/home. 2026-11-03 제주 만보농장에서 교체.
- 코드: build_site.py `AD_URL`·`AD_KEY`·`AD_NAME`·`AD_SUB`·`AD_IMG` 와 `ad_home()`(PC)·`ad_strip()`(휴대폰). 이미지는 `assets/ad-<키>.webp`(300×427 비율 세로, 2배 600×854).
- 업체를 바꿀 때: 위 값들 + 이미지 교체, 방문자 현황 PAGES 의 광고 칸(`k:'ad-<키>'`, 클릭 수 c-ad-<키>)도 같은 키로. 옛 이미지는 지운다.
- 광고 일만 할 때는 이 세션 말고 새 세션에서 하면 토큰이 적게 든다.

## 금리·유가 시나리오 (/rates/) — 2026-12-02 다른 계정 Vercel 에서 이어받음
- 옛 주소 my-practice-brian.vercel.app(다른 계정). 이제 이 저장소 `rates/` 에서 관리, 메뉴 '금리·유가 시나리오'.
- `rates/index.html`(단일 HTML) ← `rates/work/b/tpl.html` → `build2.py` → `mkstandalone.py`. 데이터 갱신·회귀는 `rates/README.md`. FRED 키는 환경변수 `fred_api_key` 로만.
- 코드 build_site.py `build_rates()`(메뉴만 붙여 복사).
- 자동 갱신(2026-12-02): `rates-update.yml` 평일 07:40·16:10 → `rates/work/update.py`(FRED 키 없는 CSV·네이버) → rates-data 브랜치 → site.yml 이 `_rates/` 로 받아 씀. 숫자·차트·회귀·다음 FOMC 금리 확률(연방기금 선물 ZQ 야후 종가로 FedWatch 방식 계산 — CME 사이트는 수집 금지, `FOMC_DAYS` 2027-11 까지)만 자동, 해설 글은 수동('해설 2026.11.13' 표시). 결과·오류는 rates-data 의 state.json.
- 홈 'FOMC 금리 확률' 칸(2026-12-07 사용자 지시): 결정일 10일 전 00:00(KST)부터 결정일 23:59(미국 동부)까지만 보인다. build_site.py `fomc_home()`·`FOMC_JS`(`FOMC_HOME_DAYS`), 자료는 rates-data 의 fw.json. 누르면 /rates/#overview.

## 저점신호 (/bottom/) — 폭락장 지수 저점 점검 (2026-11-22 시작)
- 홈 칸 '📉 저점신호기'(풋콜 5일 평균 0.9 이상일 때만 보임, `HOME_PC_MIN`) + `/bottom/` 페이지, 메뉴 '저점신호기'. 자세한 내용·지금 상태는 `docs/sessions/08_저점신호.md`.
- 코드 `bottom_page.py`(페이지·홈 줄) + `bottom_signals.py`(계산, `.claude/skills/market-bottom-signals/scripts/` 와 같은 파일, 고치면 함께). 사이트 만들 때마다 다시 계산.
- 판정: 투매형(풋콜 5일 1.0↑ 뒤 VIX 15% 꺾임) · 다이버전스형(전저점 이탈 + VIX·풋콜 고점 하락) · 자금시장 필터(금융CP−T-bill 1.0%p↑면 불신) · 국내 보조(외국인 코스피200 풋옵션 하루 200억↑ 순매도). · 국내 거부(외국인 옵션 하방(콜 매도+풋 매수)이 50억↑이고 상방의 2배↑이면 바닥 신호 무효, 사용자 경험칙 2026-11-23).
- 저점 근접: 코스피 PBR 0.8배 이하(사용자 지시 2026-11-23). 시가총액 ÷ DART 자본총계 × 보정계수(`PBR_CAL`, KRX 공표값에 맞춤)로 직접 계산.
- 표현은 '바닥 가능성'(사용자 지시 2026-11-22). 매수·매도 권유 문구 없이 고지사항.

## 위험신호 (/risk/) — 반도체 소부장 나 홀로 급등 경보 (2026-11-07 시작)
- **숨김 중**(2026-11-07 사용자 '보완해야 돼'): risk_page.py `PUBLIC=False`, 메뉴에서 뺌. 홈페이지에 다시 올리는 건 사용자가 말할 때만.
- 계기: 2026-10 소부장이 신고가 무더기로 +35% 오르는데 하이닉스·삼성은 이미 빠지던 중 → 이슈 없이 10/14·10/15 되밀림. 보고도 대응 못 함.
- 코드 `risk_page.py`(사이트 만들 때마다 다시 계산). 일봉: 최근 400거래일은 KB증권 Open API IVS11560(수정주가, site.yml 사이트 생성 단계에 KB 키), 그 이전(2015~)은 네이버 fchart. KB 실패 시 네이버만. 연결 결과는 사이트 risk/state.json 의 src, 홈 맨 위 한 줄 `risk_page.home()`, 결과 `_site/risk/state.json`.
- 조건 4개 모두 = 켜짐(그 뒤 20거래일 '켜짐 유지'), 3개 = 주의: ① 소부장(동일가중) 30일 저점 대비 +15%↑ ② 최근 11일 중 3개월 신고가 종목 20%↑
  ③ 대장(하이닉스·삼성) 20일 고점 대비 -5%↓ ④ 소부장은 20일 고점 -5% 이내. 소부장 명단 = map.json '반도체와반도체장비' - 삼성전자·SK하이닉스·SK스퀘어·우선주.
- 검증(2015-11~2026-11): 13번 켜짐, 한 달 안 소부장 -10%↑ 5번(38%, 아무 날 17%). 2026-06-12(-30%)·10-07(-36%). '예측'이 아닌 '대응 스위치'로 쓴다.
- 실적 둔화 경보(같은 페이지, `earnings()`): 사용자 목표 '하이닉스를 2026년 6월에 팔았어야 하는 규칙'. 대장 2 + 소부장.
  둔화 구간 = 폭증(직전 분기 QoQ +15%↑ 또는 YoY +50%↑)인데 다음 분기 예상 QoQ 가 직전보다 5%p↑ 낮음, 직전 발표일(잠정실적 공시일, 없으면 보고서 기한)부터.
  매도 신호(🔴) = 둔화 구간에서 60거래일 +100%↑ 종목이 하루 -10%↓ 첫날(`RUN60`·`DROP1`). 🟠 = 둔화 구간 + 60일 +100%↑(급락 대기). 하이닉스 2026-06-23 신호.
  실제 = study-fin q/<코드>.json + kb earnings-live kr_prelim, 예상 = 네이버 분기 컨센서스(없고 4분기면 연간 - 1~3분기). 🔴·🟠 대장은 홈 신호등 줄에도.
  검증 `risk_earn_bt.py`(risk-bt.yml → risk-bt 브랜치 result.json, DART): 반도체 둔화 구간 n=10 60일 코스피 대비 중앙 -11.6%(70% 하락) vs 가속 구간 n=6 +29.4%.
  실제 매출로 구간을 정한 완벽한 예상 가정·표본 적음. 'QoQ 둔화 + 발표 5일 전 매도'만으로는 효과 없었음(전체 -1.8% = 모든 분기와 같음).
- 차트 클라이맥스 경보(같은 페이지, `climax()`, 실적 경보 위): 사용자 '하이닉스는 재무제표보다 클라이맥스 차트였어'. 대장 2 + 소부장.
  🟠 = 전날 종가가 200일선 +200%↑ & 60일 +50%↑, 🔴 = 그 뒤 10거래일 안 하루 -10%↓ 첫날(20거래일 표시), 🟡 = 200일선 +100%↑. 하이닉스 6/22 🟠 → 6/23 🔴.
  검증(상위 약 240종목 2015~2026 네이버): 49건 60일 코스피 대비 중앙 -12.7%(71%), 아무 날 -1.5%. 단 2015~2020은 8건 +5.7%로 안 맞음(2021~ 41건 -14.0%).
  +100% 과열에선 실적 가속이면 눌림(+23.8%, 23건) → 그래서 매도 신호는 +200%에서만. 🔴·🟠면 홈 신호등 줄에도.
- 켜지면 할 일은 `ACTIONS`(사용자가 바꾸면 여기만). 기준값을 바꾸면 페이지의 과거 성적도 같이 바뀐다. 텔레그램 알림은 보내지 않는다(규칙상 실적 카드·시간외만).

## 회사 PC 실행기 (KB증권 Open API) — 2026-11-11 시작
- 이유: KB증권이 해외 IP 접속을 막아 GitHub 해외(미국) 서버에서 KB 접속이 시간 초과로 끊긴다(11/9~). 회사 PC(한국 IP)에서는 된다(kb-market-report `kb-pc-probe.yml` 수동 실행으로 확인).
- PC: 컴퓨터 이름 `KVID-101007`(윈도 계정 se10025). **평일 08:10에 켜지고 17:00에 꺼진다**(사용자 말). Python 3.14·Git 설치됨. `gh` 는 `C:\Program Files\GitHub CLI` 에 있지만 PC 경로(PATH)에 없어서 작업 파일에서 `GITHUB_PATH` 에 더한다.
- GitHub 실행기(self-hosted runner): kb-market-report 저장소에 등록, 이름 `KVID-101007`, 라벨 `self-hosted, windows`, 폴더 `C:\Users\se10025\actions-runner`.
  · 윈도 서비스로는 안 켜진다(회사 PC 권한) → 서비스는 Disabled, `run.cmd` 를 창으로 켠다. 로그인할 때 자동으로 뜨게 `start_runner.bat`(actions-runner 폴더) 을 시작 프로그램 폴더(`shell:startup`)에 넣어 두었다. 같은 실행기를 두 군데서 켜면 `session already exists` 오류.
  · 실행기는 한 번에 작업 하나만 한다. 장중 수급 작업이 08:10~16:05 내내 점유하므로 그 시간에는 다른 KB 작업을 PC에서 못 돌린다.
- PC 실행기로 옮긴 것: **장중 수급 `live-snapshot.yml`**(`runs-on: [self-hosted, windows]`, 단계는 `shell: cmd`). PC가 꺼져 있으면 작업이 대기하고, 그 시간엔 홈페이지 수급이 갱신되지 않는다.
- **장마감 리포트**(`close-report.yml`)는 GitHub 서버에서 그대로 돌되 KB에 직접 접속하지 않는다: 장중 수급 작업이 저장한 flow-live 의 오늘 마지막 기록(15:30 이후)으로 화면 사진 3장·스냅샷을 만든다(`report.py`, 옛 방식은 `--live-server`). 기록이 오늘 것이 아니면 KB 서버 방식으로 돌아간다.
- 아직 GitHub 해외 서버에서 KB를 쓰는 작업(막힐 수 있음): `kb-px.yml`(06:20, 미국 종목 시세), `site.yml`(위험신호 일봉, 안 되면 네이버로 대체), `study-fin.yml`(21:40, 종목 현재가). 이것들은 PC가 꺼져 있는 시간이라, 옮기려면 시각을 PC 시간(예: kb-px 08:20, study-fin 16:30)으로 바꿔야 한다.
- 장중 수급 작업은 KB가 안 될 때 네이버·다음 값으로 대신 채운다(08:00부터, `live_snapshot.py` `fallback_market`). 지금은 PC 실행기에서 도므로 PC가 꺼진 시간은 비어 있다.
- 52주 신고가: 나스닥 스크리너 API 가 GitHub 서버를 403 으로 막는 날이 있어 `newhighs_universe.json`(마지막으로 받은 명단)으로 계산한다. 가끔 회사 PC 에서 `python newhighs.py` 를 돌려 이 파일을 갱신해 커밋한다(월 1회 정도).
- **수집 감시(2026-11-16 시작)**: kb-market-report `live-watchdog.yml`(`live_watchdog.py`)이 평일 08:15~16:10 에 GitHub 서버에서 5분마다 flow-live 가 최신인지 본다. 6분 넘게 갱신이 없으면 ① 수집 작업이 없을 때 다시 띄우고 ② 실행 중인데 10분↑ 값이 없고 12분 넘게 돌았으면 취소 후 다시 띄우고 ③ 대기만 하고 PC 실행기가 안 받으면 알림만 보낸다. 모두 텔레그램으로 알린다(휴장일은 건너뜀). 계기: 11/16 아침 예약·루틴이 안 떠 10:14 까지 수집이 시작 안 됨(PC 는 8시에 켜졌지만 시킬 쪽이 없었음). 수동 시험: Actions 에서 `live-watchdog` 실행(dry=1 이면 띄우기·알림 없이 상태만).
  · 여전히 PC 실행기 ① 창이 켜져 있어야 한다(창을 닫으면 수집이 멈추고 감시는 알림만 한다). 고정 휴장일은 `live_watchdog.py` HOLIDAYS 를 매년 갱신.
- **PC 지킴이(2026-11-18)**: GitHub 예약(5분 감시·07:50 예약)이 장중에 거의 안 돌아(11/16·11/18 아침 수집 지각) PC 에서 직접 감시한다. kb-market-report `pc_live_guard.py` 가 평일 08:10~16:10 에 1분마다 ① 닫힌 실행기 창(actions-runner·2·3)을 run.cmd 로 다시 켜고 ② flow-live 가 5분 넘게 안 갱신되면 수집(live-snapshot)을 다시 띄운다(작업 없음→그냥, 12분↑ 진행 중·8분↑ 대기→`force=true` 로 죽은 작업 취소 후 시작, 7분에 한 번, 휴장일 건너뜀). 기록 `%TEMP%\pc_live_guard.log`.
  · 설치(PC 에서 한 번): `gh auth login`(완료, 토큰 범위 repo·workflow) → 시작 프로그램 폴더(`shell:startup`)에 `start_guard.bat`(= 저장소 `pc_start_live.bat`: PC 가 켜질 때 gh 로 최신 `pc_live_guard.py` 를 받아 1분 뒤 실행). 받는 명령: `"C:\Program Files\GitHub CLI\gh.exe" api repos/Sunbong-oh/kb-market-report/contents/pc_start_live.bat -H "Accept: application/vnd.github.raw" > "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\start_guard.bat"`.
  · 회사 PC 의 curl 은 인증서 해지 확인 오류(CRYPT_E_NO_REVOCATION_CHECK)로 실패한다 → 내려받기는 gh 로 한다. `.bat` 을 메모장으로 만들면 `.txt` 가 붙으니 위 명령으로 만든다.
  · 한계: PC 가 꺼지거나 절전이면 지킴이도 멈춘다(그때는 GitHub 5분 감시가 텔레그램으로 알리지만 예약이 드물게 돈다). 지킴이는 텔레그램을 보내지 않는다.
  · 수집 작업(`live-snapshot.yml`)은 동시 실행이 하나뿐이라, PC 가 꺼지면 '진행 중'으로 남은 죽은 작업(11/17 13:47 작업이 19시간 남음)이 새 작업을 막는다 → `force=true` 로 띄우면 취소하고 시작한다(워크플로 입력 `force`).
  · 홈 장중 수급 배너: 09:00 전에는 '⏳ 개장 전'(KB 가 어제 종가·수급 0 을 내려 줌)으로 표시한다.
- 홈 장중 수급 칸은 휴장일(build_site.py `LIVE_HOME_JS` `HOL`, kb-market-report `live_watchdog.py` HOLIDAYS 와 같은 목록)에 어제 수급 대신 '오늘은 휴장일' 안내와 다음 개장일을 보여 준다(사용자 지시 2026-12-31). 휴장일이 생기면 두 곳을 같이 고친다(2026-12-25·12-31, 2027-01-01 들어 있음).
- 문제가 생기면: GitHub 실행기 화면(Settings → Actions → Runners)에서 Idle/Active 인지, `kb-pc-probe.yml` 을 수동 실행해 KB 연결·`gh`·Python 이 되는지 본다.

## 실적 속보 카드 (earnings_flash/)
- 파일 `earnings_flash/<YYYYMMDD(발표 KST 날짜)>-<한글 회사명>.json`. 형식은 기존 카드(메타·테슬라·넷플릭스)와 같게:
  day, time(KST), company, period, verdict, rows[[항목, 값, 비교, 판정]], guidance[], sym[[야후심볼, 표시 이름]], sources[[제목, URL]], px.
- 수치는 회사 발표문(SEC 8-K) 포함 2곳 이상 교차 확인, 컨센서스와 비교. 콜 전이면 guidance 첫 줄 "컨퍼런스콜(HH:MM 한국시간) 후 업데이트".
- 위스퍼 넘버 대비(사용자 지시 2026-12-18): rows 의 '조정 EPS' 바로 아래에 '위스퍼 대비' 줄을 넣는다. 값은 `https://www.earningswhispers.com/epsdetails/<심볼>` 페이지 본문('The Earnings Whisper number was')에서 읽는다(옛 api 주소는 410 Gone). 그 사이트의 실제치가 회사 공시와 다르면 공시 기준으로 계산하고 차이를 적는다. 못 구하면 '위스퍼 확인 불가'.
- 주가 반응은 `python earnings_px.py <카드>` 로 채운다(c = 발표 전 종가 대비, d1 = 발표 뒤 첫 정규장 종가).
- 실적 발표 감지: `python earnings_sec.py --hours 30` (SEC 8-K Item 2.02 / 해외 6-K). 캘린더 날짜는 틀릴 수 있다.
- 매시간 점검은 먼저 `python earnings_gate.py` 를 돌린다. `NO_WORK` 면 웹 검색·카드 작성 없이 '·' 만 남기고 끝낸다(토큰 절약). 할 일이 있으면 NEW/LIVE/CAL/CALL/D1 줄로 알려 준다.
- main 에 올라가면 earnings-flash.yml 이 카드 이미지를 텔레그램으로 보낸다. 발표 후 12시간 지난 카드는 보내지 않는다.

## 텔레그램·메시지 규칙 (사용자 지시)
- 텔레그램은 실적 카드를 새로 만들거나 고쳤을 때, 시간외 급등락 알림(afterhours.py), 장중 수급 수집 멈춤 알림(live_watchdog.py, 사용자 지시 2026-11-16)만 보낸다. 지난 소식은 보내지 않는다.
- 자동 점검 작업에서 할 일이 없으면 '·' 한 글자만 남긴다(상태 보고 금지).
- 빅테크 실적은 나오는 즉시 홈페이지에 올린다.

## 프리마켓·애프터마켓 동향 카드 (홈, 2026-11-16 사용자 지시)
- 텔레그램 '미국 프리마켓/애프터마켓 급등락' 알림(afterhours.py)과 같은 종목·뉴스를 홈에도 보여 준다. 알림을 보낼 때마다가 아니라 확인할 때마다 지금 기준을 넘은 종목 전부를
  us-movers 브랜치 `movers.json`(session·label·start·until·items[{sym,name,pct,px,cap,big,why[]}])에 올리고(바뀔 때만), 보는 사람 브라우저가 읽어 그린다(`MOVERS_JS`, 5분마다 새로 고침 — 사이트를 다시 만들 필요 없음).
- 2종목(`MOVERS_SHOW`)만 펼치고 나머지는 '나머지 N종목 더 보기'로 접는다. 프리마켓 카드는 정규장 개장(09:30 ET)에 내리고, 애프터마켓 카드는 다음 거래일 프리마켓 시작(04:00 ET)까지 보여 준다
  (`until` 은 afterhours.py 가 미국 동부시간으로 계산해 서머타임도 맞다). 기준(빅테크 ±3%, 그 외 시총 $100억↑ ±5%)은 텔레그램과 같다.

## 재무제표 공부 (/study/)
- 내용은 `study/terms.json`(용어) · `study/industries.json`(업종별 체크리스트) · `study/cases.json`(사례노트), 페이지 코드는 `study_page.py`.
- 사용자가 "[재무제표 공부] 용어 추가해줘" / "사례 추가해줘" 글을 붙여 넣거나 그렇게 말하면 해당 JSON 끝에 항목을 넣고 merge 한다.
  - 용어: {term, en, cat, def, formula, point}. cat 은 기존 분류 이름(재무상태표·밸류에이션·금융-은행·수주 등)을 쓴다. 같은 용어가 있으면 새로 넣지 말고 고친다.
  - 사례: {added(오늘 KST), company, industry, period, cell, what, lesson, sources[[제목, URL]]}. 숫자는 출처로 확인해서 넣고, 확인 못 한 숫자는 빼거나 "확인 필요"라고 적는다.
- 퀴즈: 실전 문제는 `study/quiz.json` {id, cat, q, c[보기 4개], a(정답 0~3), exp(해설), ref(용어·사례 이름)}. 사용자가 "퀴즈 문제 추가해줘" 하면 여기에 넣는다(정답은 출처로 확인, 보기 순서는 화면에서 섞이니 아무 순서). 용어 문제는 terms.json 에서 자동 생성.
- 페이지에서 직접 추가한 것은 그 기기에만 저장된다(localStorage). 다른 기기와 함께 보려면 위 방식으로 JSON 에 올린다.
- 5분 체크 종목 불러오기: `study_fin.py` 가 OpenDART 에서 상장사별 최근 정기보고서 숫자를 받아 study-fin 브랜치(index.json, fin/<종목코드>.json)에 저장(study-fin.yml, 매일 21:40, Secret DART_API_KEY 필요). 이어서 KB증권 Open API 현재가(IVU10140)로 PER·PBR·주가를 px 에 넣는다(Secret KB_OPENAPI_APP_KEY·KB_OPENAPI_APP_SECRET, 없으면 건너뜀). site.yml 이 /study/fin/ 에 붙인다. 실행 결과(DART 호출 수·KB 성공/실패·첫 오류)는 study-fin 브랜치의 log.json 에서 본다 (Actions 로그는 이 환경에서 못 읽음).
- 5분 체크 아래 '예상 PER·PBR'(결과 상자는 입력 칸 바로 아래): 넣는 단위 내년 연간/내후년 연간/분기(내후년은 PBR 자기자본에 내년 이익도 더함 — 내년 칸 비우면 같다고 가정, 분기는 ×4 연환산, 종목을 불러오면 이번 분기 실제 영업이익을 분기로 미리 채움). 예상 영업이익(직접 입력) × 순이익÷영업이익(최근 보고서 비율, 기본 78%) = 예상 순이익. 시가총액은 사이트 빌드 때 kb flow-live map.json 으로 만든 `study/mcap.json`(이름 → 억원). 예상 PER = 시가총액 ÷ 예상 순이익, 예상 PBR = 시가총액 ÷ (자기자본 + 예상 순이익). '지금' 값도 같은 시가총액으로(순이익 연환산).
- 5분 체크 화면 순서: 종목명 → 📊 분기 실적 → 예상 PER·PBR → 신호등 결과 → 입력 칸(휴대폰도 같은 순서). 네이버 컨센서스: 아직 발표 전 분기(q 의 컨센서스 열)는 표·막대에 '예상'(옅은 색)으로, 연간 컨센서스(a 의 E 연도)가 있으면 예상 PER 칸을 그 영업이익·순이익 비율로 미리 채운다(단위 '올해 연간' 추가).
- 5분 체크 '📊 분기 실적'(종목을 불러오면 나옴): 분기 매출액·영업이익 증가율 막대(전분기 대비/전년 동기 대비), 분기 표, 실적 발표 기준 PER(최근 4분기 합·이번 분기×4)·PBR·ROE.
  - 분기 표: `study_q.py`(study-q.yml, 매일 20:10)가 네이버 증권 finance/quarter·annual 을 study-fin 브랜치 `q/<코드>.json` 으로, site.yml 이 /study/q/ 에 붙인다.
  - 발표 당일 잠정실적: kb-market-report earnings_watch 가 DART 영업(잠정)실적 공시를 10분마다 읽어 earnings-live earnings.json `kr_prelim`(코드 → 이번 분기·전분기·전년 동기, 억원)에 넣고, 화면이 바로 덧붙인다(분기 = 공시일의 직전 분기). 종목명 위 '최근 잠정실적 발표' 버튼으로 바로 불러온다.
- 확인: `python -c "import build_site as b, study_page; from pathlib import Path; print(study_page.build(Path('_site'), b.page))"`

## 실적발표 종목 (/reports/) 한 줄 설명
- 종목명 아래 설명은 `company_ko.py` 의 `KR_COMPANY`(종목코드 → 한 줄, 약 40자)에서 온다. 새 보고서 종목이 생기면 한 줄 추가하고 merge 한다.
- 없는 종목은 화면이 보고서 HTML 의 '주요 사업' 첫 문장을 대신 보여 준다(길면 잘림).
- 카드 모양(사용자 지시 2026-11-12 '실적발표카드처럼'): index.json 의 `lines`(kb surge_report `card_lines` = 홈 실적 급증 카드와 같은 ▶ 줄: 전분기 대비·컨센 대비[어닝 서프라이즈]·매출·전년 동기)가 있으면 빨간 띠 카드로 그린다(`REPORT_JS`, `.rp.hot`). 없으면 옛 한 줄 모양.

## 오늘의 주식 퀴즈 (홈, 계산기·공부 바로 위)
- 날마다 4문제: **오늘의 소식** 3개 + 주식 상식(`quiz/questions.json`) 또는 용어(`study/terms.json`) 1개. 보는 사람 브라우저가 한국 날짜로 골라 자정에 바뀐다.
- 오늘의 소식 문제는 사이트를 만들 때(`news_quiz()`·`market_quiz()`) 최근 3일 자료로 자동 생성. 가장 최근 소식부터, 같은 종류는 하루 한 문제. 모자라면 상식 문제로 채운다.
  - 홈페이지 내용: 강세종목(어떤 회사?), 실적 속보 카드(컨센서스 대비·발표 뒤 주가), 국내 '영업이익 급증' 공시, 목표주가 최대 상향·하향
  - 시장 자료: 상한가 종목(kb flow-live map.json, ETF·스팩 제외), 영업이익률 20% 넘는 종목·이자보상비율 1 미만 종목(상승 테마·목표주가 종목을
    study-fin 의 DART 숫자로), 앞으로 7일 실적 발표 예정(증시 캘린더, 이미 발표한 회사 제외), 이번 주 미국 52주 신고가가 아닌 종목(아침 데일리 신고가)
  - 거래대금 상위 10위 밖 종목(kb 장마감 리포트·flow-live snapshot.json 의 `/api/top-value`, 2026-10-26 장부터 쌓임)
- 사용자가 "퀴즈 추가해줘"라고 하면 `quiz/questions.json` 끝에 {cat, q, choices[보기 4개], answer(정답 번호 0~3), explain} 를 넣고 merge 한다. 사실은 출처로 확인하고, 정답이 하나만 맞도록 보기를 쓴다(보기 순서는 화면에서 섞인다).
- 참여 수는 방문자 현황(/visits/)의 '오늘의 주식 퀴즈' 칸(c-quiz)에서 본다. 코드: build_site.py 의 `quiz_home()`·`QUIZ_JS`.

## 놀이터 (/play/) · 코스피 오를까 내릴까? (홈, 퀴즈 바로 위)
- 코드 `play_page.py`. 홈 투표: 다음 거래일 코스피가 직전 종가보다 오를지 내릴지(그날 09:00 마감). 채점은 야후 ^KS11 일봉(사이트 만들 때 넣음)으로 보는 사람 브라우저가 한다.
  다른 사람 투표 수는 Abacus `vote-YYYYMMDD-u/d`, 내 기록은 그 기기(localStorage `pd-votes`).
- 게임: 시가총액 대결 · 오늘 더 오른 종목 · 📊 차트 보고 회사 맞히기. 자료는 kb flow-live `map.json`(시가총액 상위 500, ETF·우선주 제외)을 사이트 만들 때 넣는다. 최고 기록은 그 기기에만, 플레이 수는 방문자 현황 '놀이터 게임'(c-game).
- 새 게임(`game_data()`가 상위 220종목의 네이버 일봉 + study-fin DART 숫자를 한 번에 받음): 🔮 차트 다음은?(마지막 40거래일 가리고 올랐나/내렸나, 5% 넘게 움직인 것만) · 🏭 업종 맞히기 · 💵 주가 맞히기(보기는 유효숫자 3자리) · 📅 1년 수익률 대결 · 🧾 실적 대결(영업이익률·매출 증가율·ROE·PER, 금융사는 앞의 둘 제외) · ⏱ 60초 챌린지(모든 종류 섞음, 틀려도 계속).
- 등급(누적 정답 `gm-prog`)과 오늘의 미션(게임 3가지·5연속 정답·챌린지 10점, `gm-day`)은 그 기기에만. 탭은 주소 #모드(예: play/#rush)로 바로 열린다. 홈 투표 아래 '60초 챌린지 도전' 버튼.
- 🏆 전체 최고 기록(모든 방문자): Abacus 에 `hs-<게임>-<점수>` 키를 1점부터 기록 점수까지 만들어 두고 가장 큰 점수를 찾는다(값을 덮어쓰는 열쇠를 페이지에 넣지 않으려고). 깨면 '👑 당신은 주식왕!' 팝업. 관리자 기기(brian-admin)는 기록을 남기지 않는다.
- 🔮 차트 다음은? 아래에는 거래량 막대(이틀 합)를 같이 그린다.
- 차트 맞히기: 시가총액 상위 220종목의 1년 일봉(네이버 fchart)에서 패턴을 찾아(`find_pattern`: 52주 신고가 · N자형 · 오른쪽이 덜 오른 u자형) 패턴마다 12개 + 패턴 없는 차트 40개를 문제로 넣는다. 패턴 문제가 먼저 번갈아 나온다.

## 전략 검증 (/lab/)
- **2026-10-27 멈춤**(사용자 요청, 돌파매매 전략으로 바꿀 예정): kb earnings_watch.py `STRATEGY_ON=False`, play_page.py `LAB_PAUSED=True`, 메뉴·계산기 칸에서 뺌. 사용자가 다시 요청하면 새 전략으로 연다.
- 국내 '영업이익 급증' 알림 시각 다음 1분봉 시가 매수 → 5분 뒤 1분봉 시가 매도. 계산은 kb-market-report earnings_watch.py `strategy_update()`가 10분마다(1분봉은 2주 뒤 사라짐) earnings-live 의 earnings.json `strategy` 에 쌓는다.
- 페이지 코드는 play_page.py `build_lab()`. 누적은 매매마다 비용 0.25%를 뺀 가정.
