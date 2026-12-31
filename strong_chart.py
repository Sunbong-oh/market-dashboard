#!/usr/bin/env python3
"""홈 '전일 강세종목' 카드 안의 작은 일봉 차트 (사용자 지시 2026-12-31).

사이트를 만들 때 홈에 떠 있는 종목만 일봉을 받아 그린다. 강세 기준일(index.json market.day)까지만 그려서
카드의 가격·등락률과 차트 끝이 늘 맞는다. 기준일 종가가 카드 가격과 2% 넘게 다르거나 못 받으면 차트를 넣지 않는다.
자료: Yahoo Finance 일봉 → 안 되면 한국 종목만 네이버 증권 일봉(시간외 가격이 섞여 기준일 종가는 카드 가격으로 맞춤).
"""
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0"}
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d"
NAVER = "https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=260&requestType=0"
BARS = 62        # 보여 줄 거래일 수(약 3개월)
MIN_SLOTS = 40   # 갓 상장한 종목도 봉이 너무 굵어지지 않게
MAS = ((20, "ma"), (60, "ma60"))  # 이동평균선: 20일 노랑, 60일 글자색(먹색, 어두운 화면에선 흰색)
W, PH, GAP, VH = 1000, 118, 8, 34  # 그림 안쪽 좌표: 가로, 가격 칸, 간격, 거래량 칸
H = PH + GAP + VH

CSS = """
.st .sc{margin:10px 0 8px}
.st .sc-h{display:flex;flex-wrap:wrap;column-gap:12px;font-size:12px;font-weight:700;color:var(--muted)}
.st .sc-h i{display:inline-block;width:14px;height:0;border-top:2px solid #F2A900;vertical-align:middle;margin-right:4px}.st .sc-h i.ma60{border-color:var(--text)}
.st .sc-b{position:relative;height:170px;margin:4px 52px 18px 0}
.st .sc-b svg{position:absolute;inset:0;width:100%;height:100%;display:block;overflow:visible}
.st .sc-b line,.st .sc-b polyline{vector-effect:non-scaling-stroke;fill:none}
.st .sc-b .g{stroke:var(--line);stroke-width:1}.st .sc-b .ma{stroke:#F2A900;stroke-width:2}.st .sc-b .ma60{stroke:var(--text);stroke-width:2}
.st .sc-b .u{stroke:var(--up);stroke-width:1}.st .sc-b .d{stroke:var(--down);stroke-width:1}
.st .sc-b rect.u{fill:var(--up);stroke:none}.st .sc-b rect.d{fill:var(--down);stroke:none}.st .sc-b .v{opacity:.45}
.st .sc-b span{position:absolute;font-size:11px;line-height:14px;color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.st .sc-b .y{left:100%;padding-left:6px;transform:translateY(-50%)}.st .sc-b .x{top:100%;padding-top:3px;transform:translateX(-50%)}
"""


def symbol(it):
    """index.json 항목 → 야후 심볼. 모르는 모양이면 None."""
    t, ex, rg = str(it.get("ticker") or ""), it.get("exchange") or "", it.get("region") or ""
    if "한국" in rg:
        return t + (".KQ" if "KOSDAQ" in ex else ".KS") if re.fullmatch(r"[0-9A-Z]{6}", t) else None
    if "중국" in rg:
        return t + (".SS" if t[0] == "6" else ".SZ") if re.fullmatch(r"\d{6}", t) else None
    if "홍콩" in rg:
        return t.zfill(4) + ".HK" if t.isdigit() else None
    if "일본" in rg:
        return t + ".T" if re.fullmatch(r"[0-9A-Z]{4}", t) else None
    return t.replace(".", "-") if not rg and re.fullmatch(r"[A-Z.\-]+", t) else None


def _get(url):
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
                return r.read()
        except Exception:
            if i:
                raise


def _yahoo(sym):
    r = json.loads(_get(YAHOO.format(sym=urllib.parse.quote(sym))))["chart"]["result"][0]
    q, off, out = r["indicators"]["quote"][0], r["meta"]["gmtoffset"], []
    for i, t in enumerate(r["timestamp"]):
        o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
        if None not in (o, h, l, c):
            out.append((datetime.fromtimestamp(t + off, timezone.utc).strftime("%Y-%m-%d"), o, h, l, c, q["volume"][i] or 0))
    return out


def _naver(code):
    out = []
    for s in re.findall(r'<item data="([^"]+)"', _get(NAVER.format(code=code)).decode("euc-kr", "replace")):
        d, *v = s.split("|")
        o, h, l, c, vol = map(float, v)
        if o:  # 거래정지일은 시가 0
            out.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", o, h, l, c, vol))
    return out


