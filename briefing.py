"""출근길 음성 브리핑: 오전 데일리(dashboard.py가 남긴 briefing.json)를 5분 안팎(원고 약 2,300자 이상)의 라디오 원고로 바꿔
한국어 음성(MP3)으로 만들고, 팟캐스트 피드(feed.xml)를 갱신한다.

실행: python briefing.py [--pod DIR] [--notify]
  --pod DIR  팟캐스트 폴더(podcast 브랜치 체크아웃). 오늘 회차 MP3를 넣고 feed.xml을 다시 쓴다.
  --notify   텔레그램으로도 MP3를 보낸다(TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID).
원고만 보고 싶으면 인자 없이 실행 -> briefing.txt, briefing.mp3 생성.

음성: ElevenLabs 키가 있으면 내 목소리(음성 복제), 없으면 Microsoft Edge 온라인 TTS(edge-tts, 키 불필요). 차에서는 팟캐스트 앱(AntennaPod 등)이
FEED_URL을 구독해 두면 안드로이드 오토에서 바로 재생된다.
"""
import asyncio
import json
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, date, timedelta, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
from dashboard import load_env  # noqa: E402  (환경변수 또는 .env)
DATA = ROOT / "briefing.json"
TXT = ROOT / "briefing.txt"
MP3 = ROOT / "briefing.mp3"
KST = timezone(timedelta(hours=9))

VOICE = "ko-KR-HyunsuMultilingualNeural"  # 굵은 남성 음성(아나운서 톤)
RATE = "+5%"  # 1.05배속(2026-11-24 사용자 '5분은 돼야': +15%면 너무 짧고 빨라 늦춤)
PITCH = "-8Hz"  # 조금 낮게
SITE = "https://sunbong-oh.github.io/market-dashboard"
FEED_URL = f"{SITE}/podcast/feed.xml"
KEEP = 14  # 피드에 남길 회차 수(오래된 MP3는 지운다)
SHOW_TITLE = "출근길 미국 증시 브리핑"

HOST = "주식쟁이 봉"  # '주식쟁이봉'을 붙여 쓰면 음성이 '주식쟁 이봉'으로 끊어 읽어서 이렇게 띄어 쓴다
SLOW, SLOW_END = "⟪", "⟫"  # 이 사이는 천천히(SLOW_RATE) 읽는다. 중요 지표(VIX)용
SLOW_RATE = "+0%"
# 음성이 표준 발음대로 읽으면 어색한 낱말 -> 소리 나는 대로(화면·피드 글에는 원래 표기)
# 정규식. '유가'는 낱말 첫머리만 바꾼다('하락 이유가'·'원유가'를 '이유까'로 읽지 않게)
SOUND = ((r"신고가", "신고까"), (r"주가", "주까"), (r"(?<![가-힣])유가", "유까"), (r"저점", "저쩜"),
         (r"S\s*(?:&|앤)\s*P", "에스앤피"), (r"오크타", "옥타"))  # S&P: '에스앤드피' 대신 '에스앤피'(기사 제목은 'S 앤 P'로 바뀌어 들어옴)
# 붙여 쓴 회사 이름은 음성이 엉뚱한 곳에서 끊어 읽는다('금호석 유화학') -> 그룹명과 사업명 사이를 띄운다
NAME_SPLIT = {
    "금호석유화학": "금호 석유화학", "롯데케미칼": "롯데 케미칼", "한화솔루션": "한화 솔루션", "SK이노베이션": "SK 이노베이션",
    "한화에어로스페이스": "한화 에어로스페이스", "삼성바이오로직스": "삼성 바이오로직스", "포스코퓨처엠": "포스코 퓨처엠",
    "포스코홀딩스": "포스코 홀딩스", "두산에너빌리티": "두산 에너빌리티", "LG에너지솔루션": "LG 에너지솔루션",
    "HD현대일렉트릭": "HD현대 일렉트릭", "LS일렉트릭": "LS 일렉트릭", "HD한국조선해양": "HD 한국조선해양",
    "HD현대중공업": "HD현대 중공업", "삼성중공업": "삼성 중공업", "효성중공업": "효성 중공업", "에코프로비엠": "에코프로 비엠",
    "레인보우로보틱스": "레인보우 로보틱스", "두산로보틱스": "두산 로보틱스", "한미반도체": "한미 반도체", "엔씨소프트": "엔씨 소프트",
    "웨스턴디지털": "웨스턴 디지털", "슈퍼마이크로": "슈퍼 마이크로", "마이크로소프트": "마이크로 소프트",
}
PAUSE = "⏸"  # 원고 속 쉼표: 하나에 SILENCE 한 번(0.5초). 항목 제목 뒤 1번, 항목 사이 2번
AI_MOVE = 5.0  # AI 기업 급등락 기준(전일 대비 %)
CPM = 505  # 실제 음성으로 1분에 읽는 글자 수(+5% 속도 기준. 11/25 회차: +15%에서 1381자·쉼표 25개 = 162초 → 약 550자/분)
NH_READ = 15   # 52주 신고가는 시총 큰 순으로 이만큼 이름을 읽고 나머지는 'N종목'으로
# AI 밸류체인 종목(티커: 읽을 이름). 기사 검색에도 이 이름을 쓴다
AI_STOCKS = {
    "NVDA": "엔비디아", "MSFT": "마이크로소프트", "GOOGL": "알파벳", "AMZN": "아마존", "META": "메타",
    "TSLA": "테슬라", "AAPL": "애플", "AVGO": "브로드컴", "AMD": "AMD", "MU": "마이크론", "SKHY": "SK하이닉스 ADR",
    "TSM": "TSMC", "INTC": "인텔", "ARM": "ARM", "ASML": "ASML", "MRVL": "마벨", "ORCL": "오라클",
    "PLTR": "팔란티어", "CRWV": "코어위브", "NBIS": "네비우스", "IREN": "아이렌", "SMCI": "슈퍼마이크로",
    "DELL": "델", "ANET": "아리스타", "VRT": "버티브", "LITE": "루멘텀", "COHR": "코히런트",
    "CLS": "셀레스티카", "SNDK": "샌디스크", "WDC": "웨스턴디지털", "STX": "시게이트",
}


# ---------- 읽기 좋은 문장으로 ----------
def speakable(t):
    """기사 제목·캘린더 항목의 한자·기호를 소리 내어 읽기 좋게 바꾼다."""
    t = re.sub(r"\s+:\s+\S+$", "", t)  # '… : 금융' 같은 섹션 꼬리
    t = re.sub(r"\(([\u4e00-\u9fff]+)\)", "", t)  # 조(兆) -> 조
    t = re.sub(r"([가-힣])\s*\([A-Z]{2,6}\)", r"\1", t)  # 아이렌(IREN) -> 아이렌
    t = t.replace("行", "행").replace("發", "발").replace("對", "대").replace("與", "여")
    t = re.sub(r"€([\d.]+)~([\d.]+)억", r"\1억에서 \2억 유로", t)
    t = re.sub(r"€([\d.]+)(억|조)?", lambda m: f"{m.group(1)}{m.group(2) or ''} 유로", t)
    t = re.sub(r"(\d)~(\d)", r"\1에서 \2", t)
    t = re.sub(r"\(~(\d+일)\)", r", \1까지", t)  # (~16일) -> , 16일까지
    t = re.sub(r"\$(\d[\d.,]*)", r"\1달러", t)
    t = re.sub(r"\.{2,}", ", ", t)
    t = t.replace(" / ", ", ").replace("EPS", "주당순이익")
    t = re.sub(r"(^|\s)미 ", r"\1미국 ", t)
    for a, b in (("美", "미국 "), ("中", "중국 "), ("日", "일본 "), ("韓", "한국 "), ("北", "북한 "), ("英", "영국 "),
                 ("獨", "독일 "), ("EU", "유럽연합 "), ("↑", " 상승"), ("↓", " 하락"), ("株", "주"), ("…", ", "),
                 ("⋯", ", "), ("·", ", "), ("&", " 앤 "), ("%p", "%포인트"), ("vs", "대"), ("→", "에서 ")):
        t = t.replace(a, b)
    t = re.sub(r"[\"'“”‘’<>《》「」『』\[\]]", "", t)
    t = re.sub(r"\s*,(\s*,)*", ",", t)
    return re.sub(r"\s+", " ", t).strip(" ,.")


