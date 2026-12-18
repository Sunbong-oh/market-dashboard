"""실적 속보 카드(earnings_flash/*.json)를 홈페이지 카드와 같은 모양의 이미지로 텔레그램에 보낸다.

earnings-flash.yml 이 main 에 카드가 새로 올라오거나 고쳐질 때 실행한다.
  python earnings_notify.py --diff <before_sha> <after_sha>   # 그 push 에서 추가·수정된 카드만
  python earnings_notify.py earnings_flash/20261015-TSMC.json  # 지정한 카드 (확인용)
  python earnings_notify.py --dry ...                          # 보내지 않고 메시지만 출력
이미지는 build_site.earn_card + EARN_CSS 를 Playwright(Chromium)로 찍는다. 실패하면 글로 보낸다.
카드에 "notify": false 가 있거나 발표 후 12시간이 지났으면 보내지 않는다(홈페이지에는 그대로 올라간다).
이미 올라온 카드를 고친 것(시세 갱신·위스퍼 추가 등)은 텔레그램으로 다시 보내지 않는다
(2026-12-18 사용자 요청: 같은 실적 알림이 여러 통 온다. 마이크론 카드가 고칠 때마다 세 번 갔다). 파일을 지정한 수동 실행은 보낸다.
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import build_site as b
import dashboard as d

ROOT = Path(__file__).resolve().parent
SITE = "https://sunbong-oh.github.io/market-dashboard/"
EARN_LIVE = "https://raw.githubusercontent.com/Sunbong-oh/kb-market-report/earnings-live/earnings.json"
STALE_H = 12   # 발표 후 이 시간이 지나면 텔레그램으로 보내지 않는다
SHOT_W = 480   # 폰 화면 폭(CSS px). 2배율로 찍어 글씨를 선명하게


def live_items():
    """kb-market-report 실적 감시의 주가 반응(px). 홈페이지처럼 카드에 붙인다."""
    try:
        with urllib.request.urlopen(EARN_LIVE, timeout=15) as r:
            return {i.get("key"): i for i in json.loads(r.read()).get("items") or []}
    except Exception as e:
        print("주가 반응 조회 실패:", type(e).__name__, file=sys.stderr)
        return {}


def card_page(c, key, item=None):
    if (item or {}).get("px"):        # 실적 감시가 살아 있으면 그쪽 최신 주가 반응을 쓴다
        c = {**c, "px": item["px"]}
    card = b.earn_card(c, key)
    root = b.CSS[b.CSS.index(":root{"):].split("}", 1)[0] + "}"
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{root}{b.EARN_CSS}'
            f'body{{margin:0;padding:10px;background:var(--bg);color:var(--text);width:{SHOT_W}px;box-sizing:border-box;word-break:keep-all;'
            f'font-family:"Noto Sans CJK KR","Noto Sans KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif}}'
            f'.earn{{margin:0}}.earn a{{text-decoration:none}}.earn h2 .cn,.earn .pl{{color:#1f9d55}}'   # 텔레그램: 종목명 초록, 상승 빨강·하락 파랑(EARN_CSS)
            f'.brand{{font-size:11.5px;color:var(--muted);text-align:right;margin-top:6px}}'
            f'</style></head><body>{card}<div class="brand">Brian\'s 투자노트 · sunbong-oh.github.io/market-dashboard</div></body></html>')


def shoot(html, png):
    """카드 HTML -> PNG. CHROME_PATH 가 있으면 그 브라우저를 쓴다."""
    from playwright.sync_api import sync_playwright
    exe = os.environ.get("CHROME_PATH") or None
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=exe)
        pg = br.new_page(viewport={"width": SHOT_W, "height": 400}, device_scale_factor=2)
        pg.set_content(html, wait_until="load")
        pg.screenshot(path=str(png), full_page=True)
        br.close()
    return Path(png).stat().st_size > 5000


def changed(before, after):
    """push 범위에서 추가(A)·수정(M)된 카드 경로와 상태."""
    if not before or set(before) == {"0"}:
        cmd = ["git", "show", "--name-status", "--format=", after]
    else:
        cmd = ["git", "diff", "--name-status", before, after]
    # core.quotePath=false: 한글 파일명(20261021-넷플릭스.json)이 "\353..." 처럼 따옴표로 감싸져 빠지던 문제
    out = subprocess.run(cmd[:1] + ["-c", "core.quotePath=false"] + cmd[1:] + ["--", "earnings_flash/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    res = []
    for line in out.splitlines():
        st, _, path = line.partition("\t")
        if st[:1] in "AM" and path.endswith(".json"):
            res.append((ROOT / path, st[:1]))
    return res


def caption(c, update=False):
    head = "🔄 실적 속보 업데이트" if update else "📊 실적 속보"
    t = f"{head} · {c['company']} {c.get('period', '')}".rstrip()
    if c.get("verdict"):
        t += f"\n▶ {c['verdict']}"
    return f"{t}\n자세히: {SITE}"[:1000]


def message(c, update=False):
    head = "🔄 실적 속보 업데이트" if update else "📊 실적 속보"
    lines = [f"{head} · {c['company']} {c.get('period', '')}".rstrip(),
             f"{c.get('day', '')} {c.get('time', '')} 발표".strip()]
    if c.get("verdict"):
        lines += ["", f"▶ {c['verdict']}"]
    if c.get("rows"):
        lines.append("")
        for r in c["rows"]:
            label, value = r[0], r[1]
            comp = r[2] if len(r) > 2 else ""
            judge = r[3] if len(r) > 3 else ""
            s = f"• {label} {value}"
            if judge:
                s += f" — {judge}"
            lines.append(s)
            if comp:
                lines.append(f"   ({comp})")
    if c.get("guidance"):
        lines += ["", "[가이던스·코멘트]"] + [f"• {g}" for g in c["guidance"]]
    lines += ["", f"자세히: {SITE}"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff", nargs=2, metavar=("BEFORE", "AFTER"))
    ap.add_argument("--dry", action="store_true", help="보내지 않고 이미지(out_earn/)와 메시지만 만든다")
    ap.add_argument("--text", action="store_true", help="이미지 대신 글로 보낸다")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    items = changed(*a.diff) if a.diff else [(Path(f), "A") for f in a.files]
    if not items:
        print("보낼 카드 없음 (추가·수정된 earnings_flash/*.json 이 없다)")
    ok = True
    live = live_items() if items else {}
    shots = ROOT / "out_earn"
    for path, st in items:
        try:
            c = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print("카드 읽기 실패:", path, e, file=sys.stderr)
            continue
        if st == "M":
            print("고친 카드, 텔레그램 건너뜀 (홈페이지만 갱신):", path.name)
            continue
        if c.get("notify") is False:
            print("notify=false, 건너뜀:", path.name)
            continue
        try:   # 발표 후 12시간이 지난 카드는 이미 알려진 내용이라 텔레그램은 보내지 않는다 (홈페이지에만)
            released = datetime.fromisoformat(f'{c["day"]}T{c.get("time") or "00:00"}:00+09:00')
            if datetime.now(d.KST) - released > timedelta(hours=STALE_H):
                print(f"발표 후 {STALE_H}시간 지난 카드, 텔레그램 건너뜀:", path.name)
                continue
        except Exception:
            pass
        update = st == "M"
        png = None
        if not a.text:
            shots.mkdir(exist_ok=True)
            png = shots / f"{path.stem}.png"
            try:
                if not shoot(card_page(c, path.stem, live.get(path.stem)), png):
                    png = None
            except Exception as e:
                print("카드 이미지 실패, 글로 보냄:", type(e).__name__, e, file=sys.stderr)
                png = None
        if a.dry:
            print(png or message(c, update), "\n" + caption(c, update), "\n" + "-" * 40)
        elif png:
            ok = d.send_telegram_photo(png, caption(c, update)) and ok
        else:
            ok = d.send_telegram(message(c, update)[:4000]) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
