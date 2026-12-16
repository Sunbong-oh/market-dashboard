"""출근길 음성 원고 검사기(2026-12-17 사용자 '이런 오류를 못 잡아냈다'). briefing.py 가 음성을 만들기 직전에 부른다.

1) 방향 검사: 원고 속 기사 문장이 실제 시세와 반대 방향을 말하면(유가 +3.65% 인데 '국제유가 급락', 코어위브 +14% 인데
   '코어위브 15% 급락') 그 문장을 뺀다. 우리가 계산해 넣은 숫자 문장은 실제와 같은 방향이라 걸리지 않는다.
2) 사람 검증 반영: briefing_fix/<날짜>.json 의 drop(빼라는 문구 목록)이 들어간 문장을 뺀다(아침 검증 에이전트가 쓴다).
3) 주요이슈 카드 숫자 검사: major_issues.json reactions 의 등락률을 야후 시세와 비교해 다르면 기록만 한다(고치는 건 검증 에이전트).
결과는 팟캐스트 폴더 checks/<날짜>.json·<날짜>.txt 와 checks/index.html(최근 14일)로 남는다(홈페이지 /podcast/checks/).
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
PAUSE = "⏸"

UP = re.compile(r"급등|폭등|상승|반등|강세|뛰|치솟|날개|랠리|신고가|올라|오른|날아|훨훨|오름")
DOWN = re.compile(r"급락|폭락|하락|약세|추락|곤두박질|떨어|밀려|밀린|내려|내린|빠져|빠진|미끄러")
PAST = re.compile(r"지난주|지난달|지난해|작년|어제는|전날|그제|올해 들어|연초")

# (이름, 문장에서 찾을 말, 시세 기호, 이만큼 넘게 움직였을 때만 검사: %, 금리는 bp)
TOPICS = (
    ("유가", r"국제 ?유가|유가|원유|WTI|브렌트", "CL=F", 1.0),
    ("금값", r"금값|금 ?가격|금 ?시세|국제 ?금", "GC=F", 0.8),
    ("비트코인", r"비트코인", "BTC-USD", 2.0),
    ("나스닥", r"나스닥", "^IXIC", 0.5),
    ("S&P500", r"S&P ?500|에스앤피", "^GSPC", 0.5),
    ("다우", r"다우", "^DJI", 0.5),
    ("반도체", r"반도체주|반도체 ?지수|필라델피아", "^SOX", 1.0),
    ("미국 국채 금리", r"국채 ?금리|국채금리|10년물 ?금리", "^TNX", 4.0),
)


def _move(data, sym):
    q = next((q for q in data.get("quotes", []) if q.get("sym") == sym), None)
    if not q or not q.get("prev"):
        return None
    return (q["last"] - q["prev"]) * 100 if sym == "^TNX" else (q["last"] / q["prev"] - 1) * 100


def _sentences(line):
    """줄을 문장 단위로 나눈다(쉼표 구간도 같이 돌려준다). 쉼표(⏸)와 마침표는 원래대로 다시 붙일 수 있게 둔다."""
    return re.split(r"(?<=[.?!])\s+", line)


def _contradiction(sent, data, movers):
    """반대 방향이면 이유 문자열, 아니면 None."""
    if PAST.search(sent):
        return None
    for clause in re.split(r",|⏸|·|…", sent):
        for name, pat, sym, th in TOPICS:
            if not re.search(pat, clause):
                continue
            mv = _move(data, sym)
            if mv is None or abs(mv) < th:
                continue
            up, down = bool(UP.search(clause)), bool(DOWN.search(clause))
            if mv > 0 and down and not up:
                return f"{name} 실제 {mv:+.2f}{'bp' if sym == '^TNX' else '%'}인데 '하락' 기사"
            if mv < 0 and up and not down:
                return f"{name} 실제 {mv:+.2f}{'bp' if sym == '^TNX' else '%'}인데 '상승' 기사"
        for m in movers:  # AI 급등락 종목 이름이 든 기사
            first = m["name"].split()[0]
            if first not in clause:
                continue
            up, down = bool(UP.search(clause)), bool(DOWN.search(clause))
            if m["chg"] > 0 and down and not up:
                return f"{m['name']} 실제 {m['chg']:+.1f}%인데 '하락' 기사"
            if m["chg"] < 0 and up and not down:
                return f"{m['name']} 실제 {m['chg']:+.1f}%인데 '상승' 기사"
    return None


def _is_ours(sent):
    """우리가 계산해 넣은 숫자 문장(지수·지표 등락 나열)은 검사에서 뺀다."""
    return bool(re.match(r"^\s*(⏸*)\s*(먼저 나스닥입니다|나스닥은 \d|주요 지표입니다|필라델피아 반도체 지수는|변동성 지수|빅테크 흐름|업종별 흐름|"
                         r"한국 관련 지표|투자 심리|나스닥의 최근)", sent)) or bool(re.match(r"^[^,.]{1,20} \d+(\.\d+)?% (급등|급락)\.$", sent.strip(PAUSE + " ")))


def check(text, data, fixes=None):
    """원고(text)를 검사해 (고친 원고, 기록 목록)을 돌려준다."""
    movers = data.get("ai_movers") or []
    drops = [d for d in (fixes or {}).get("drop", []) if d]
    log, out_lines = [], []
    for line in text.split("\n"):
        kept = []
        for sent in _sentences(line):
            core = sent.strip(PAUSE + " ")
            if not core:
                kept.append(sent)
                continue
            hit = next((d for d in drops if d in core), None)
            if hit:
                log.append({"kind": "검증 에이전트 지시로 뺌", "text": core, "why": (fixes or {}).get("why", {}).get(hit, "사실과 다름")})
                continue
            if not _is_ours(sent):
                why = _contradiction(core, data, movers)
                if why:
                    log.append({"kind": "방향이 반대라 뺌", "text": core, "why": why})
                    continue
            kept.append(sent)
        nl = " ".join(kept)
        # 칸 제목만 남은 줄('관련 기사는,' 으로 끝나는 꼬리)은 정리
        nl = re.sub(r"\s*관련 기사는,\s*$", "", nl)
        out_lines.append(nl)
    return "\n".join(out_lines), log


NAME_SYM = {"나스닥": "^IXIC", "S&P500": "^GSPC", "다우": "^DJI", "필라델피아 반도체": "^SOX", "VIX": "^VIX", "WTI": "CL=F",
            "금": "GC=F", "달러지수": "DX-Y.NYB"}  # 비트코인은 24시간 움직여 비교하지 않음


def check_issues(now, data):
    """주요이슈 카드 reactions 의 등락률을 시세와 비교(0.7%p 와 20% 중 큰 값보다 다르면 기록)."""
    try:
        d = json.loads((ROOT / "major_issues.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if d.get("date") != f"{now:%Y-%m-%d}":
        return [{"kind": "주요이슈 없음", "text": f"major_issues.json 날짜 {d.get('date')}", "why": "오늘 카드가 아직 없음"}]
    log = []
    for it in d.get("items", []):
        for r in it.get("reactions", []):
            sym, pct = NAME_SYM.get(r.get("label", "")), r.get("pct")
            if not sym or pct is None:
                continue
            mv = _move(data, sym)
            if mv is not None and abs(mv - pct) > max(0.7, abs(pct) * 0.2):
                log.append({"kind": "카드 숫자 다름(기록만)", "text": f"{it.get('title', '')} · {r['label']} {pct:+.2f}%",
                            "why": f"시세는 {mv:+.2f}%"})
    return log


def load_fixes(now):
    try:
        return json.loads((ROOT / "briefing_fix" / f"{now:%Y-%m-%d}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(pod, now, plain, log, fixes):
    """팟캐스트 폴더 checks/ 에 그날 기록·원고와 최근 14일 목록 페이지를 쓴다."""
    ck = Path(pod) / "checks"
    ck.mkdir(parents=True, exist_ok=True)
    day = f"{now:%Y-%m-%d}"
    rec = {"date": day, "time": f"{now:%H:%M}", "found": log, "agent": fixes.get("agent") if fixes else None}
    (ck / f"{day}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    (ck / f"{day}.txt").write_text(plain, encoding="utf-8")
    files = sorted(ck.glob("????-??-??.json"), reverse=True)
    for old in files[14:]:
        old.unlink(missing_ok=True)
        old.with_suffix(".txt").unlink(missing_ok=True)
    rows = []
    for f in files[:14]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        items = "".join(f"<li><b>{escape(x['kind'])}</b> — {escape(x['text'])} <small>({escape(x['why'])})</small></li>" for x in r.get("found", []))
        ag = r.get("agent") or {}
        agent = (f"<p class=ag>검증 에이전트 {escape(ag.get('time', ''))}: {escape(ag.get('summary', ''))}</p>" if ag else "")
        rows.append(f"<section><h2>{escape(r['date'])} <small>{escape(r.get('time', ''))} 원고</small> · <a href='{escape(r['date'])}.txt'>원고 보기</a></h2>"
                    f"{agent}{'<ul>' + items + '</ul>' if items else '<p>고친 문장 없음</p>'}</section>")
    html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>출근길 브리핑 검증 기록</title><style>body{font-family:'Noto Sans KR',sans-serif;background:#FAF8F3;color:#3D3A35;"
            "max-width:760px;margin:0 auto;padding:16px}h1{border-left:6px solid #F2A900;padding-left:10px}section{background:#fff;"
            "border:1px solid #E6E0D2;border-radius:12px;padding:10px 14px;margin:12px 0}h2{font-size:16px;margin:4px 0}small{color:#6B665D}"
            "li{margin:6px 0;line-height:1.5}.ag{background:#FBE7B0;border-radius:8px;padding:6px 10px}</style>"
            "<h1>출근길 브리핑 검증 기록</h1><p>음성을 만들기 전 실제 시세와 반대 방향인 기사 문장을 빼고, 아침 검증 에이전트가 찾은 오류를 반영한 기록입니다(최근 14일).</p>"
            + "".join(rows))
    (ck / "index.html").write_text(html, encoding="utf-8")