def man_unit(v):
    """26692.87 -> '2만 6700' (백 단위 반올림). 1만 미만은 그대로."""
    v = int(round(v, -2))
    if v < 10000:
        return f"{v}"
    man, rest = divmod(v, 10000)
    return f"{man}만" + (f" {rest}" if rest else "")


def num(v, d=2):
    """TTS가 자릿수 쉼표를 엉뚱하게 읽지 않도록 쉼표 없이."""
    return f"{v:.{d}f}"


def pct(v, d=2):
    return f"{abs(v):.{d}f}%"


def updown(v, up="올랐", down="내렸", flat="보합이었"):
    return up if v > 0.005 else down if v < -0.005 else flat


def q_of(data, sym):
    return next((q for q in data["quotes"] if q["sym"] == sym), None)


def chg(q):
    return (q["last"] / q["prev"] - 1) * 100


def josa(word, a="은", b="는"):
    """받침 여부로 조사를 고른다. 영문은 읽는 소리(엘·엠·엔·알 등)로, 숫자는 일·삼·육·칠·팔·영으로 판단."""
    c = word.strip()[-1:]
    if "가" <= c <= "힣":
        return a if (ord(c) - 0xAC00) % 28 else b
    return a if c in "013678LMNRlmnr" else b


def gram(t):
    t = re.sub(r"[^가-힣A-Za-z0-9]", "", t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def distinct(titles, seen=(), limit=2, thr=0.4):
    """제목끼리 글자 2-gram이 많이 겹치면(같은 시황 기사의 받아쓰기) 하나만 남긴다."""
    picked, grams = [], [gram(t) for t in seen]
    for t in titles:
        g = gram(t)
        if g and all(len(g & h) / min(len(g), len(h) or 1) < thr for h in grams):
            picked.append(t)
            grams.append(g)
        if len(picked) >= limit:
            break
    return picked


def cleanup_recap(t):
    """'뉴욕증시, ' 머리와 '…나스닥 1.88% 하락' 같은 지수 등락 꼬리를 뗀다(지수는 앞에서 이미 읽음)."""
    t = re.sub(r"^(美|미국)?\s*(뉴욕증시|美증시|뉴욕 증시)\s*[,:]?\s*", "", t)
    t = re.sub(r"\s*(…|⋯|\.{2,}|,)\s*[^…⋯,]*\d+(\.\d+)?%[^…⋯,]*$", "", t)
    return t.strip(" ,.")


# ---------- 원고 ----------
def build_closed_script(data):
    """미국 휴장일 판(2026-11-27 사용자 지시): 지난 장 지수·이유·실적·신고가는 빼고 휴장 안내 + 전일 강세종목 + 한국 관전 포인트 + 일정만."""
    now = datetime.fromisoformat(data["now"])
    wd = "월화수목금토일"
    out = []
    say = out.append
    P, GAP = PAUSE, PAUSE * 2
    say(f"{HOST}입니다. {now.month}월 {now.day}일 {wd[now.weekday()]}요일 출근길 브리핑 들어보시죠.")
    day, _, name = str(data["us_closed"]).partition(" ")
    d = date.fromisoformat(day)
    say(f"{GAP}어제 {d.month}월 {d.day}일 미국 증시는 {name or '휴장일'}로 쉬었습니다. 지난밤에는 정규장 거래가 없어 새로 전할 지수 등락은 없습니다.")
    picks = data.get("strong") or []
    if picks:
        say(f"{GAP}전일 강세종목입니다.{P}{strong_intro(picks, now.date())}")
        for e in picks:
            say(strong_sentence(e, False, now.date()))
        say("리포트 전문은 투자노트 홈페이지 강세종목 메뉴에서 보실 수 있습니다.")
    kr = [t for t in data.get("kr") or [] if t][:3]
    if kr:
        say(f"{GAP}오늘 한국 증시 관전 포인트입니다.{P}" + f"{P}".join(f"{speakable(t)}." for t in kr))
    days = []
    for label, items in (("오늘", data.get("cal_today")), ("내일", data.get("cal_tomorrow"))):
        hot = [short_event(e, v) for e, v in items or [] if e.startswith("★")]
        if hot:
            days.append(f"{label}은 " + ", ".join(hot))
    if days:
        say(f"{GAP}핵심 일정입니다.{P}" + ". ".join(days) + "입니다.")
    say(f"{GAP}이상 {HOST}이었습니다. 오늘도 안전 운전하세요.")
    return "\n".join(out)


def build_script(data):
    """순서: 나스닥과 이유(+어젯밤 지표 결과) -> 필라델피아 반도체(+이유) -> 풋콜 -> 주요 지표(+증시 소식) -> 실적 -> AI 급등락과 이유(+공통 키워드 해설)
    -> 전일 강세종목 리포트 -> 52주 신고가 -> 오늘·내일 일정."""
    if data.get("us_closed"):
        return build_closed_script(data)
    now = datetime.fromisoformat(data["now"])
    sday = date.fromisoformat(data["session_day"])
    wd = "월화수목금토일"
    out = []
    say = out.append
    P, GAP = PAUSE, PAUSE * 2

    say(f"{HOST}입니다. {now.month}월 {now.day}일 {wd[now.weekday()]}요일 미증시 브리핑 들어보시죠.")
    expected = now.date() - timedelta(days=1)  # 직전 미국 평일
    while expected.weekday() >= 5:
        expected -= timedelta(days=1)
    if sday < expected:
        say(f"어젯밤 미국 증시는 쉬었습니다. 마지막 거래일인 {sday.month}월 {sday.day}일 기준입니다.")

    # 1) 나스닥 + 이유 + 어젯밤 발표된 지표 결과(이유가 'CPI 충격'이면 CPI가 실제로 어떻게 나왔는지)
    nas = q_of(data, "^IXIC")
    if nas:
        c = chg(nas)
        word = "상승" if c > 0.005 else "하락" if c < -0.005 else "보합"
        # 등락률이 핵심이라 먼저, 지수 수준은 '2만 6700'처럼 백 단위로 짧게(긴 숫자는 음성이 끊어 읽는다)
        say(f"{GAP}먼저 나스닥입니다.{P}나스닥은 {pct(c)} {word}, {man_unit(nas['last'])}에 마감했습니다.")
    reasons = [cleanup_recap(data["headline"])] if data.get("headline") else []
    # 다른 뉴욕증시 마감 기사 중 이유(재료 낱말)가 담긴 제목을 2개까지 더한다(국내 증시·ETF 기사는 뺀다)
    more = [cleanup_recap(t) for t in data.get("news") or []
            if IND_WHY.search(t) or re.search(r"차익 ?실현|관세|실적|반도체|AI|금리|유가", t)]
    more = [t for t in more if not re.search(r"코스피|코스닥|ETF|국내|한국|기업주식정보|뉴욕 증시서|\d+%대 (반등|상승|하락)", t)]
    reasons += distinct([m for m in more if m], seen=reasons, limit=2)
    reasons = [speakable(r) for r in reasons if r]
    if reasons:
        say(f"{'상승' if nas and chg(nas) > 0 else '하락' if nas and chg(nas) < 0 else '등락'} 이유는 "
            + ", 그리고 ".join(reasons) + ", 이렇게 정리됩니다.")
    for item, val in data.get("cal_done") or []:
        say(release_sentence(item, val))

    sox = q_of(data, "^SOX")
    if sox:
        c = chg(sox)
        say(f"{GAP}반도체입니다.{P}필라델피아 반도체 지수는 {pct(c)} {'상승' if c > 0.005 else '하락' if c < -0.005 else '보합'}했습니다.")
        for why in data.get("sox_reasons") or []:
            say(f"관련 기사는, {speakable(why)}" + ("" if why.endswith("?") else "."))
    big = [(n, AI_ALL[s]) for s, n in BIGTECH if s in AI_ALL]
    if big:
        ups = [f"{n} {pct(c, 1)}" for n, c in big if c > 0.005]
        downs = [f"{n} {pct(c, 1)}" for n, c in big if c < -0.005]
        line = f"{GAP}빅테크 흐름입니다.{P}"
        if ups:
            line += "오른 종목은 " + ", ".join(ups) + ". "
        if downs:
            line += "내린 종목은 " + ", ".join(downs) + "."
        say(line.strip())
    sec = data.get("sectors") or {}
    ss = sec.get("sectors") or []
    if len(ss) >= 4:
        w = lambda x: f"{x[0]} {pct(x[1], 1)} {updown(x[1], '상승', '하락', '보합')}"
        say(f"{GAP}업종별 흐름입니다.{P}가장 강했던 업종은 {w(ss[0])}, {w(ss[1])}이었고, "
            f"가장 약했던 업종은 {w(ss[-1])}, {w(ss[-2])}이었습니다.")
    if sec.get("ewy") is not None or sec.get("krw"):
        line = f"{P}한국 관련 지표도 보겠습니다. "
        if sec.get("ewy") is not None:
            line += f"미국에 상장된 한국 주식 상장지수펀드, 이더블유와이는 {pct(sec['ewy'], 1)} {updown(sec['ewy'])}습니다. "
        if sec.get("krw"):
            line += f"원 달러 환율은 {sec['krw'][0]:.0f}원 근처입니다."
        say(line.strip())
    nas_w = (q_of(data, "^IXIC") or {}).get("w1")
    if nas_w is not None:
        say(f"{P}나스닥의 최근 1주일 등락률은 {pct(nas_w, 1)} {'상승' if nas_w > 0 else '하락'}입니다.")

    # 2) 풋콜 비율(수치만)
    pc = data.get("putcall")
    fg = data.get("fear_greed") or {}
    if pc or fg.get("score") is not None:
        line = f"{GAP}투자 심리입니다.{P}"
        if fg.get("score") is not None:
            line += f"시엔엔 공포 탐욕 지수는 {round(fg['score'])}, {fg.get('rating') or ''} 단계"
            if fg.get("prev") is not None:
                a_, b_ = round(fg["score"]), round(fg["prev"])
                line += (f"로 전날 {b_}에서 {'올랐' if a_ > b_ else '내렸'}습니다. " if a_ != b_ else "로 전날과 같았습니다. ")
            else:
                line += "입니다. "
        if pc:
            line += f"풋콜 비율은 {num(pc['value'])}입니다."
        say(line.strip())

    # 3) 주요 지표 등락
    parts = []
    for sym, name in (("^DJI", "다우"), ("^GSPC", "S&P500"), ("CL=F", "WTI 유가"),
                      ("GC=F", "금"), ("BTC-USD", "비트코인")):
        q = q_of(data, sym)
        if q:
            c = chg(q)
            parts.append(f"{name} {pct(c)} {'상승' if c > 0.005 else '하락' if c < -0.005 else '보합'}")
    dx = q_of(data, "DX-Y.NYB")  # 홈 주요 지표에 AMD 대신 들어간 달러 인덱스(2026-12-02 사용자 지시: 출근길에도 내일부터)
    if dx:
        c = chg(dx)
        parts.insert(1, f"달러 인덱스 {num(dx['last'])}, {pct(c)} {'상승' if c > 0.005 else '하락' if c < -0.005 else '보합'}")
    t = q_of(data, "^TNX")
    if t:
        bp = (t["last"] - t["prev"]) * 100
        parts.insert(2, f"미국 10년물 금리 {num(t['last'], 2)}%, {abs(bp):.0f}bp {'상승' if bp >= 0.5 else '하락' if bp <= -0.5 else '보합'}"
                     .replace("bp", " 베이시스포인트"))
    if parts:
        say(f"{GAP}주요 지표입니다.{P}" + ", ".join(parts) + "입니다.")
    for name, why in data.get("ind_reasons") or []:  # 크게 움직인 지표는 이유도
        say(f"{P}{name}{josa(name, '이', '가')} 크게 움직인 이유는, {speakable(why)}" + ("" if why.endswith("?") else "."))
    v = q_of(data, "^VIX")
    if v:  # 중요 지표라 따로, 천천히
        c = chg(v)
        say(f"{P}{SLOW}변동성 지수, 빅스는 {num(v['last'])}, 전날보다 {pct(c)} "
            f"{'올랐' if c > 0.005 else '내렸' if c < -0.005 else '변동이 없었'}습니다.{SLOW_END}{P}")
    major = data.get("major") or []
    issues = data.get("issues") or []
    if major:  # 홈·데일리 '📌 주요이슈' 카드(아침 루틴이 조사해 쓴 것)가 있으면 기사 제목 나열 대신 이것을 읽는다
        say(f"{GAP}간밤 주요 이슈입니다.{P}" + f"{P}".join(major))
    elif issues:
        say(f"{GAP}증시에 영향을 줄 만한 소식입니다.{P}" + f"{P}".join(f"{speakable(t)}." for t in issues))

    # 4) 실적: 실적 속보(earnings_flash) + 미국 장 전후 발표 대형주
    earn = earnings_sentences(data)
    if earn:
        say(f"{GAP}실적 소식입니다.{P}")
        out.extend(earn)

    # 5) AI 기업 급등락 + 이유 + 여러 종목에 겹친 키워드 해설
    movers = data.get("ai_movers")
    if movers:
        say(f"{GAP}AI 기업 급등락입니다.{P}{AI_MOVE:.0f}% 넘게 움직인 종목을 보겠습니다.")
        notes = data.get("notes")
        # 해설은 그 해설이 다루는 종목(처음 이름이 나오는 급등락 종목)을 읽은 바로 뒤에 붙인다.
        # 해설이 급등락 종목 이야기가 아니면(예: 마이크론 해설인데 급등락 종목은 코어위브) 종목들을 다 읽은 뒤에 붙인다.
        at = next((m["name"] for m in movers if notes and m["name"].split()[0] in notes), movers[-1]["name"])
        for m in movers:
            s = f"{m['name']} {pct(m['chg'], 1)} {'급등' if m['chg'] > 0 else '급락'}."
            if m.get("why"):
                s += f" 관련 기사는, {speakable(m['why'])}" + ("" if m["why"].endswith("?") else ".")
                extra = distinct([h for h in m.get("heads") or [] if reason_score(m["name"], h, m["chg"]) > 0], seen=[m["why"]], limit=1)
                if extra:
                    s += f" 또, {speakable(extra[0])}" + ("" if extra[0].endswith("?") else ".")
            say(s)
            if notes and m["name"] == at:
                say(f"{P}자세히 짚어 보겠습니다.{P}{notes}{P}")
        th = data.get("theme")
        if th and th.get("heads") and not data.get("notes"):  # 해설이 없을 때만 공통 키워드 기사 흐름으로 대신
            say(f"여러 종목 기사에 공통으로 나온 키워드는 {th['key']}입니다. 기사 흐름을 따라가 보면, "
                + " ".join(f"{speakable(h)}." for h in th["heads"]))
    elif movers is not None:
        say(f"{GAP}AI 기업 급등락입니다.{P}{AI_MOVE:.0f}% 넘게 움직인 종목은 없었습니다.")
    if data.get("notes") and not movers:  # 급등락 종목이 없는 날의 해설(나스닥을 움직인 재료)
        say(f"{P}자세히 짚어 보겠습니다.{P}" + data["notes"])

    # 6) 전일 강세종목 리포트(홈페이지 /strong/ 오늘 게시분): 강세 이유·핵심 숫자·다음 이벤트를 짧게
    picks = data.get("strong") or []
    if picks:
        read = {m["sym"] for m in movers or []}
        say(f"{GAP}전일 강세종목입니다.{P}{strong_intro(picks, now.date())}")
        for e in picks:
            try:
                say(strong_sentence(e, e["ticker"] in read and e.get("date") == f"{now:%Y-%m-%d}", now.date()))
            except Exception as ex:  # 한 종목 자료가 이상해도 음성 전체가 멈추지 않게
                print("강세종목 문장 건너뜀:", e.get("ticker"), type(ex).__name__, ex, file=sys.stderr)
        say("리포트 전문은 투자노트 홈페이지 강세종목 메뉴에서 보실 수 있습니다.")

    # 7) 52주 신고가(종목명만)
    nh = data.get("new_highs")
    if nh is not None:
        names = nh["names"]
        if names:
            more = len(names) - NH_READ
            say(f"{GAP}52주 신고가입니다.{P}미국 52주 신고가 종목은 {len(names)}개입니다. " + ", ".join(spoken_co(n) for n in names[:NH_READ])
                + (f", 외 {more}종목입니다." if more > 0 else "입니다."))
        else:
            say(f"{GAP}52주 신고가입니다.{P}미국 52주 신고가 종목은 없었습니다.")

    # 7.5) 오늘 한국 증시에 영향을 줄 국내 뉴스(데일리의 '한국 시장 영향 뉴스' 제목)
    kr = [t for t in data.get("kr") or [] if t][:3]
    if kr:
        say(f"{GAP}오늘 한국 증시 관전 포인트입니다.{P}" + f"{P}".join(f"{speakable(t)}." for t in kr))

    # 8) 오늘·내일 일정: ★ 핵심 항목만, 수치는 첫 예상치 하나만
    days = []
    for label, items in (("오늘", data.get("cal_today")), ("내일", data.get("cal_tomorrow"))):
        hot = [short_event(e, v) for e, v in items or [] if e.startswith("★")]
        if hot:
            days.append(f"{label}은 " + ", ".join(hot))
    if days:
        say(f"{GAP}핵심 일정입니다.{P}" + ". ".join(days) + "입니다.")

    say(f"{GAP}이상 {HOST}이었습니다. 오늘도 안전 운전하세요.")
    return "\n".join(out)


def short_event(item, val):
    """'★TSMC 실적', 'EPS 예상 $4.45' -> 'TSMC 실적, 주당순이익 예상 4.45달러'. 괄호 설명과 둘째 이후 수치는 뺀다."""
    name = speakable(re.sub(r"\([^)]*\)", "", item.lstrip("★")))
    m = re.search(r"(?:\S+\s+)?예상\s+[^,/]+", val or "")
    return f"{name}, {speakable(m.group(0))}" if m else name


REL = re.compile(r"(?:(\S+)\s+)?실제\s+(-?[\d.]+)(%?)(?:,\s*예상\s+(-?[\d.]+)%?)?")


def release_sentence(item, val):
    """'미 9월 소비자물가(CPI)', '실제 3.7%, 예상 3.6%, 이전 3.4% / 근원 실제 2.6%, 예상 2.5%, ...'
    -> '어젯밤 발표된 미국 9월 소비자물가는 3.7%로 예상 3.6%보다 높았고, 근원은 2.6%로 예상 2.5%보다 높았습니다.'"""
    name = speakable(re.sub(r"\([^)]*\)", "", item.lstrip("★")))
    parts = []
    for seg in val.split(" / "):
        m = REL.search(seg)
        if not m:
            continue
        label, act, unit, est = m.group(1), float(m.group(2)), m.group(3), m.group(4)
        s = f"{label + '은 ' if label else ''}{m.group(2)}{unit}"
        if est is not None:
            e = float(est)
            s += f"로 예상 {est}{unit}" + ("보다 높았" if act > e else "보다 낮았" if act < e else "에 부합했")
        else:
            s += "였"
        parts.append(s)
    if not parts:
        return f"어젯밤 발표된 {name}{josa(name)} {speakable(val)}."
    return f"어젯밤 발표된 {name}{josa(name)} " + "고, ".join(parts) + "습니다."


def earnings_sentences(data):
    out, seen = [], set()
    for f in data.get("flashes") or []:
        seen.add(f["company"].upper())
        s = f"{f['company']} {f.get('period', '')} 실적입니다. {f['verdict']}."
        g = (f.get("guidance") or [])[:1]
        if g:
            s += f" 가이던스는 {g[0]}."
        out.append(speakable(s) + ".")
    e = data.get("earnings")
    if e and e["name"].upper() not in seen and e["sym"].upper() not in seen:
        s = f"{e['name']}{josa(e['name'])} {e['when']} 실적을 발표했습니다."
        if e.get("eps_act") is not None and e.get("eps_est"):
            diff = (e["eps_act"] / e["eps_est"] - 1) * 100
            s += (f" 주당순이익은 {num(e['eps_act'])}달러로 예상 {num(e['eps_est'])}달러를 "
                  + ("웃돌았습니다." if diff > 0.05 else "밑돌았습니다." if diff < -0.05 else "충족했습니다."))
        if e.get("px_pct") is not None:
            s += f" 주가는 {e['px_label']} {pct(e['px_pct'])} {updown(e['px_pct'])}습니다."
        out.append(s)
    return out


# ---------- AI 기업 급등락 · 52주 신고가 ----------
CO_CUT = re.compile(r"[\s,]+(S\.p\.A\.|S\.A\.|N\.V\.|p\.l\.c\.|plc|AG|SE|ADS|ADR|Company|Corporation|Incorporated|"
                    r"International|Group|Limited|Ltd\.?|Co\.?|& Co).*$", re.I)


def spoken_co(name):
    """영문 회사명의 법인 꼬리(S.A., p.l.c., International 등)를 떼어 짧게 읽는다."""
    return re.sub(r"\s+(and|&)$", "", CO_CUT.sub("", name).strip()) or name

SECTORS = (("XLK", "기술"), ("XLC", "통신 서비스"), ("XLY", "임의소비재"), ("XLF", "금융"), ("XLV", "헬스케어"),
           ("XLE", "에너지"), ("XLI", "산업재"), ("XLU", "유틸리티"), ("XLP", "필수소비재"))


def sector_moves(session_day):
    """업종 ETF(SPDR 섹터) 등락과 한국 관련 지표(EWY·원달러). {'sectors': [(이름, %)], 'ewy': %, 'krw': (값, %)}"""
    import dashboard as d
    from concurrent.futures import ThreadPoolExecutor
    syms = [(n, s, "price", "", "") for s, n in SECTORS] + [("EWY", "EWY", "price", "", ""), ("원달러", "KRW=X", "price", "", "")]
    with ThreadPoolExecutor(max_workers=8) as ex:
        qs = {q["sym"]: q for q in ex.map(d.fetch_quote, syms) if q["ok"]}
    c = lambda q: (q["pts"][-1][1] / q["pts"][-2][1] - 1) * 100
    out = dict(sectors=sorted(((n, c(qs[s])) for s, n in SECTORS if s in qs), key=lambda x: -x[1]))
    if "EWY" in qs:
        out["ewy"] = c(qs["EWY"])
    if "KRW=X" in qs:
        out["krw"] = (qs["KRW=X"]["pts"][-1][1], c(qs["KRW=X"]))
    return out


AI_ALL = {}  # ai_movers 가 채운다: 티커 -> 등락률(빅테크 칸에서 쓴다)
BIGTECH = (("NVDA", "엔비디아"), ("MSFT", "마이크로소프트"), ("AAPL", "애플"), ("GOOGL", "알파벳"), ("AMZN", "아마존"),
           ("META", "메타"), ("TSLA", "테슬라"), ("AVGO", "브로드컴"))


def ai_movers(session_day):
    """AI 종목 중 전일 대비 AI_MOVE% 이상 움직인 종목(큰 순, 최대 4개)과 이유가 될 만한 오늘 기사 제목."""
    import dashboard as d
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=8) as ex:
        qs = list(ex.map(d.fetch_quote, [(n, s, "price", "", "") for s, n in AI_STOCKS.items()]))
    day = lambda t: datetime.fromtimestamp(t, d.US_DAY_TZ).date()
    out = []
    AI_ALL.clear()
    for q in qs:
        if q["ok"] and day(q["pts"][-1][0]) == session_day:  # 그날 거래한 종목만(상장폐지·거래정지 제외)
            c = (q["pts"][-1][1] / q["pts"][-2][1] - 1) * 100
            AI_ALL[q["sym"]] = c
            if abs(c) >= AI_MOVE:
                out.append(dict(sym=q["sym"], name=q["name"], chg=c))
    out = sorted(out, key=lambda m: -abs(m["chg"]))[:4]
    for m in out:
        m["why"], m["heads"] = move_reason(m["name"], m["chg"])
    return out


