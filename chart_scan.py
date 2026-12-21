"""차트탐색 — 8일선이 60일선을 뚫고 정배열로 가는 종목을 매일 장 마감 뒤 찾는다 (사용자 지시 2026-12-21).

chart-scan.yml 이 평일 16:20·18:20(KST) 에 돌려 chart-scan 브랜치 scan.json 에 저장하고, site.yml 이 /chart/ 페이지로 만든다(chart_page.py).

조건(값은 아래 상수에서만 바꾼다):
  · 골든크로스: 최근 CROSS_WIN 거래일 안에 8일 이동평균(종가)이 60일 이동평균을 아래에서 위로 넘었고, 오늘도 8일선 > 60일선
  · 오늘 종가 > 60일선, 8일선이 3일 전보다 높다(올라가는 중)
  · 단계: 완성 = 종가 > 8일 > 20일 > 60일 > 120일 / 진행 = 8일 > 20일 > 60일 / 초기 = 8일선만 60일선 위
  · 제외(프로젝트 규칙): 최근 4개 분기 연속 영업적자, PBR 25배 이상. ETF·ETN·우선주·스팩, 시가총액 MIN_CAP 억원 미만도 뺀다.
자료: 종목·시가총액 = kb-market-report flow-live map.json(네이버 증권 업종별), 일봉 = 네이버 증권 fchart,
      분기 영업이익 = study-fin 브랜치 q/<코드>.json(네이버 증권), PBR = study-fin fin/<코드>.json px(KB증권 현재가).
"""
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
MAP_URL = "https://raw.githubusercontent.com/Sunbong-oh/kb-market-report/flow-live/map.json"
CODES_URL = "https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/study-fin/index.json"
Q_URL = "https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/study-fin/q/{code}.json"
FIN_URL = "https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/study-fin/fin/{code}.json"
FCHART = "https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=200&requestType=0"
ETF = re.compile(r"^(KODEX|TIGER|RISE|ACE|SOL|KIWOOM|HANARO|ARIRANG|PLUS|KOSEF|TIMEFOLIO|KBSTAR|WON|BNK|1Q|마이티|에셋플러스|TRUSTON|UNICORN|파워)\b"
                 r"|ETN|스팩|SPAC|제\d+호")

FAST, SLOW = 8, 60       # 8일선 · 60일선
MID, LONG = 20, 120      # 정배열 확인용 20일선 · 120일선
CROSS_WIN = 5            # 최근 5거래일 안에 돌파한 것
MIN_CAP = 500            # 시가총액 500억원 미만은 뺀다
PBR_MAX = 25             # PBR 25배 이상 제외
LOSS_Q = 4               # 4개 분기 연속 영업적자 제외
CHART_N = 120            # 페이지 차트에 넣을 거래일 수
KEEP_DAYS = 40           # 날짜별 기록 보관 개수
STAGES = ("완성", "진행", "초기")


def _get(url, timeout=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def universe():
    """[{n, code, m, s, c(시가총액 억원), p(오늘 등락률)}], 기준일 YYYY-MM-DD."""
    j = _get(MAP_URL)
    idx = _get(CODES_URL) or {}
    codes = {name: code for code, name, *_ in idx.get("list") or []}
    if not j or not j.get("data"):
        return [], ""
    rows = []
    for mk, secs in j["data"].items():
        for sec in secs:
            for st in sec.get("st") or []:
                n = st.get("n") or ""
                if (not n or n not in codes or ETF.search(n) or re.search(r"우[A-C]?$|우\(전환\)$", n)
                        or not st.get("v") or st["v"] < MIN_CAP):
                    continue
                rows.append({"n": n, "code": codes[n], "m": "코스피" if mk == "kospi" else "코스닥", "s": sec.get("s", ""),
                             "c": round(st["v"]), "p": st.get("p")})
    d = str(j.get("date") or "")
    return rows, (f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else "")


def bars(code):
    """[(YYYYMMDD, 시가, 고가, 저가, 종가, 거래량)] 오래된 것부터."""
    for _ in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(FCHART.format(code=code), headers=UA), timeout=20) as r:
                xml = r.read().decode("euc-kr", "replace")
            out = []
            for d in re.findall(r'data="([^"]+)"', xml):
                f = d.split("|")
                try:
                    if float(f[4]) > 0:
                        out.append((f[0], float(f[1]), float(f[2]), float(f[3]), float(f[4]), float(f[5] or 0)))
                except (IndexError, ValueError):
                    continue
            return out
        except Exception:
            time.sleep(1)
    return []


