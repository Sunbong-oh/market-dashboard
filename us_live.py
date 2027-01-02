"""미국 데일리 주요지표 실시간 시세 (us-live.yml).

미국 거래일 한 바퀴(한국 11:00 ~ 다음 날 10:00, 월~금 미국 거래일) 1분마다 야후 시세를 받아
us-live 브랜치의 quotes.json 으로 올린다. 데일리 페이지(US_LIVE_JS)가 이 파일을 읽어 카드의 가격·등락을 바꾼다.
한 번 실행은 최대 5시간 40분(Actions 6시간 제한) — 끝나면 out/relay 를 남겨 워크플로가 다음 실행을 띄운다(늘 떠 있음).
평일 08:40·21:00에 해외주식 리포트를 모아 us-reports 브랜치에 저장하고, 국내 목표주가 리포트가 올라올 때마다 사이트 빌드를 요청한다.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dashboard import INDEX_STRIP, ITEMS, NIGHT_RAW, NIGHT_SYM, fetch_json, fetch_news, fetch_night_page, headline_title, pick_headline

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent
MAX_RUN = timedelta(hours=5, minutes=40)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36",
      "Accept": "application/json"}
NAVER_WS = "https://polling.finance.naver.com/api/realtime/worldstock/stock/"
OVER_NAMES = {"OVERNIGHT": "주간거래", "PRE_MARKET": "프리마켓", "AFTER_MARKET": "애프터마켓"}
SYMS = list(dict.fromkeys([sym for _, sym, *_ in ITEMS if not sym.endswith("-USD")] + [sym for _, sym in INDEX_STRIP]))  # 비트코인은 바이낸스로 따로


def in_window(now: datetime) -> bool:
    """미국 거래일 한 바퀴: 한국 11:00(야간 거래소 '주간거래' 시작) ~ 다음 날 10:00(애프터마켓 끝).
    예전엔 17:00~09:05 였다 → 09:05~10:00 시간외와 11:00~18:00 주간거래 시세가 홈에 안 올라 증권사 앱과 달랐다(2026-12-22)."""
    hm = now.strftime("%H%M")
    return (hm >= "1100" and now.weekday() <= 4) or (hm <= "1000" and 1 <= now.weekday() <= 5)


def night_quote(now: datetime) -> dict | None:
    """코스피200 야간선물(한국투자증권 오픈API, 안 되면 차트로그). 야간장(18:00~06:00) 앞뒤와 아침에만 받는다. p=현재(마지막) 야간 시세, pc=어제 정규장 종가.
    _open·_hm·_sd 는 분 시세를 쌓기 위한 임시 값(올리기 전에 뗀다)."""
    hm = now.strftime("%H%M")
    if not (hm >= "1755" or hm <= "1000"):
        return None
    pg = fetch_night_page()
    if not pg or pg["stale"]:  # 시세가 멈췄으면 틀린 값을 올리지 않는다
        return kb_night(now) if "0810" <= hm <= "1000" else None
    return {"p": pg["price"], "pc": round(pg["price"] - pg["change"], 2), "t": int(pg["ts"].timestamp()),
            "_open": pg["open"], "_hm": pg["ts"].strftime("%H:%M"), "_sd": pg["sd"]}


KB_SNAP = "https://raw.githubusercontent.com/Sunbong-oh/kb-market-report/flow-live/snapshot.json"


def kb_night(now: datetime) -> dict | None:
    """08:10 이후 회사 PC 수집이 켜지면 KB 선물 시세로 야간 마감을 채운다(차트로그가 멈춘 날의 보정, 증권사 앱과 같은 값).
    08:45 전에는 KB 선물 시세가 곧 야간장 마지막 가격이고, 08:45 뒤에는 수집 작업이 따로 적어 둔 night 값을 쓴다."""
    try:
        snap = fetch_json(KB_SNAP + f"?t={int(time.time())}")
        if snap.get("date") != now.strftime("%Y%m%d"):
            return None
        fut = (snap.get("data") or {}).get("/api/futures?minutes=1") or {}
        nt = fut.get("night")
        if nt and nt.get("price") is not None and nt.get("change") is not None:
            return {"p": nt["price"], "pc": round(nt["price"] - nt["change"], 2), "t": int(now.timestamp())}
        f = fut.get("futures") or {}
        if now.strftime("%H%M") < "0845" and f.get("price") is not None and f.get("change") is not None:
            return {"p": f["price"], "pc": round(f["price"] - f["change"], 2), "t": int(now.timestamp())}
    except Exception as e:
        print("  KB 야간선물 실패:", type(e).__name__, e, flush=True)
    return None


def night_load() -> dict:
    """실행이 바뀌어도(5시간 40분마다 이어달리기) 같은 야간장 분 시세를 이어 쌓도록 us-live 브랜치의 night.json 을 읽는다."""
    try:
        j = fetch_json(NIGHT_RAW + f"?t={int(time.time())}")
        if isinstance(j.get("pts"), list):
            return {"date": j.get("date"), "pts": j["pts"]}
    except Exception:
        pass
    return {"date": None, "pts": []}


def night_add(night: dict, nq: dict) -> None:
    o, hm, sd = nq.pop("_open", False), nq.pop("_hm", ""), nq.pop("_sd", "")
    if not o or not sd:
        return
    if night["date"] != sd:
        night["date"], night["pts"] = sd, []
    if not night["pts"] or night["pts"][-1][0] != hm:
        night["pts"].append([hm, nq["p"]])


def holiday_prev_close(sym: str, pc: float) -> float:
    """휴장일(2027-01-01 신정)에 야후 1일 차트가 새 거래일로 넘어가면 chartPreviousClose 가 '직전 거래일 종가 그 자체'가 된다
    (VIX 17.69 → 전일 종가도 17.69, 달러 인덱스는 휴장일 틱 107.447 vs 107.44). 그러면 홈 카드가 0.00(0.00%)로 보여
    데일리의 실제 등락(VIX +0.87, +5.17%)을 덮었다. 전일 종가가 마지막 일봉 종가와 같으면 그 앞 일봉 종가를 쓴다."""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=10d&interval=1d"
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read())["chart"]["result"][0]
        cs = [c for c in (r["indicators"]["quote"][0].get("close") or []) if c is not None]
        if len(cs) >= 2 and abs(cs[-1] - pc) <= pc * 1e-5:
            return cs[-2]
    except Exception as e:
        print("  휴장일 전일 종가 실패:", sym, type(e).__name__, e, flush=True)
    return pc


def quote(sym: str) -> dict | None:
    """정규장 가격(p)·전일 종가(pc). 개별 종목은 장전·시간외 거래가 있으면 x(가격)·xs(세션)·xt(시각)도."""
    if sym == NIGHT_SYM:  # 야간선물은 night_quote()
        return None
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=1m&includePrePost=true"
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read())["chart"]["result"][0]
        m = r["meta"]
        p, pc = m.get("regularMarketPrice"), m.get("chartPreviousClose") or m.get("previousClose")
        if p is None or not pc:
            return None
        if abs(p - pc) <= pc * 0.0003:
            pc = holiday_prev_close(sym, pc)
        out = {"p": p, "pc": pc, "t": m.get("regularMarketTime")}
        if not sym.startswith("^") and "=" not in sym:  # 지수·선물은 장전·시간외가 따로 없다
            pts = [(t, c) for t, c in zip(r.get("timestamp") or [], (r["indicators"]["quote"][0].get("close") or [])) if c is not None]
            ctp = m.get("currentTradingPeriod") or {}
            if pts and pts[-1][0] > (m.get("regularMarketTime") or 0):
                t, c = pts[-1]
                for key, name in (("pre", "프리마켓"), ("post", "애프터마켓")):
                    per = ctp.get(key) or {}
                    if per.get("start", 0) <= t < per.get("end", 0):
                        out.update(x=round(c, 4), xs=name, xt=datetime.fromtimestamp(t, KST).strftime("%H:%M"))
        return out
    except Exception as e:
        print("  시세 실패:", sym, type(e).__name__, e, flush=True)
        return None


def naver_overnight(syms: list[str]) -> dict[str, dict]:
    """네이버 해외주식의 야간 거래소(주간거래) 가격. 야후엔 없고 증권사 앱엔 나오는 가격이다.
    나스닥 종목은 'SKHY.O', 뉴욕 종목은 'LLY' 처럼 코드가 달라 둘 다 물어 먼저 나온 것을 쓴다."""
    out: dict[str, dict] = {}
    try:
        codes = ",".join(c for s in syms for c in (s + ".O", s))
        r = json.loads(urllib.request.urlopen(urllib.request.Request(NAVER_WS + codes, headers=UA), timeout=15).read())
        for x in r.get("datas") or []:
            sym, o = x.get("symbolCode"), x.get("overMarketPriceInfo") or {}
            name = OVER_NAMES.get(o.get("tradingSessionType"))
            if sym not in syms or sym in out or o.get("overMarketStatus") != "OPEN" or not name or not o.get("overPrice"):
                continue
            t = o.get("localTradedAt")
            xt = datetime.fromisoformat(t).astimezone(KST).strftime("%H:%M") if t else ""
            out[sym] = {"x": round(float(str(o["overPrice"]).replace(",", "")), 4), "xs": name, "xt": xt}
    except Exception as e:
        print("  네이버 주간거래 실패:", type(e).__name__, e, flush=True)
    return out


def headline(now: datetime) -> dict | None:
    """지금 시황 헤드라인: 최근 6시간 '뉴욕증시' 기사 중 등락 이유가 드러난 제목 (데일리 아침 헤드라인과 같은 규칙)."""
    try:
        n = pick_headline(fetch_news(now.timestamp() - 6 * 3600))
    except Exception as e:
        print("  헤드라인 실패:", type(e).__name__, e, flush=True)
        return None
    if not n:
        return None
    return {"t": headline_title(n), "u": n["link"], "s": n["src"],
            "dt": datetime.fromtimestamp(n["ts"], KST).strftime("%Y-%m-%d %H:%M")}


def push_branch(branch: str, files: dict[str, bytes], msg: str) -> bool:
    """files 를 담은 커밋 하나로 branch 를 덮어쓴다 (데이터 전용 브랜치)."""
    token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        print(branch, list(files)[:5])
        return False
    with tempfile.TemporaryDirectory() as d:
        for name, body in files.items():
            Path(d, name).write_bytes(body)
        git = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, timeout=60)
        git("init", "-q", "-b", branch)
        git("add", "-A")
        git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-q", "-m", msg)
        r = git("push", "-q", "-f", f"https://x-access-token:{token}@github.com/{repo}", branch)
        if r.returncode:
            print("  올리기 실패:", branch, r.stderr.decode()[-200:], flush=True)
        return r.returncode == 0


def push(data: dict, night: dict | None = None) -> None:
    files = {"quotes.json": json.dumps(data, ensure_ascii=False).encode()}
    if night and night.get("pts"):  # 브랜치를 통째로 덮어쓰므로 매번 같이 올린다
        files["night.json"] = json.dumps(night, ensure_ascii=False).encode()
    push_branch("us-live", files, f"미국 시세 {data['time']}")


def site_build(why: str, hm: str) -> None:
    r = subprocess.run(["gh", "workflow", "run", "site.yml", "--ref", "main"], cwd=ROOT, capture_output=True, timeout=60)
    print(hm, f"사이트 빌드 요청({why}):", r.returncode, r.stderr.decode(errors="replace")[-200:], flush=True)


REPORT_SLOTS = (("08:40", "09:40"), ("21:00", "22:00"))  # 해외주식 리포트 수집 (국내 목표주가 리포트와 같은 시각)
_rep: dict = {"day": "", "slots": set()}


def update_us_reports(now: datetime) -> None:
    """평일 08:40·21:00에 해외주식 리포트(us_reports.py)를 모아 us-reports 브랜치에 저장하고 사이트를 빌드한다.
    사이트 빌드(site.yml)는 이 브랜치의 저장본만 쓰므로 해외주식 메뉴는 이 두 시각에만 바뀐다."""
    hm, d = now.strftime("%H:%M"), now.strftime("%Y-%m-%d")
    if now.weekday() >= 5:
        return
    if _rep["day"] != d:
        _rep["day"], _rep["slots"] = d, set()
    due = [a for a, b in REPORT_SLOTS if a <= hm < b and a not in _rep["slots"]]
    if not due:
        return
    _rep["slots"].update(due)
    r = subprocess.run([sys.executable, "us_reports.py", "--days", "10"], cwd=ROOT, capture_output=True, timeout=900)
    print(hm, "해외주식 리포트 수집:", r.returncode, r.stderr.decode(errors="replace")[-300:], flush=True)
    files = {f.name: f.read_bytes() for f in (ROOT / "us_reports").glob("*.json")}
    if files and push_branch("us-reports", files, f"해외주식 리포트 {d} {hm}"):
        site_build("해외주식 리포트", hm)


_site: dict = {"day": "", "hash": None}
CONSENSUS_URL = "https://raw.githubusercontent.com/Sunbong-oh/kb-market-report/main/consensus/{}.json"


def kick_site(now: datetime) -> None:
    """국내 목표주가 변동 리포트(kb-market-report, 08:40·21:00 실행)가 새로 올라오거나 바뀌면 사이트 빌드를 요청한다
    (08:30~10:00, 20:50~22:30 사이 확인)."""
    hm, d = now.strftime("%H:%M"), now.strftime("%Y-%m-%d")
    if now.weekday() >= 5 or not ("08:30" <= hm < "10:00" or "20:50" <= hm < "22:30"):
        return
    if _site["day"] != d:
        _site.update(day=d, hash=None)
    try:
        body = urllib.request.urlopen(urllib.request.Request(CONSENSUS_URL.format(d) + f"?t={int(time.time())}", headers=UA),
                                      timeout=10).read()
    except Exception:
        return
    h = hash(body)
    if h != _site["hash"]:
        _site["hash"] = h
        site_build("목표주가 리포트 갱신", hm)


def main() -> None:
    """늘 떠 있는다(이어달리기): 미국 장 전후 창에서는 1분마다 시세, 평일 아침엔 목표주가 리포트 반영 빌드."""
    start = datetime.now(KST)
    hl = None
    night = night_load()
    while True:
        now = datetime.now(KST)
        if now - start >= MAX_RUN:
            (ROOT / "out").mkdir(exist_ok=True)
            (ROOT / "out" / "relay").write_text("1")
            print("다음 실행으로 넘김", flush=True)
            return
        try:
            import clock  # 정시 알람(데일리·음성 점검·장마감·시세·시간외 감시 깨우기)
            clock.tick(now)
        except Exception as e:
            print("  정시 알람 실패:", type(e).__name__, e, flush=True)
        for job in (update_us_reports, kick_site):
            try:
                job(now)
            except Exception as e:
                print("  아침·밤 리포트 작업 실패:", job.__name__, type(e).__name__, e, flush=True)
        if not in_window(now):
            time.sleep(60)
            continue
        if now.minute % 10 == 0:  # ⚡ 실적 1차 속보 카드의 주가 반응: 시간외 감시는 장 전·후에만 돌아 정규장 동안 멈춰 있었다
            try:
                import earnings_quick
                q = earnings_quick.Quick()
                if q.items and q.refresh_px():
                    q.save()
                    print(now.strftime("%H:%M"), "실적 속보 카드 주가 갱신", flush=True)
            except Exception as e:
                print("  실적 속보 카드 주가 갱신 실패:", type(e).__name__, e, flush=True)
        data = {k: v for k, v in ((s, night_quote(now) if s == NIGHT_SYM else quote(s)) for s in SYMS) if v}
        if NIGHT_SYM in data:
            try:
                night_add(night, data[NIGHT_SYM])
            except Exception as e:
                print("  야간선물 분 시세 실패:", type(e).__name__, e, flush=True)
                for k in ("_open", "_hm", "_sd"):
                    data[NIGHT_SYM].pop(k, None)
        # 개별 종목은 야간 거래소(주간거래)가 열려 있으면 그 가격을 시간외 줄에 올린다(야후엔 없음)
        for sym, ov in naver_overnight([s for s in data if not s.startswith("^") and "=" not in s and "." not in s and "-" not in s and s != NIGHT_SYM]).items():
            if ov["xs"] == "주간거래":
                data[sym].update(ov)
        if now.minute % 5 == 0 or hl is None:  # 헤드라인은 5분마다
            hl = headline(now) or hl
        if data:
            push({"time": now.strftime("%Y-%m-%d %H:%M"), "data": data, "hl": hl}, night)
            print(now.strftime("%H:%M"), len(data), "종목", flush=True)
        time.sleep(max(5, 60 - (datetime.now(KST) - now).total_seconds()))


if __name__ == "__main__":
    if "--once" in sys.argv:
        print(json.dumps({s: quote(s) for s in SYMS}, ensure_ascii=False))
    else:
        main()