THEME_STOP = {"주가", "급등", "급락", "폭등", "폭락", "상승", "하락", "미국", "뉴욕증시", "증시", "나스닥", "종목", "투자",
              "AI", "이유", "기업", "오늘", "전망", "우려", "약세", "강세", "마감", "특징주", "시간외", "관련주", "수혜"}


def theme(movers):
    """급등락 종목 2개 이상의 기사에 공통으로 나온 키워드(종목 이름 포함)와, 그 키워드가 든 서로 다른 기사 제목 최대 3개.
    예: 코어위브 회사채 금리 급등 -> 코어위브·네비우스·아이렌이 함께 급락하면 '코어위브' 기사 흐름을 읽는다."""
    if len(movers) < 2:
        return None
    words = lambda t: set(re.findall(r"[가-힣]{2,}|[A-Za-z]{2,}", t)) - THEME_STOP
    count = {}
    for m in movers:
        for w in set().union(*(words(h) for h in m["heads"])) if m["heads"] else ():
            count[w] = count.get(w, 0) + 1
    common = [w for w, n in sorted(count.items(), key=lambda x: -x[1]) if n >= 2]
    if not common:
        return None
    key = common[0]
    heads = distinct([h for m in movers for h in m["heads"] if key in h], limit=3, thr=0.35)
    return dict(key=key, heads=heads)


