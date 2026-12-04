"""모닝 브리프 쇼츠 영상(세로 1080x1920, 약 1분): 오전 데일리 자료(briefing.json)로 KB 스타일 장면을 그리고
문장마다 음성을 입혀 MP4 를 만든다. 숫자는 데일리 자료 그대로 쓰고 AI 가 만든 그림·숫자는 쓰지 않는다.

실행: python brief_video.py [--out brief_short.mp4] [--keep]
  필요: ffmpeg, node + playwright(크로미움), Noto Sans KR(fontsource 폴더: 환경변수 FONT_DIR 또는 _fonts/package)
  음성: briefing.synth(ElevenLabs → edge-tts). 둘 다 안 되면 gTTS(구글 번역 음성, 시험용).
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, date
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import briefing as B  # noqa: E402

W, H = 1080, 1920
FPS = 30
GAP, SCENE_GAP = 0.25, 0.45  # 문장 사이, 장면 끝 쉼(초)
UP, DOWN = "#D93A3A", "#2F6BD6"  # 한국식: 오르면 빨강, 내리면 파랑
WD = "월화수목금토일"
SITE_NAME = "Brian's 투자노트"
SITE_SPOKEN = "브라이언스 투자노트"


# ---------- 숫자 ----------
def q(data, sym):
    return B.q_of(data, sym)


def chg(x):
    return B.chg(x) if x else None


def sign(v, d=2):
    if round(v, d) == 0:
        return f"{0:.{d}f}%"
    return f"{'+' if v > 0 else ''}{v:.{d}f}%"


def color(v):
    return UP if v > 0.005 else DOWN if v < -0.005 else "#6B665D"


def word(v, up="올랐", down="내렸"):
    return up if v > 0.005 else down if v < -0.005 else "보합이었"


def esc(t):
    return html.escape(str(t))


# ---------- 장면(원고 + 화면) ----------
def scenes(data):
    now = datetime.fromisoformat(data["now"])
    sday = date.fromisoformat(data["session_day"])
    md = f"{now.month}/{now.day}({WD[now.weekday()]})"
    src_px = f"자료: Yahoo Finance {sday.month}/{sday.day} 미국장 종가"
    out = []

    # 1) 표지: 지수 KEY DATA
    rows = []
    for sym, name in (("^IXIC", "나스닥"), ("^GSPC", "S&P500"), ("^DJI", "다우"), ("^SOX", "필라델피아 반도체")):
        x = q(data, sym)
        if x:
            rows.append((name, x["last"], chg(x)))
    say = [f"{now.month}월 {now.day}일 {WD[now.weekday()]}요일, 미국 증시 1분 요약입니다."]
    if rows:
        nas = rows[0]
        parts = [f"{nas[0]}{B.josa(nas[0])} {abs(nas[2]):.2f}% {word(nas[2], '오른', '내린')} {B.man_unit(nas[1])}"]
        parts += [f"{n}{B.josa(n)} {abs(c):.2f}% {word(c)}고" for n, _, c in rows[1:3]]
        say.append(", ".join(parts).rstrip("고") + "습니다.")
    nw = (q(data, "^IXIC") or {}).get("w1")
    out.append(dict(kind="cover", title=f"{now.month}월 {now.day}일 미국 증시", rows=rows, say=say, nas_w=nw,
                    sub=f"{sday.month}/{sday.day}({WD[sday.weekday()]}) 뉴욕 마감 기준", src=src_px, label="1분 요약"))

    # 2) 오늘의 이슈: 마감 기사 제목(이유)
    reasons = [B.cleanup_recap(data["headline"])] if data.get("headline") else []
    more = [B.cleanup_recap(t) for t in data.get("news") or []
            if B.IND_WHY.search(t) or re.search(r"차익 ?실현|관세|실적|반도체|AI|금리|유가", t)]
    more = [t for t in more if t and not re.search(r"코스피|코스닥|ETF|국내|한국|기업주식정보|\d+%", t)]
    reasons += B.distinct(more, seen=reasons, limit=2)
    reasons = [r for r in reasons if r][:3]
    if reasons:
        say = [f"시장을 움직인 소식은, {B.speakable(reasons[0])}."]
        if len(reasons) > 1:
            say.append(f"또, {B.speakable(reasons[1])}.")
        out.append(dict(kind="news", title="오늘의 이슈", items=reasons, say=say,
                        src="자료: 연합뉴스 등 뉴욕증시 마감 기사 제목", label="이슈"))

    # 3) 반도체 + 빅테크
    sox = q(data, "^SOX")
    big = [(n, B.AI_ALL[s]) for s, n in B.BIGTECH if s in B.AI_ALL]
    if sox or big:
        say = []
        if sox:
            c = chg(sox)
            say.append(f"필라델피아 반도체 지수는 {abs(c):.2f}% {word(c)}습니다.")
        if big:
            srt = sorted(big, key=lambda x: -x[1])
            top = [f"{n} {abs(c):.1f}%" for n, c in srt[:2] if c >= 0.05]
            bot = [f"{n} {abs(c):.1f}%" for n, c in srt[::-1][:1] if c <= -0.05]
            line = "빅테크에서는 "
            if top:
                line += ", ".join(top) + " 올랐고"
            if bot:
                line += (", " if top else "") + ", ".join(bot) + " 내렸"
            say.append(line.rstrip("고") + "습니다." if (top or bot) else "빅테크는 대체로 보합이었습니다.")
        out.append(dict(kind="semi", title="반도체 · 빅테크", sox=(sox["last"], chg(sox)) if sox else None,
                        bars=sorted(big, key=lambda x: -x[1]), say=say, src=src_px, label="업종"))

    # 4) 급등락 종목(AI 기업 5% 이상)
    movers = sorted(data.get("ai_movers") or [], key=lambda m: -abs(m["chg"]))[:4]
    if movers:
        names = ", ".join(f"{B.spoken_co(m['name'])} {abs(m['chg']):.1f}% {'급등' if m['chg'] > 0 else '급락'}"
                          for m in movers[:3])
        say = [f"{B.AI_MOVE:.0f}% 넘게 움직인 AI 종목은 {names}입니다."]
        if movers[0].get("why"):
            say.append(f"{B.spoken_co(movers[0]['name'])} 관련 기사는, {B.speakable(movers[0]['why'])}.")
        out.append(dict(kind="movers", title="AI 기업 급등락", movers=movers, say=say,
                        src=src_px + " · 기사 제목", label="종목"))

    # 5) 지표 · 심리
    tiles = []
    t = q(data, "^TNX")
    if t:
        bp = (t["last"] - t["prev"]) * 100
        tiles.append(("미국 10년물", f"{t['last']:.2f}%", (f"{bp:+.0f}bp" if round(bp) else "0bp"), color(bp)))
    for sym, name, fmt in (("DX-Y.NYB", "달러 인덱스", "{:.2f}"), ("CL=F", "WTI 유가", "${:.2f}"), ("GC=F", "금", "${:,.0f}"),
                           ("^VIX", "VIX 변동성", "{:.2f}")):
        x = q(data, sym)
        if x:
            tiles.append((name, fmt.format(x["last"]), sign(chg(x)), color(chg(x))))
    fg = data.get("fear_greed") or {}
    if tiles or fg.get("score") is not None:
        say = []
        if t:
            dx = q(data, "DX-Y.NYB")
            say.append(f"미국 10년물 금리는 {t['last']:.2f}%" + (f", 달러 인덱스는 {dx['last']:.2f}입니다." if dx else "입니다."))
        v = q(data, "^VIX")
        show, line = [], []
        if v:
            show.append(f"VIX는 {v['last']:.2f}")
            line.append(f"빅스는 {v['last']:.2f}")
        if fg.get("score") is not None:
            show.append(f"CNN 공포·탐욕 지수는 {round(fg['score'])}로 {fg.get('rating') or ''}")
            line.append(f"시엔엔 공포 탐욕 지수는 {round(fg['score'])}로 {fg.get('rating') or ''}")
        if line:
            say.append((", ".join(show) + "입니다.", ", ".join(line) + "입니다."))
        out.append(dict(kind="ind", title="지표 · 투자 심리", tiles=tiles, fg=fg, say=say,
                        src="자료: Yahoo Finance, CNN 공포·탐욕 지수", label="지표"))

    # 6) 한국 증시 관전 포인트
    kr = [k for k in data.get("kr") or [] if k][:3]
    if kr:
        out.append(dict(kind="kr", title="오늘 한국 증시 관전 포인트", items=kr,
                        say=[f"오늘 한국 증시 관전 포인트는, {B.speakable(kr[0])}."],
                        src="자료: 국내 경제 기사 제목", label="한국"))

    # 7) 마무리
    out.append(dict(kind="end", title="더 자세한 내용은", say=[(f"자세한 내용은 {SITE_NAME} 홈페이지에서 확인하세요.", f"자세한 내용은 {SITE_SPOKEN} 홈페이지에서 확인하세요.")],
                    src="본 영상은 정보 제공용이며 투자 권유가 아닙니다", label="끝"))
    for s in out:
        s["md"] = md
    return out


# ---------- 화면(HTML) ----------
CSS = """
@font-face{font-family:NK;font-weight:400;src:url(FONT/noto-sans-kr-korean-400-normal.woff2)}
@font-face{font-family:NK;font-weight:700;src:url(FONT/noto-sans-kr-korean-700-normal.woff2)}
@font-face{font-family:NK;font-weight:900;src:url(FONT/noto-sans-kr-korean-900-normal.woff2)}
@font-face{font-family:NL;font-weight:400;src:url(FONT/noto-sans-kr-latin-400-normal.woff2)}
@font-face{font-family:NL;font-weight:700;src:url(FONT/noto-sans-kr-latin-700-normal.woff2)}
@font-face{font-family:NL;font-weight:900;src:url(FONT/noto-sans-kr-latin-900-normal.woff2)}
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;background:#FAF8F3;font-family:NL,NK,sans-serif;color:#3D3A35;position:relative;overflow:hidden}
.band{position:absolute;top:0;left:0;right:0;height:16px;background:#F2A900}
.hd{position:absolute;top:56px;left:64px;right:64px;display:flex;justify-content:space-between;align-items:center}
.brand{font-weight:900;font-size:38px}.brand small{display:block;font-weight:700;font-size:26px;color:#6B665D;margin-top:4px}
.chip{background:#3D3A35;color:#fff;font-weight:700;font-size:30px;padding:12px 26px;border-radius:40px}
.chip b{color:#F2A900;margin-right:10px}
.tt{position:absolute;top:250px;left:64px;right:64px;border-left:16px solid #F2A900;padding-left:28px}
.tt .lb{font-size:30px;font-weight:700;color:#6B665D}.tt h1{font-size:72px;font-weight:900;line-height:1.15;margin-top:6px}
.bd{position:absolute;top:450px;left:64px;right:64px;height:760px}
.sub{font-size:32px;font-weight:700;color:#6B665D;margin-bottom:22px}
.wk{margin-top:26px;font-size:38px;font-weight:700;text-align:center}
.cap{position:absolute;top:1245px;left:48px;right:48px;min-height:220px;background:#3D3A35;color:#fff;border-radius:28px;
 padding:34px 40px;font-size:46px;font-weight:700;line-height:1.42;display:flex;align-items:center}
.cap.sm{font-size:41px}
.cap span{display:block}
.pf{position:absolute;top:1500px;left:64px;right:64px;display:flex;justify-content:space-between;font-size:26px;color:#6B665D;
 border-top:2px solid #E6E0D2;padding-top:16px}
.kd{background:#3D3A35;color:#fff;border-radius:24px;padding:22px 40px}
.kd .h{color:#F2A900;font-weight:900;font-size:30px;letter-spacing:2px;margin:8px 0 6px}
.kd .r{display:flex;justify-content:space-between;align-items:baseline;padding:20px 0;border-top:2px solid #57534B}
.kd .r:first-of-type{border-top:0}
.kd .n{font-size:40px;font-weight:700}.kd .v{font-size:36px;color:#ddd;margin-left:auto;margin-right:30px}
.kd .c{font-size:52px;font-weight:900;min-width:230px;text-align:right}
.li{display:flex;gap:26px;align-items:flex-start;margin-bottom:34px;font-size:44px;font-weight:700;line-height:1.38}
.li:before{content:"";flex:0 0 26px;height:26px;background:#F2A900;margin-top:16px}
.li.first{background:#FBE7B0;border-radius:20px;padding:26px 30px;font-size:48px}
.big{display:flex;justify-content:space-between;align-items:center;background:#fff;border:2px solid #E6E0D2;border-radius:24px;padding:24px 36px;margin-bottom:26px}
.big .n{font-size:38px;font-weight:700}.big .c{font-size:64px;font-weight:900}
.bar{display:flex;align-items:center;height:56px;margin-bottom:12px;font-size:32px;font-weight:700}
.bar .n{width:250px}.bar .t{flex:1;position:relative;height:100%}
.bar .t i{position:absolute;top:8px;bottom:8px;border-radius:6px}.bar .t .z{position:absolute;top:0;bottom:0;left:50%;width:3px;background:#C9C1AE}
.bar .c{width:150px;text-align:right}
.mv{display:flex;align-items:center;background:#fff;border:2px solid #E6E0D2;border-left:14px solid;border-radius:20px;padding:22px 30px;margin-bottom:22px}
.mv .n{font-size:44px;font-weight:900}.mv .s{font-size:28px;color:#6B665D;margin-left:16px}.mv .c{margin-left:auto;font-size:58px;font-weight:900}
.gr{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.tl{background:#fff;border:2px solid #E6E0D2;border-radius:20px;padding:16px 26px}
.tl .n{font-size:30px;color:#6B665D;font-weight:700}.tl .v{font-size:44px;font-weight:900;margin-top:4px}.tl .c{font-size:30px;font-weight:700}
.fg{background:#3D3A35;color:#fff;border-radius:20px;padding:16px 26px}
.fg .n{font-size:30px;color:#F2A900;font-weight:700}.fg .row{display:flex;align-items:baseline;gap:16px;margin:2px 0 10px}
.fg .v{font-size:44px;font-weight:900}.fg .r{font-size:30px}
.fg .g{height:22px;border-radius:11px;background:linear-gradient(90deg,#2F6BD6,#E6E0D2 50%,#D93A3A);position:relative}
.fg .g i{position:absolute;top:-10px;width:8px;height:42px;background:#F2A900;border-radius:4px}
.end{text-align:center;padding-top:40px}.end .u{font-size:44px;font-weight:900;margin:26px 0}
.end .m{font-size:34px;color:#6B665D;line-height:1.6}
.end .d{margin-top:60px;font-size:27px;color:#6B665D;line-height:1.6;text-align:left;background:#fff;border:2px solid #E6E0D2;border-radius:20px;padding:24px 30px}
"""


def body_html(s):
    k = s["kind"]
    if k == "cover":
        rows = "".join(f'<div class="r"><span class="n">{esc(n)}</span><span class="v">{v:,.2f}</span>'
                       f'<span class="c" style="color:{color(c)}">{sign(c)}</span></div>' for n, v, c in s["rows"])
        wk = (f'<div class="wk">나스닥 최근 1주 <b style="color:{color(s["nas_w"])}">{sign(s["nas_w"], 1)}</b></div>'
              if s.get("nas_w") is not None else "")
        return f'<div class="sub">{esc(s["sub"])}</div><div class="kd"><div class="h">KEY DATA</div>{rows}</div>{wk}'
    if k in ("news", "kr"):
        return "".join(f'<div class="li{" first" if i == 0 else ""}">{esc(t)}</div>' for i, t in enumerate(s["items"]))
    if k == "semi":
        h = ""
        if s["sox"]:
            v, c = s["sox"]
            h += (f'<div class="big"><span class="n">필라델피아 반도체<br><small style="font-size:30px;color:#6B665D">{v:,.2f}</small></span>'
                  f'<span class="c" style="color:{color(c)}">{sign(c)}</span></div>')
        if s["bars"]:
            m = max(abs(c) for _, c in s["bars"]) or 1
            for n, c in s["bars"]:
                w = abs(c) / m * 48
                pos = f"left:50%;width:{w}%" if c >= 0 else f"right:50%;width:{w}%"
                h += (f'<div class="bar"><span class="n">{esc(n)}</span><span class="t"><span class="z"></span>'
                      f'<i style="{pos};background:{color(c)}"></i></span><span class="c" style="color:{color(c)}">{sign(c, 1)}</span></div>')
        return h
    if k == "movers":
        return "".join(f'<div class="mv" style="border-left-color:{color(m["chg"])}"><span class="n">{esc(m["name"])}</span>'
                       f'<span class="s">{esc(m.get("sym", ""))}</span><span class="c" style="color:{color(m["chg"])}">{sign(m["chg"], 1)}</span></div>'
                       for m in s["movers"])
    if k == "ind":
        h = "".join(f'<div class="tl"><div class="n">{esc(n)}</div><div class="v">{esc(v)}</div>'
                    f'<div class="c" style="color:{c}">{esc(d)}</div></div>' for n, v, d, c in s["tiles"])
        fg = s["fg"]
        if fg.get("score") is not None:
            h += (f'<div class="fg"><div class="n">CNN 공포·탐욕 지수</div><div class="row"><span class="v">{round(fg["score"])}</span>'
                  f'<span class="r">{esc(fg.get("rating") or "")}</span></div><div class="g"><i style="left:calc({fg["score"]:.0f}% - 4px)"></i></div></div>')
        return f'<div class="gr">{h}</div>'
    if k == "end":
        return (f'<div class="end"><div class="m">지수 · 종목 · 일정 · 출근길 음성 브리핑</div>'
                f'<div class="u">sunbong-oh.github.io<br>/market-dashboard</div>'
                f'<div class="m">네이버·구글에서 “{SITE_NAME}”</div>'
                f'<div class="d">고지사항: 이 영상은 공개 자료를 정리한 정보 제공용이며 특정 종목의 매수·매도 권유가 아닙니다. '
                f'숫자는 미국장 종가 기준이며 투자 판단과 책임은 본인에게 있습니다.</div></div>')
    return ""


def page_html(s, i, n, cap, font_dir):
    css = CSS.replace("FONT", Path(font_dir).resolve().as_uri())
    return (f'<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><style>{css}</style><body>'
            f'<div class="band"></div><div class="hd"><div class="brand">{esc(SITE_NAME)}<small>출근길 미국 증시 1분</small></div>'
            f'<div class="chip"><b>{esc(s["label"])}</b>{esc(s["md"])}</div></div>'
            f'<div class="tt"><div class="lb">{i:02d} / {n:02d}</div><h1>{esc(s["title"])}</h1></div>'
            f'<div class="bd">{body_html(s)}</div>'
            f'<div class="cap{" sm" if len(cap) > 58 else ""}"><span>{esc(cap)}</span></div>'
            f'<div class="pf"><span>{esc(s["src"])}</span><span>{i} / {n}</span></div></body></html>')


RENDER_JS = r"""
const {chromium} = require('playwright');
const jobs = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {});
  const p = await b.newPage({viewport: {width: 1080, height: 1920}, deviceScaleFactor: 1});
  for (const [h, o] of jobs) {
    await p.goto('file://' + h);
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({path: o});
  }
  await b.close();
})();
"""


# ---------- 음성 ----------
def tts(text, path):
    """briefing.synth(ElevenLabs → edge-tts). 실패하면 gTTS(시험용)."""
    if not os.environ.get("BRIEF_VIDEO_GTTS") and B.synth(text, path):
        return
    from gtts import gTTS
    for a, b in B.NAME_SPLIT.items():
        text = text.replace(a, b)
    for pat, b in B.SOUND:
        text = re.sub(pat, b, text)
    gTTS(text, lang="ko").save(str(path))


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True)


# ---------- 조립 ----------
def build(data, out, font_dir, keep=False):
    sc = scenes(data)
    tmp = Path(tempfile.mkdtemp(prefix="bv_"))
    try:
        jobs, clips = [], []
        n = len(sc)
        for i, s in enumerate(sc, 1):
            for j, line in enumerate(s["say"]):
                show, speak = line if isinstance(line, tuple) else (line, line)
                stem = tmp / f"{i:02d}_{j}"
                (stem.with_suffix(".html")).write_text(page_html(s, i, n, show, font_dir), encoding="utf-8")
                jobs.append([str(stem.with_suffix(".html")), str(stem.with_suffix(".png"))])
                tts(speak, stem.with_suffix(".mp3"))
                pad = SCENE_GAP if j == len(s["say"]) - 1 else GAP
                clips.append((stem, seconds(stem.with_suffix(".mp3")) + pad))
        (tmp / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
        (tmp / "render.js").write_text(RENDER_JS, encoding="utf-8")
        subprocess.run(["node", str(tmp / "render.js"), str(tmp / "jobs.json")], check=True)
        total = sum(d for _, d in clips)
        at, lst = 0.0, []
        for stem, d in clips:
            seg = stem.with_suffix(".mp4")
            # 맨 위 노란 띠 아래에 진행 막대(영상 전체 기준)
            vf = f"drawbox=x=0:y=16:w='iw*({at:.3f}+t)/{total:.3f}':h=8:color=0x3D3A35:t=fill,format=yuv420p"
            ff("-loop", 1, "-framerate", FPS, "-t", f"{d:.3f}", "-i", stem.with_suffix(".png"), "-i", stem.with_suffix(".mp3"),
               "-filter_complex", f"[0:v]{vf}[v];[1:a]aresample=44100,apad[a]", "-map", "[v]", "-map", "[a]",
               "-t", f"{d:.3f}", "-r", FPS, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-c:a", "aac", "-b:a", "128k", "-ac", "2", seg)
            lst.append(f"file '{seg}'")
            at += d
        (tmp / "list.txt").write_text("\n".join(lst), encoding="utf-8")
        ff("-f", "concat", "-safe", 0, "-i", tmp / "list.txt", "-c", "copy", "-movflags", "+faststart", out)
        print(f"영상: {out} ({total:.1f}초, 장면 {n}개, 문장 {len(clips)}개)")
        if keep:
            print("작업 폴더:", tmp)
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def enrich(data):
    """briefing.main 과 같은 방법으로 급등락·빅테크 등락을 채운다(실패해도 해당 장면만 빠진다)."""
    sday = date.fromisoformat(data["session_day"])
    try:
        data["ai_movers"] = None if data.get("us_closed") else B.ai_movers(sday)
    except Exception as e:
        print("AI 급등락 실패:", type(e).__name__, e, file=sys.stderr)
    return data


def main():
    data = json.loads(B.DATA.read_text(encoding="utf-8"))
    if data.get("us_closed"):
        sys.exit("미국 휴장일: 영상 만들지 않음")
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "brief_short.mp4"
    font_dir = os.environ.get("FONT_DIR") or str(ROOT / "_fonts" / "package" / "files")
    build(enrich(data), out.resolve(), font_dir, keep="--keep" in sys.argv)


if __name__ == "__main__":
    main()
