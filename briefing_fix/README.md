# briefing_fix — 출근길 음성 원고 고침 지시 (아침 검증 에이전트가 씀)

`<YYYY-MM-DD>.json` (KST 날짜):

```json
{"drop": ["원고에서 뺄 문장에 들어 있는 짧은 구절"],
 "why": {"구절": "뺀 이유(실제 값과 출처)"},
 "agent": {"time": "06:28", "summary": "무엇을 확인·고쳤는지 한두 줄"}}
```

briefing.py 가 음성을 만들기 전에 briefing_check.py 로 이 구절이 든 문장을 빼고,
결과는 podcast 브랜치 `checks/` → 홈페이지 /podcast/checks/ 에 남는다.
이 파일과 `trigger-podcast/` 파일을 한 커밋(`trigger: podcast …`)으로 올리면 음성을 다시 만든다.
