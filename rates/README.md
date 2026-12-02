# 금리·유가 시나리오 대시보드 (/rates/)

- 2026-12-02 다른 계정의 Vercel(my-practice-brian.vercel.app, 2026-11-19 이관 패키지)에서 이어받아 이 홈페이지에 넣었다.
- 주소: https://sunbong-oh.github.io/market-dashboard/rates/ (메뉴 '금리·유가 시나리오').
- `rates/index.html` 은 단일 HTML. build_site.py `build_rates()` 가 메뉴만 붙여 그대로 올린다.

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