MOVE_WORD = re.compile(r"급등|급락|폭등|폭락|주가|상승|하락|강세|약세|↑|↓|%|뛰|떨어|날개|추락|치솟|곤두박질")
# 주가를 움직일 만한 재료(실적·계약·자금조달·규제 등)가 제목에 있으면 가산
CATALYST = re.compile(r"실적|매출|이익|가이던스|전망 ?(상향|하향)|계약|수주|공급|협력|파트너|인수|합병|매각|지분|투자 ?유치|"
                      r"회사채|채권|금리|부채|빚|차입|자금 ?조달|유상증자|증자|상장|IPO|규제|제재|관세|소송|조사|승인|허가|"
                      r"출시|공개|발표|목표주가|투자의견|상향|하향|등급|CEO|최고경영자|사임|해고|감원|리콜|해킹|중단|데이터센터|칩|수요")
# 걸러낼 기사: 자동 번역·자동 생성 시세 기사, 여러 종목 등락을 나열한 시황 기사, 질문형 '…한 이유는?'
NOISE = re.compile(r"움직였습니다|전체 분석|주식 분석|\([A-Z]{2,5}\)|Inc\b|Corp\b|이유는\??$|\?$|특징주|마감 ?시황|뉴욕증시|"
                   r"美증시|미국 증시|오늘의|체크포인트|총정리|모음|TOP ?\d|\d+선")


