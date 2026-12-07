# 금리·유가 시나리오 대시보드 (/rates/)

- 2026-12-02 다른 계정의 Vercel(my-practice-brian.vercel.app, 2026-11-19 이관 패키지)에서 이어받아 이 홈페이지에 넣었다.
- 주소: https://sunbong-oh.github.io/market-dashboard/rates/ (메뉴 '금리·유가 시나리오').
- `rates/index.html` 은 단일 HTML. build_site.py `build_rates()` 가 메뉴만 붙여 그대로 올린다.

## 자동 갱신 (2026-12-02 시작)
- `.github/workflows/rates-update.yml` 이 평일 07:40·16:10(KST)에 `rates/work/update.py` 를 돌린다. API 키는 필요 없다(FRED 는 키 없는 CSV 주소).
- 바뀌는 것: 헤드라인 '최신 시장값'(미 10년물·WTI·원/달러·코스피), 2탭 작은 차트 15개(3개월), 국가 지수 비교 차트(주간),
  주간 회귀 계수(지수·업종·종목 민감도, 2024.11~오늘로 표본이 늘어남), 맨 위 '데이터 날짜'.
- 다음 FOMC 금리 확률(2026-12-07부터 자동): CME 사이트는 자동 수집을 막고 약관으로 금지해서, CME 에 상장된 30일 연방기금 선물(ZQ) 일별 종가(야후)와
  실효 연방기금금리(FRED DFF)로 FedWatch 와 같은 방식으로 계산한다(`update.py` `fedwatch()`, 결과 `b/fw.json`). CME 화면(장중 가격)과 몇 %p 다를 수 있다.
  회의 날짜는 `FOMC_DAYS`(2027-11-17 까지). 2028년 일정이 나오면 더한다.
- 그대로인 것(사람이 고침): 해설 글·체크리스트 판정·한은 기준금리·예시 질문 답 → 맨 위에 '해설 2026.11.13'으로 표시.
- 결과는 `rates-data` 브랜치(index.html, state.json)에 저장하고 site.yml 이 그것을 /rates/ 로 올린다. 받기 실패는 state.json 의 log 에 남고 예전 값을 쓴다.
- CPI 전년비는 FRED 에 2025-10 값이 없어(셧다운) 그 달을 앞뒤 달 평균으로 메워 계산한다(가정).

## 화면을 고칠 때
1. `rates/work/b/tpl.html` 을 고친다(CSS·JS·문구 모두 여기).
2. `cd rates/work/b && python3 build2.py && python3 mkstandalone.py` → `rates/index.html` 갱신.
3. 커밋 → PR → main merge 하면 site.yml 이 홈페이지를 다시 만든다(`rates/**` 가 자동 실행 경로에 있음).

## 데이터·모형을 갱신할 때
- FRED 키는 환경변수 `fred_api_key` 로만 넣는다(파일·채팅에 쓰지 않는다).
- `rates/work/v/fetch.py`, `bond_fetch.py` 가 FRED·네이버 내려받기 예시(작업 폴더 `rates/work/` 에서 실행).
- 회귀 재추정: `cd rates/work && python3 b/reg6.py` → `b/reg4.json` 갱신 후 위 화면 빌드.
- 연준 인상기·2022형 계수: `cd rates/work && python3 v/ana3.py` → `v/rg.json`, `tpl.html` 의 `const RG=` 값을 바꾼다.

## 참고
- `rates/skills/` 는 옛 계정의 Claude Code 스킬 2개(교육 과정 `ai-team/…/내업무` 폴더 전용) 보관본이다. 이 저장소에서는 켜지 않는다.
- 옛 패키지의 `outputs/`(PDF·음성·원고 등 업무 산출물)는 공개 저장소라 올리지 않았다.
- '무엇이 궁금하세요?' 자유 질문은 claude.ai 아티팩트에서만 된다. 여기서는 예시 질문 답만 나온다.
- 수치는 모두 추정치이며 투자 권유가 아니다.