def load(it):
    """(일봉 목록, 출처 이름). 기준일 종가가 카드 가격과 맞는 자료만 쓴다."""
    sym, price = symbol(it), it.get("price")
    if not sym or not price:
        return [], ""
    day = (it.get("market") or {}).get("day") or it["date"]
    src = [(_yahoo, sym, "Yahoo Finance")]
    if "한국" in (it.get("region") or ""):
        src.append((_naver, it["ticker"], "네이버 증권"))
    for fn, key, name in src:
        try:
            bars = [b for b in fn(key) if b[0] <= day]
        except Exception as e:
            print(f"strong_chart {sym} {name}: {e}")
            continue
        if len(bars) >= 5 and bars[-1][0] == day and abs(bars[-1][4] / price - 1) <= .02:
            d, o, h, l, _, v = bars[-1]
            bars[-1] = (d, o, h, l, float(price), v)
            # 원자료에 시가·종가가 고가·저가 밖인 날이 가끔 있다
            return [(d, o, max(o, h, l, c), min(o, h, l, c), c, v) for d, o, h, l, c, v in bars], name
        print(f"strong_chart {sym} {name}: 기준일 {day} 종가가 카드 가격 {price} 과 맞지 않음 {bars[-1:]}")
    return [], ""


def _ticks(lo, hi):
    """가격 눈금 2~4개 (1·2·2.5·5 간격)."""
    raw, p = (hi - lo) / 3, 1.0
    while p > raw:
        p /= 10
    while p * 10 <= raw:
        p *= 10
    step = next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= raw)
    k, out = int(lo / step), []
    while k * step <= hi:
        if k * step >= lo:
            out.append(k * step)
        k += 1
    return out, step


def card(it):
    """카드에 넣을 차트 HTML. 자료가 없으면 빈 문자열."""
    allb, name = load(it)
    if not allb:
        return ""
    bars, first = allb[-BARS:], max(0, len(allb) - BARS)
    cl = [b[4] for b in allb]
    mas = [(n, k, [(i - first, sum(cl[i - n + 1:i + 1]) / n) for i in range(max(first, n - 1), len(allb))]) for n, k in MAS]
    mas = [m for m in mas if len(m[2]) > 1]  # 갓 상장해 날짜가 모자라면 그 선은 뺀다
    mv = [v for *_, pts in mas for _, v in pts]
    lo = min([b[3] for b in bars] + mv)
    hi = max([b[2] for b in bars] + mv)
    pad = (hi - lo) * .04 or hi * .01
    lo, hi = lo - pad, hi + pad
    vmax = max(b[5] for b in bars) or 1
    sw = W / max(len(bars), MIN_SLOTS)
    x = lambda i: (i + .5) * sw
    y = lambda p: (hi - p) / (hi - lo) * PH
    bw = sw * .68
    g, lab = [], []
    ticks, step = _ticks(lo, hi)
    dp = 0 if step >= 1 else 1 if step >= .1 and abs(step * 10 % 1) < 1e-9 else 2
    for t in ticks:
        g.append(f'<line class="g" x1="0" x2="{W}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
        lab.append(f'<span class="y" style="top:{y(t) / H * 100:.1f}%">{t:,.{dp}f}</span>')
    for i, (d, o, h, l, c, v) in enumerate(bars):
        k, a, b = ("u" if c >= o else "d"), y(max(o, c)), y(min(o, c))
        g.append(f'<line class="{k}" x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{y(h):.1f}" y2="{y(l):.1f}"/>'
                 f'<rect class="{k}" x="{x(i) - bw / 2:.1f}" y="{a:.1f}" width="{bw:.1f}" height="{max(b - a, .8):.1f}"/>'
                 f'<rect class="v {k}" x="{x(i) - bw / 2:.1f}" y="{H - v / vmax * VH:.1f}" width="{bw:.1f}" height="{v / vmax * VH:.1f}"/>')
        if i and d[:7] != bars[i - 1][0][:7] and 3 <= x(i) / W * 100 <= 97:
            lab.append(f'<span class="x" style="left:{x(i) / W * 100:.1f}%">{int(d[5:7])}월</span>')
    for _, k, pts in reversed(mas):
        g.append(f'<polyline class="{k}" points="' + " ".join(f"{x(i):.1f},{y(m):.1f}" for i, m in pts) + '"/>')
    md = f"{int(bars[-1][0][5:7])}/{int(bars[-1][0][8:])}"
    span = "최근 3개월 일봉" if len(allb) > BARS - 5 else "상장 후 일봉"
    return (f'<div class="sc"><div class="sc-h"><span>{span}·거래량</span>'
            + "".join(f'<span><i class="{k}"></i>{n}일선</span>' for n, k, _ in mas)
            + f'<span>{md} 종가까지 · {name}</span></div><div class="sc-b">'
            f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="{md}까지 {span}과 거래량">{"".join(g)}</svg>'
            f'{"".join(lab)}</div></div>')