# 등락 방향과 반대인 기사는 이유가 될 수 없다(2026-12-17 코어위브 +14.4% 급등에 '15% 급락·목표주가 하향' 옛 기사를 읽음)
UP_WORD = re.compile(r"급등|폭등|상승|반등|강세|뛰|치솟|상향|날개|랠리|신고가|올라|오른|날아|훨훨|수혜|호재|호실적")
DOWN_WORD = re.compile(r"급락|폭락|하락|약세|추락|곤두박질|떨어|밀려|하향|공포|쇼크|내려|내린|빠져|우려")


def reason_score(name, t, c=None):
    """기사 제목이 그 종목의 등락 이유로 쓸 만한지 점수. 0 이하는 버린다. c(등락률)를 주면 반대 방향 기사는 버린다."""
    if name.split()[0] not in t or NOISE.search(t):
        return 0
    if c is not None:  # 같은 방향 낱말이 있어야 이유로 쓴다(반대 방향만 있거나 방향이 없는 기사는 버림)
        up, down = bool(UP_WORD.search(t)), bool(DOWN_WORD.search(t))
        if (c > 0 and not up) or (c < 0 and not down) or (c > 0 and down and not up) or (c < 0 and up and not down):
            return 0
    latin = sum(ch.isascii() and ch.isalpha() for ch in t)
    if latin > len(t) * 0.35:  # 영문이 많은 제목은 기계 번역·원문 그대로인 경우가 대부분
        return 0
    if len(re.findall(r"[가-힣A-Z]+ ?\d+(?:\.\d+)?%대? ?(?:급등|급락|상승|하락|올라|내려|↑|↓)", t)) >= 2:  # 여러 종목 등락 나열
        return 0
    return 2 * len(set(CATALYST.findall(t))) + (1 if MOVE_WORD.search(t) else 0) - 1


# 크게 움직인 지표: (기준, 부를 이름, 검색어, 제목에 있어야 할 낱말). 금리는 bp, 나머지는 %
BIG_MOVES = {
    "CL=F": (3.0, "유가", "국제유가 when:1d", r"유가|원유|WTI|브렌트"),
    "GC=F": (2.0, "금값", "금값 when:1d", r"금값|금 ?가격|금 ?시세|국제 ?금"),
    "BTC-USD": (5.0, "비트코인", "비트코인 가격 when:1d", r"비트코인"),
    "^TNX": (10.0, "미국 국채 금리", "미국 국채금리 when:1d", r"국채|금리"),
}
IND_WHY = re.compile(r"감산|증산|OPEC|오펙|재고|휴전|종전|평화|이란|이스라엘|러시아|우크라|중동|호르무즈|공급|수요|관세|연준|Fed|"
                     r"금리 ?(인하|인상|동결)|달러|지정학|합의|제재|전쟁|협상|고용|물가|CPI|PCE|ETF|규제|파월|트럼프|중국|위험 ?회피|안전자산")


def indicator_reasons(data):
    """기준 넘게 움직인 지표마다 이유가 담긴 오늘 국내 기사 제목 하나. [(부를 이름, 제목)]"""
    import dashboard as d
    out = []
    for sym, (th, name, query, must) in BIG_MOVES.items():
        q = q_of(data, sym)
        if not q:
            continue
        move = (q["last"] - q["prev"]) * 100 if sym == "^TNX" else chg(q)
        if abs(move) < th:
            continue
        heads = [n["title"] for n in sorted(d.google_news(query), key=lambda n: -n["ts"])[:15]]
        ok = [t for t in heads if re.search(must, t) and not NOISE.search(t)]
        why = next((t for t in ok if IND_WHY.search(t)), None)
        if why:
            why = re.split(r"\s*(?:⋯|…|\.{2,})\s*", why)[0]  # 묶음 기사면 첫 꼭지만
            why = re.sub(r"\s*-\s*[^-]*\d[^-]*$", "", why)  # '-WTI 4%대 하락 90달러 밑으로' 같은 등락 꼬리
            out.append((name, why))
    return out


SOX_MOVE = 2.0  # 필라델피아 반도체가 이만큼(%) 넘게 움직이면 이유 기사를 2개까지 읽는다
SOX_QUERIES = ("필라델피아 반도체 when:1d", "반도체주 급락 when:1d", "반도체주 급등 when:1d", "엔비디아 마이크론 반도체 when:1d")
SOX_WHY = re.compile(IND_WHY.pattern + r"|실적|가이던스|수출 ?통제|AI|인공지능|설비투자|메모리|HBM|D램|낸드|엔비디아|마이크론|TSMC|브로드컴|"
                     r"AMD|인텔|ASML|차익 ?실현|거품|버블|매도|투매|반등")


def sox_reasons(data):
    """필라델피아 반도체 지수가 크게 움직인 날, 이유가 담긴 오늘 국내 기사 제목 최대 2개."""
    import dashboard as d
    q = q_of(data, "^SOX")
    if not q or abs(chg(q)) < SOX_MOVE:
        return []
    heads = []
    for qu in SOX_QUERIES:
        heads += [n["title"] for n in sorted(d.google_news(qu), key=lambda n: -n["ts"])[:12]]
    ok = [re.split(r"\s*(?:⋯|…|\.{2,})\s*", t)[0] for t in heads
          if re.search(r"반도체|칩|SOX", t) and SOX_WHY.search(t) and not NOISE.search(t)
          and not re.search(r"코스피|코스닥|삼성전자|하이닉스|국내|ETF|추천|장전|시황|\d+월 ?\d+일", t)]
    return distinct(ok, seen=[data.get("headline") or ""], limit=2)