def ma(cl, n):
    """단순 이동평균. 앞쪽 n-1 개는 None."""
    out, s = [], 0.0
    for i, x in enumerate(cl):
        s += x
        if i >= n:
            s -= cl[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def check(b):
    """일봉으로 조건 판정. 맞으면 dict, 아니면 None."""
    if len(b) < LONG + CROSS_WIN + 2:
        return None
    cl = [x[4] for x in b]
    vo = [x[5] for x in b]
    f, s, m, l = ma(cl, FAST), ma(cl, SLOW), ma(cl, MID), ma(cl, LONG)
    n = len(cl) - 1
    cross = None
    for t in range(n - CROSS_WIN + 1, n + 1):
        if f[t - 1] <= s[t - 1] and f[t] > s[t]:
            cross = t
    if cross is None or not (f[n] > s[n] and cl[n] > s[n] and f[n] > f[n - 3]):
        return None
    if cl[n] > f[n] > m[n] > s[n] > l[n]:
        stage = "완성"
    elif f[n] > m[n] > s[n]:
        stage = "진행"
    else:
        stage = "초기"
    av20 = sum(vo[cross - 20:cross]) / 20 or 1
    k = max(0, len(cl) - CHART_N)
    r2 = lambda arr: [round(x, 1) if x is not None else None for x in arr[k:]]
    return {
        "stage": stage, "cross": b[cross][0], "ago": n - cross, "close": cl[n],
        "ma": {"8": round(f[n], 1), "20": round(m[n], 1), "60": round(s[n], 1), "120": round(l[n], 1)},
        "gap60": round((cl[n] / s[n] - 1) * 100, 1),                       # 60일선 위로 몇 %
        "slope60": round((s[n] / s[n - 5] - 1) * 100, 2),                 # 60일선 5일 기울기
        "vx": round(vo[cross] / av20, 1),                                  # 돌파일 거래량 ÷ 직전 20일 평균
        "r3m": round((cl[n] / cl[n - 60] - 1) * 100, 1),
        "hi52": round((cl[n] / max(x[2] for x in b[-200:]) - 1) * 100, 1),  # 약 200거래일 최고가 대비
        "ser": {"d": [x[0] for x in b[k:]], "c": [round(x) for x in cl[k:]], "f": r2(f), "m": r2(m), "l": r2(s), "y": r2(l)},
    }


def fund(code):
    """(최근 영업이익 4개 분기 [(분기, 억원)], 4분기 연속 적자?, PBR, PBR 기준일)."""
    q = _get(Q_URL.format(code=code)) or {}
    act = [r for r in q.get("q") or [] if len(r) >= 5 and not r[4] and r[2] is not None]
    last4 = [(r[0], round(r[2])) for r in act[-LOSS_Q:]]
    loss = len(last4) == LOSS_Q and all(v < 0 for _, v in last4)
    px = (_get(FIN_URL.format(code=code)) or {}).get("px") or {}
    pbr = px["pbr"] if isinstance(px.get("pbr"), (int, float)) and px["pbr"] > 0 else None
    return last4, loss, pbr, px.get("date")


def run(prev=None):
    now = datetime.now(KST)
    rows, day = universe()
    if not rows:
        print("map.json 을 못 받음")
        return None
    with ThreadPoolExecutor(max_workers=10) as ex:
        allb = list(ex.map(lambda r: bars(r["code"]), rows))
    got = sum(1 for b in allb if b)
    hits = []
    for r, b in zip(rows, allb):
        if not b or (day and b[-1][0] != day.replace("-", "")):   # 오늘 봉이 없으면(거래정지 등) 건너뜀
            continue
        x = check(b)
        if x:
            hits.append({**r, **x})
    with ThreadPoolExecutor(max_workers=10) as ex:
        fs = list(ex.map(lambda h: fund(h["code"]), hits))
    keep, drop = [], []
    for h, (q4, loss, pbr, pdate) in zip(hits, fs):
        h.update({"q4": q4, "pbr": pbr, "pbr_d": pdate})
        why = []
        if loss:
            why.append("4개 분기 연속 영업적자")
        if pbr is not None and pbr >= PBR_MAX:
            why.append(f"PBR {pbr:.1f}배")
        if why:
            drop.append({"n": h["n"], "code": h["code"], "m": h["m"], "c": h["c"], "stage": h["stage"], "why": " · ".join(why)})
        else:
            keep.append(h)
    keep.sort(key=lambda h: (STAGES.index(h["stage"]), h["ago"], -h["c"]))
    hist = dict((prev or {}).get("days") or {})
    hist[day] = [{"n": h["n"], "code": h["code"], "stage": h["stage"], "close": h["close"], "c": h["c"]} for h in keep]
    hist = dict(sorted(hist.items())[-KEEP_DAYS:])
    out = {"date": day, "made": now.strftime("%Y-%m-%d %H:%M"), "universe": len(rows), "bars_ok": got,
           "rule": {"fast": FAST, "slow": SLOW, "win": CROSS_WIN, "min_cap": MIN_CAP, "pbr_max": PBR_MAX, "loss_q": LOSS_Q},
           "hits": keep, "excluded": drop, "days": hist}
    print(f"{day}: 대상 {len(rows)}종목(일봉 {got}) → 조건 {len(hits)} → 제외 {len(drop)} → 목록 {len(keep)}")
    for h in keep:
        print(f"  [{h['stage']}] {h['n']} {h['close']:,.0f} 돌파 {h['cross']}({h['ago']}일 전) 60일선 +{h['gap60']}%")
    return out


if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "scan.json")
    prev = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else None
    res = run(prev)
    if res:
        dest.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