# 증시에 영향을 줄 만한 그날의 소식(유가·지정학·연준·관세·달러 등). 주제마다 한 꼭지씩, 많아야 ISSUE_N개
ISSUE_N = 10
ISSUE_QUERIES = (
    ("국제유가 when:1d", r"유가|원유|WTI|브렌트"),
    ("유조선 OR 호르무즈 OR 홍해 when:1d", r"유조선|호르무즈|홍해|선박|해협"),
    ("중동 OR 이란 OR 이스라엘 OR 우크라이나 when:1d", r"중동|이란|이스라엘|우크라|러시아|가자|휴전"),
    ("연준 OR 파월 OR 금리인하 when:1d", r"연준|Fed|파월|금리|FOMC"),
    ("관세 OR 무역협상 OR 수출통제 when:1d", r"관세|무역|수출 ?통제|제재"),
    ("달러 OR 엔화 when:1d", r"달러 ?(강세|약세|인덱스)|엔화|위안"),  # 원달러 환율은 '한국 관련 지표'에서 읽는다
    ("미국 경제지표 OR 고용 OR 물가 when:1d", r"고용|물가|CPI|PCE|소비|제조업|실업|GDP"),
    ("월가 when:1d", r"월가|투자자|헤지펀드|자금|매도|매수"),
    ("중국 경제 OR 중국 증시 when:1d", r"중국|위안|부양"),
    ("금값 OR 구리 OR 원자재 when:1d", r"금값|금 ?가격|구리|원자재|은값"),
    ("비트코인 when:1d", r"비트코인|가상자산|암호화폐"),
)
ISSUE_SKIP = re.compile(r"코스피|코스닥|특징주|추천|종목|ETF|펀드|부동산|아파트|청약|대출|카드|보험|여행|날씨|한국|국내|K-|"
                        r"이유로|가수|노래|배우|축구|\?$")
# 증시 재료로 볼 낱말(하나는 있어야 읽는다). '달러'·'이란'만 있는 기사(수출 1조 달러, 이란 사회 기사)는 빠진다
ISSUE_MARKET = re.compile(r"유가|원유|증시|주가|금리|관세|연준|해협|유조선|선박|공급|감산|증산|수출 ?통제|제재|환율|물가|고용|국채|"
                          r"전쟁|휴전|공습|피격|봉쇄|협상|합의|파업|셧다운|부채|신용등급|금값|비트코인")


def market_issues(data, already=()):
    """주제별로 오늘 국내 기사 중 증시 재료가 담긴 제목 하나씩(이미 읽은 이유와 겹치면 뺀다)."""
    import dashboard as d
    seen, out = [t for t in already if t], []
    for query, must in ISSUE_QUERIES:
        heads = [n["title"] for n in sorted(d.google_news(query), key=lambda n: -n["ts"])[:15]]
        ok = [re.split(r"\s*(?:⋯|…|\.{2,})\s*", t)[0] for t in heads
              if re.search(must, t) and ISSUE_MARKET.search(t) and not NOISE.search(t) and not ISSUE_SKIP.search(t)]
        pick = distinct(ok, seen=seen + out, limit=1)
        out += pick
        if len(out) >= ISSUE_N:
            break
    return out


def move_reason(name, c):
    """('{종목} 주가 when:1d' 국내 기사 중 주가에 영향을 줄 재료가 담긴 제목(없으면 None), 그 종목의 오늘 기사 제목들)."""
    import dashboard as d
    cutoff = datetime.now(timezone.utc).timestamp() - 20 * 3600  # 간밤 미국장(전날 22:30~06:00 KST) 무렵 기사만
    items = sorted((n for n in d.google_news(f"{name} 주가 when:1d") if n["ts"] >= cutoff), key=lambda n: -n["ts"])
    heads = [n["title"] for n in items[:12]]
    scored = sorted(((reason_score(name, t, c), -i, t) for i, t in enumerate(heads)), reverse=True)
    why = scored[0][2] if scored and scored[0][0] > 0 else None
    return why, heads


def earnings_flashes(now):
    """earnings_flash/*.json(실적 속보) 중 어제·오늘(KST) 발표분."""
    out = []
    for f in sorted((ROOT / "earnings_flash").glob("*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if j.get("day") in (f"{now:%Y-%m-%d}", f"{now - timedelta(days=1):%Y-%m-%d}") and j.get("verdict"):
            out.append(j)
    return out


def calendar_next(now):
    """market_calendar.json에서 내일(다음 평일, KST) 일정과 예상치. [(항목, 수치)]"""
    try:
        cal = json.loads((ROOT / "market_calendar.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    d = now.date() + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    ev = cal.get(f"{d:%Y-%m-%d}") or []
    ev = [ev] if isinstance(ev, str) else [str(x) for x in ev]
    try:
        from econ_values import values
    except ImportError:
        values = lambda *_: ""
    return [(e, values(d, e)) for e in ev]


def major_issue_sentences(now, limit=7):
    """major_issues.json(오늘 KST 날짜분)의 카드마다 '제목. 본문 앞 두 문장.' 시장 총평 카드는 앞의 나스닥 칸과 겹쳐 뺀다.
    지표 표(rows) 카드는 '지표 실제 ○, 예상 ○' 으로 읽는다."""
    try:
        d = json.loads((ROOT / "major_issues.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if d.get("date") != f"{now:%Y-%m-%d}":
        return []
    out = []
    for it in d.get("items", []):
        if it.get("tag") == "시장":
            continue
        title = re.sub(r"\s*[—–]\s*", ", ", it.get("title", "")).strip()
        if it.get("rows"):
            body = " ".join(f"{r.get('label', '')} 실제 {r.get('actual', '')}, 예상 {r.get('forecast', '')}." for r in it["rows"][:3])
            if it.get("note"):
                body += " " + it["note"]
        else:
            sents = re.findall(r".+?(?:다\.|요\.)(?=\s|$)", it.get("body", ""))
            body = " ".join(sents[:2]) if sents else it.get("body", "")
        body = re.sub(r"\(([A-Za-z0-9 .,&/'-]+)\)", "", body)  # 엔스케일(Nscale) -> 엔스케일
        body = re.sub(r"\s*\([^()]+\)(?=[을를이가은는의에와과로])", "", body)  # 조사가 바로 붙은 괄호는 뺀다
        body = re.sub(r"\s*\(([^()]+)\)", r", \1,", body)  # 남은 괄호는 쉼표로 풀어 읽는다
        t = f"{title}. {body}"
        t = re.sub(r"(?<![\w.])[+](\d[\d.,]*%)", r"\1 상승", t)  # +3.84% -> 3.84% 상승
        t = re.sub(r"(?<![\w.])[-\u2212](\d[\d.,]*%)", r"\1 하락", t)  # -2.91% -> 2.91% 하락
        t = re.sub(r"(?<![\w.])[-\u2212](\d)", r"마이너스 \1", t)  # -244억달러 -> 마이너스 244억달러
        out.append(re.sub(r",\s*([.,])", r"\1", speakable(t)).rstrip(".") + ".")
        if len(out) >= limit:
            break
    return out


def briefing_notes(now):
    """아침 루틴이 조사해 남긴 해설 briefing_notes/YYYY-MM-DD.txt(있을 때만)."""
    f = ROOT / "briefing_notes" / f"{now:%Y-%m-%d}.txt"
    try:
        return re.sub(r"\s+", " ", f.read_text(encoding="utf-8")).strip() or None
    except OSError:
        return None


def strong_picks(now):
    """us_strong/index.json(강세종목 리포트) 중 이번 회차에 읽을 것, 오늘 게시분 먼저·등락률 큰 순.
    - 오늘(KST) 게시분
    - 지난 회차 뒤 브리핑이 없는 날(일·월)에 올라온 미국·해외 종목: 화요일 회차에서 읽는다
      (2026-11-29(일) 게시한 앤스로픽이 어느 회차에도 안 들어갔다. 한국 종목은 퇴근길 브리핑이 읽으므로 제외)
    - podDate(KST 날짜)가 오늘인 항목: 놓친 꼭지를 정한 날 회차에 한 번 읽게 할 때"""
    try:
        idx = json.loads((ROOT / "us_strong" / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    today = now.date()
    prev = today - timedelta(days=1)
    while prev.weekday() not in (1, 2, 3, 4, 5):  # 출근길 브리핑은 화~토
        prev -= timedelta(days=1)

    def due(e):
        if e.get("date") == f"{today}" or e.get("podDate") == f"{today}":
            return True
        if "한국" in (e.get("region") or ""):
            return False
        try:
            d = date.fromisoformat(e.get("date") or "")
        except ValueError:
            return False
        return prev < d < today

    return sorted((e for e in idx if due(e)), key=lambda e: (e.get("date") != f"{today}", -(e.get("changePct") or 0)))


def strong_intro(picks, today):
    """꼭지 첫 줄. 지난 리포트가 섞이면 그렇게 말한다."""
    n_today = sum(e.get("date") == f"{today}" for e in picks)
    if n_today == len(picks):
        return f"오늘 투자노트에 올린 강세종목 리포트는 {len(picks)}종목입니다."
    if n_today:
        return f"오늘 올린 강세종목 리포트 {n_today}종목과, 지난 브리핑에서 전해 드리지 못한 리포트 {len(picks) - n_today}종목입니다."
    return f"지난 브리핑에서 전해 드리지 못한 강세종목 리포트 {len(picks)}종목입니다."


CURRENCY = {"$": "달러", "¥": "위안", "HK$": "홍콩달러", "€": "유로", "₩": "원"}


def strong_sentence(e, already=False, today=None):
    """강세종목 한 종목: '루멘텀 홀딩스, 8.2% 올라 818.10달러.' + 요점(index.json의 pod, 없으면 headline 첫 문장).
    pod는 소리 내어 읽을 2~3문장(강세 이유·핵심 숫자·다음 이벤트). 위스퍼 넘버는 넣지 않는다(공개 피드)."""
    name = NAME_SPLIT.get(e["name"], e["name"])
    name = re.sub(r"\([^)]*\)", "", name).strip()  # 유니트리(宇树科技) -> 유니트리
    where = f"{e['region'].split()[-1]}의 " if e.get("region") else ""  # '🇨🇳 중국시장' -> '중국시장의 '
    if already:  # 앞의 AI 급등락에서 등락률을 이미 읽은 종목
        s = f"앞서 전해 드린 {name}, 리포트 요점입니다."
    else:
        c = e.get("changePct") or 0
        unit = CURRENCY.get(e.get("currency", "$"), "달러")
        if "일본" in (e.get("region") or ""):  # 일본 종목도 "¥" 를 쓰므로 위안이 아니라 엔으로 읽는다
            unit = "엔"
        if e.get("price") is None:  # 섹터 묶음 리포트(예: '로봇섹터 13종목')는 가격·등락률이 없다(2026-12-25 음성 실패)
            s = f"{where}{name}." if not e.get("changePct") else f"{where}{name}, {pct(c, 1)} {updown(c)}습니다."
        else:
            s = f"{where}{name}, {pct(c, 1)} {updown(c)}고, 종가는 {num(e['price'], 0 if unit == '엔' else 2)}{unit}입니다."
    late = today is not None and e.get("date") != f"{today}"
    if late:  # 지난 리포트: 언제 올린 글이고 언제 장의 숫자인지 먼저 밝힌다
        posted = date.fromisoformat(e["date"])
        day = (e.get("market") or {}).get("day")
        when = f"{date.fromisoformat(day).month}월 {date.fromisoformat(day).day}일 장에서 " if day else ""
        s = f"{posted.month}월 {posted.day}일에 올린 {where}{name} 리포트입니다. {when}" + s[len(where) + len(name) + 2:]
    body = (late and e.get("podLate")) or e.get("pod")
    if not body:  # 홈페이지용 한 줄 요약에서 첫 문장(강세 이유)만
        body = re.split(r"\.\s", e.get("headline", ""))[0]
    body = speakable(body)
    return f"{s} {body}" + ("" if body.endswith(".") else ".")


def new_highs_names(session_day):
    """newhighs.py가 아침 발송 때 남긴 newhighs.json(같은 기준일)을 쓰고, 없으면 직접 스캔한다. 실패하면 None."""
    import newhighs
    try:
        j = json.loads(newhighs.NAMES_JSON.read_text(encoding="utf-8"))
        if j.get("asof") == f"{session_day:%Y-%m-%d}":
            return j
    except (OSError, ValueError):
        pass
    try:
        return newhighs.scan_names()
    except Exception as e:
        print("신고가 스캔 실패:", type(e).__name__, e, file=sys.stderr)
        return None


# ---------- 음성 ----------
# 내 목소리(ElevenLabs 음성 복제): Secrets에 ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID가 있으면 이걸 먼저 쓰고,
# 없거나 실패하면 기본 음성(edge-tts)으로 만든다. 출력은 둘 다 고정 비트레이트 MP3라 크기로 길이를 계산한다.
ELEVEN_MODEL = "eleven_multilingual_v2"  # 한국어 지원 모델. Secret/환경변수 ELEVENLABS_MODEL로 바꿀 수 있다
ELEVEN_FORMAT, ELEVEN_KBPS = "mp3_44100_64", 64
EDGE_KBPS = 48


def eleven_tts(text, path):
    key, voice = load_env("ELEVENLABS_API_KEY"), load_env("ELEVENLABS_VOICE_ID")
    if not key or not voice:
        return False
    body = json.dumps(dict(text=text, model_id=load_env("ELEVENLABS_MODEL") or ELEVEN_MODEL,
                           voice_settings=dict(stability=0.5, similarity_boost=0.85, style=0.0,
                                               use_speaker_boost=True))).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice)}?output_format={ELEVEN_FORMAT}",
        body, {"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            path.write_bytes(r.read())
    except urllib.error.HTTPError as e:  # 키가 틀렸거나(401) 이번 달 글자 수를 다 썼을 때(401/429) 등
        print("내 목소리(ElevenLabs) 실패:", e.code, e.read()[:300].decode("utf-8", "replace"), file=sys.stderr)
        return False
    except Exception as e:
        print("내 목소리(ElevenLabs) 실패:", type(e).__name__, file=sys.stderr)
        return False
    return path.stat().st_size > 10000


SILENCE = ROOT / "assets" / "silence_0.5s.mp3"  # edge-tts 출력과 같은 24kHz·48kbps 모노 MP3


async def _edge(text, path):
    """원고를 PAUSE 기준으로 나눠 따로 읽히고, 사이에 무음(쉼표 개수 x 0.5초)을 이어 붙인다.
    (edge-tts는 SSML 쉼 태그를 받지 않는다. 같은 형식의 MP3 프레임이라 이어 붙여도 정상 재생된다)"""
    import edge_tts
    silence = SILENCE.read_bytes() if SILENCE.exists() else b""
    buf = bytearray()
    for piece in re.split(f"({PAUSE}+|{SLOW}[^{SLOW_END}]*{SLOW_END})", text):
        if piece.startswith(PAUSE):
            if buf:
                buf += silence * len(piece)
            continue
        slow = piece.startswith(SLOW)
        piece = piece.strip(SLOW + SLOW_END).strip()
        if not piece:
            continue
        tmp = path.with_suffix(".part.mp3")
        await edge_tts.Communicate(piece, VOICE, rate=SLOW_RATE if slow else RATE, pitch=PITCH).save(str(tmp))
        buf += tmp.read_bytes()
        tmp.unlink(missing_ok=True)
    path.write_bytes(bytes(buf))


def synth(text, path, attempts=3):
    """음성 파일을 만들고 비트레이트(kbps)를 돌려준다. 실패하면 None."""
    for a, b in NAME_SPLIT.items():
        text = text.replace(a, b)
    for pat, b in SOUND:
        text = re.sub(pat, b, text)
    if eleven_tts(re.sub(f"{PAUSE}+", "\n\n", text).replace(SLOW, "").replace(SLOW_END, ""), path):
        print("음성: 내 목소리(ElevenLabs)")
        return ELEVEN_KBPS
    for i in range(attempts):
        try:
            asyncio.run(_edge(text, path))
            if path.exists() and path.stat().st_size > 10000:
                print(f"음성: 기본 음성({VOICE})")
                return EDGE_KBPS
        except Exception as e:
            print(f"TTS 실패({i + 1}/{attempts}):", type(e).__name__, e, file=sys.stderr)
    return None


def mp3_seconds(path, kbps):
    return round(path.stat().st_size * 8 / (kbps * 1000))


# ---------- 팟캐스트 피드 ----------
def update_feed(pod, mp3, text, now, kbps):
    ep_dir = pod / "episodes"
    ep_dir.mkdir(parents=True, exist_ok=True)
    # 파일명·제목·guid를 회차마다 다르게 한다. 팟캐스트 앱(AntennaPod 등)은 주소나 제목이 같으면
    # 같은 회차로 보고 예전에 받은 파일을 계속 틀기 때문이다.
    name = f"{now:%Y-%m-%d-%H%M}.mp3"
    shutil.copyfile(mp3, ep_dir / name)
    meta_p = pod / "episodes.json"
    try:
        eps = json.loads(meta_p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        eps = []
    wd = "월화수목금토일"[now.weekday()]
    title = f"{now.month}/{now.day}({wd}) 미국 증시 브리핑"
    same_day = [e for e in eps if e["file"].startswith(f"{now:%Y-%m-%d}")]
    if same_day:  # 같은 날 다시 만들면 앞의 것을 지우고 새 회차로 바꿔 끼운다
        title += f" ({now:%H:%M} 업데이트)"
        for e in same_day:
            if e["file"] != name:
                (ep_dir / e["file"]).unlink(missing_ok=True)
        eps = [e for e in eps if e not in same_day]
    eps.append(dict(file=name, title=title, pub=now.isoformat(),
                    bytes=(ep_dir / name).stat().st_size, secs=mp3_seconds(ep_dir / name, kbps),
                    desc=text.split("\n")[1] if "\n" in text else text,
                    guid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{name}@{now.isoformat()}"))))
    eps.sort(key=lambda e: e["pub"], reverse=True)
    for old in eps[KEEP:]:
        (ep_dir / old["file"]).unlink(missing_ok=True)
    eps = eps[:KEEP]
    meta_p.write_text(json.dumps(eps, ensure_ascii=False, indent=1), encoding="utf-8")

    items = "".join(f'''
  <item>
   <title>{escape(e["title"])}</title>
   <description>{escape(e["desc"])}</description>
   <pubDate>{format_datetime(datetime.fromisoformat(e["pub"]))}</pubDate>
   <guid isPermaLink="false">{e["guid"]}</guid>
   <enclosure url="{SITE}/podcast/episodes/{e["file"]}" length="{e["bytes"]}" type="audio/mpeg"/>
   <itunes:duration>{e["secs"]}</itunes:duration>
  </item>''' for e in eps)
    feed = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>{SHOW_TITLE}</title>
  <link>{SITE}/</link>
  <atom:link href="{FEED_URL}" rel="self" type="application/rss+xml"/>
  <language>ko-kr</language>
  <description>평일 아침 7시, 나스닥·주요 지표·AI 기업 급등락·전일 강세종목·52주 신고가를 음성으로 짚어 드립니다. 투자 판단의 참고용입니다.</description>
  <itunes:author>market-dashboard</itunes:author>
  <itunes:explicit>false</itunes:explicit>
  <itunes:image href="https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/main/assets/pod-morning.png"/>
  <image><url>https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/main/assets/pod-morning.png</url><title>{SHOW_TITLE}</title><link>https://sunbong-oh.github.io/market-dashboard/</link></image>
  <itunes:block>Yes</itunes:block>
  <lastBuildDate>{format_datetime(now)}</lastBuildDate>{items}
 </channel>
</rss>
'''
    (pod / "feed.xml").write_text(feed, encoding="utf-8")
    print(f"피드 갱신: {len(eps)}회차, 최신 {name}")


# ---------- 텔레그램 ----------
def send_audio(mp3, title):
    from dashboard import split_targets
    token, chat = load_env("TELEGRAM_BOT_TOKEN"), load_env("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("텔레그램 설정 없음 -> 음성 발송 건너뜀", file=sys.stderr)
        return
    for target in split_targets(chat):
        bnd = uuid.uuid4().hex
        body = b""
        for k, v in (("chat_id", target), ("title", title), ("performer", SHOW_TITLE)):
            body += f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        body += (f'--{bnd}\r\nContent-Disposition: form-data; name="audio"; filename="{mp3.name}"\r\n'
                 f'Content-Type: audio/mpeg\r\n\r\n').encode() + mp3.read_bytes() + f"\r\n--{bnd}--\r\n".encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendAudio", body,
                                     {"Content-Type": f"multipart/form-data; boundary={bnd}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                ok = json.loads(r.read()).get("ok", False)
        except Exception as e:  # 토큰이 URL에 있어 예외 메시지는 출력하지 않는다
            print("텔레그램 음성 발송 실패:", target, type(e).__name__, getattr(e, "code", ""), file=sys.stderr)
            ok = False
        print(f"텔레그램 음성 발송 {'완료' if ok else '실패'}: {target}")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    now = datetime.fromisoformat(data["now"])
    sday = date.fromisoformat(data["session_day"])
    try:
        data["ai_movers"] = None if data.get("us_closed") else ai_movers(sday)
    except Exception as e:  # 이 칸이 빠져도 나머지 브리핑은 나간다
        print("AI 급등락 실패:", type(e).__name__, e, file=sys.stderr)
    data["new_highs"] = new_highs_names(sday)
    data["theme"] = theme(data.get("ai_movers") or [])
    data["flashes"] = earnings_flashes(now)
    data["cal_tomorrow"] = calendar_next(now)
    data["notes"] = briefing_notes(now)
    data["major"] = major_issue_sentences(now)
    data["strong"] = strong_picks(now)
    try:
        data["ind_reasons"] = indicator_reasons(data)
    except Exception as e:
        print("지표 이유 실패:", type(e).__name__, e, file=sys.stderr)
    try:
        data["sectors"] = sector_moves(sday)
    except Exception as e:
        print("업종 등락 실패:", type(e).__name__, e, file=sys.stderr)
    try:
        data["sox_reasons"] = sox_reasons(data)
    except Exception as e:
        print("반도체 이유 실패:", type(e).__name__, e, file=sys.stderr)
    try:  # 이미 읽는 이유(나스닥 대표 기사·지표 이유·반도체 이유)와 겹치지 않는 소식만
        data["issues"] = market_issues(data, [data.get("headline") or ""] + [w for _, w in data.get("ind_reasons") or []]
                                       + (data.get("sox_reasons") or []))
    except Exception as e:
        print("증시 소식 실패:", type(e).__name__, e, file=sys.stderr)
    text = build_script(data)
    # 검사기: 실제 시세와 반대 방향 기사·검증 에이전트가 빼라고 한 문장을 빼고 기록한다(briefing_check.py)
    import briefing_check
    fixes = briefing_check.load_fixes(now)
    try:
        text, check_log = briefing_check.check(text, data, fixes)
        check_log += briefing_check.check_issues(now, data)
    except Exception as e:  # 검사가 실패해도 음성은 만든다
        print("원고 검사 실패:", type(e).__name__, e, file=sys.stderr)
        check_log = [{"kind": "검사 실패", "text": type(e).__name__, "why": str(e)[:200]}]
    for x in check_log:
        print("검사:", x["kind"], "|", x["text"][:80], "|", x["why"])
    plain = re.sub(f"{PAUSE}+", " ", text).replace(SLOW, "").replace(SLOW_END, "").replace(" \n", "\n").strip()  # 피드 설명·원고 파일용
    TXT.write_text(plain, encoding="utf-8")
    print(f"원고 {len(plain)}자 (약 {len(plain) / CPM + text.count(PAUSE) * 0.5 / 60:.1f}분)\n" + text)
    if "--text-only" in sys.argv:
        return
    kbps = synth(text, MP3)
    if not kbps:
        sys.exit("음성 생성 실패")
    secs = mp3_seconds(MP3, kbps)
    print(f"음성 생성: {MP3} ({MP3.stat().st_size // 1024}KB, 약 {secs // 60}분 {secs % 60}초)")
    if "--pod" in sys.argv:
        pod = Path(sys.argv[sys.argv.index("--pod") + 1])
        update_feed(pod, MP3, plain, now, kbps)
        briefing_check.save(pod, now, plain, check_log, fixes)
    if "--notify" in sys.argv:
        send_audio(MP3, f"{now.month}/{now.day} 출근길 미국 증시 브리핑")


if __name__ == "__main__":
    main()
