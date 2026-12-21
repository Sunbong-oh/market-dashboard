# 금리·유가 시나리오 대시보드 자동 갱신 (rates-update.yml 이 평일 아침 실행, 작업 폴더 rates/work)
#  1) 자료 받기 → d/   FRED(키 없는 fredgraph.csv), 네이버(지수·종목·미 국채·WTI·원/달러)
#  2) b/mini.json(3개월 작은 차트) · LV(주간 지수 수준) 다시 만들기
#  3) b/reg6.py 로 주간 회귀 재추정 → b/reg4.json, tpl.html 의 R·IX·MC·LV 값 교체
#  4) b/build2.py → b/mkstandalone.py → ../index.html, KEY DATA·기준일 문구를 최신 값으로
# 받기에 실패한 자료는 예전 값을 그대로 둔다. 해설 글(헤드라인·FOMC 확률·체크리스트)은 사람이 쓴 2026-11-13 기준 그대로다.
import csv, io, json, os, re, subprocess, sys, datetime as dt, ast

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
START = dt.date(2024, 11, 1)          # 회귀·비교 차트 시작(고정, 끝은 오늘까지 늘어남)
TODAY = dt.date.today()
UA = 'Mozilla/5.0'
log = []


def get(url, tries=3, ua=True):
    for _ in range(tries):
        r = subprocess.run(['curl', '-s', '-m', '40'] + (['-A', UA] if ua else []) + [url], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    return ''


# ---------------- 1) 자료 받기
FRED = ['DGS10', 'DFII10', 'T10YIE', 'DCOILWTICO', 'DEXKOUS', 'DTWEXBGS', 'SP500', 'DEXTAUS',
        'DFEDTARU', 'DFEDTARL', 'DFF', 'VIXCLS', 'BAMLH0A0HYM2', 'PCEPILFE', 'CPIAUCSL']


def fred(s):
    t = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}&cosd=2015-01-01', ua=False)  # FRED 는 브라우저 이름을 붙이면 빈 답을 준다
    rows = list(csv.reader(io.StringIO(t)))
    if len(rows) < 30 or len(rows[0]) != 2:
        log.append(f'FRED {s} 실패(예전 값 사용)'); return
    obs = [{'date': d, 'value': v if v not in ('', '.') else '.'} for d, v in rows[1:]]
    json.dump({'observations': obs}, open(f'd/{s}.json', 'w'))


def naver_kr(sym, out):
    t = get(f'https://api.finance.naver.com/siseJson.naver?symbol={sym}&requestType=1'
            f'&startTime={START:%Y%m%d}&endTime={TODAY:%Y%m%d}&timeframe=day')
    if t.count('[') < 30:
        log.append(f'네이버 {sym} 실패'); return
    open(out, 'w').write(t)


def naver_world(c):
    t = get(f'https://api.stock.naver.com/chart/foreign/index/{c}/day?startDateTime={START:%Y%m%d}&endDateTime={TODAY:%Y%m%d}')
    try:
        if len(json.loads(t)) > 30:
            open(f'd/W{c}.json', 'w').write(t); return
    except ValueError:
        pass
    log.append(f'네이버 {c} 실패')


def naver_idx(cat, code, pages=2):
    """미 국채·WTI·원/달러 일별 종가 [(날짜, 값)] (오래된 것부터)."""
    o = {}
    for p in range(1, pages + 1):
        try:
            r = json.loads(get(f'https://m.stock.naver.com/front-api/marketIndex/prices?category={cat}&reutersCode={code}&pageSize=60&page={p}'))['result']
        except (ValueError, KeyError, TypeError):
            break
        if not isinstance(r, list):  # 로그인 요구 등으로 목록이 아닌 답이 오면 멈춘다 (2026-12-17 WTI)
            log.append(f'네이버 {code} 실패'); break
        for x in r:
            o[x['localTradedAt'][:10]] = float(str(x['closePrice']).replace(',', ''))
    return sorted(o.items())


def yahoo_daily(t, rng='6mo'):
    """야후 일봉 종가 [(날짜, 값)] (오래된 것부터). 네이버가 막힌 WTI 대신 쓴다."""
    try:
        r = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rng}&interval=1d'))['chart']['result'][0]
        q = r['indicators']['quote'][0]['close']
        return [(dt.datetime.fromtimestamp(a, dt.timezone.utc).date().isoformat(), round(v, 2)) for a, v in zip(r['timestamp'], q) if v]
    except (ValueError, KeyError, TypeError, IndexError):
        log.append(f'야후 {t} 실패'); return []


def safe(name, fn, *a, default=None):
    """자료 하나가 실패해도 전체가 멈추지 않게 한다(예전 값으로 계속). 2026-12-21 WTI 막힘으로 금리표까지 멈춘 뒤."""
    try:
        return fn(*a)
    except Exception as e:  # noqa: BLE001
        log.append(f'{name} 실패(예전 값 사용): {type(e).__name__} {str(e)[:120]}')
        return default


for s in FRED:
    safe(f'FRED {s}', fred, s)
for c in ['KOSPI', 'KOSDAQ']:
    safe(f'네이버 {c}', naver_kr, c, f'd/{c}.txt')
for c in ['.IXIC', '.N225', '.SSEC', '.TWII', '.HSI', '.BSESN']:
    safe(f'네이버 {c}', naver_world, c)


def L(s):
    return {x['date']: float(x['value']) for x in json.load(open(f'd/{s}.json'))['observations'] if x['value'] != '.'}


def kidx(s):
    r = ast.literal_eval(open(f'd/{s}.txt').read().strip().replace('\n', ''))[1:]
    return {f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}": float(x[4]) for x in r}


def widx(c):
    return {f"{x['localDate'][:4]}-{x['localDate'][4:6]}-{x['localDate'][6:]}": float(x['closePrice']) for x in json.load(open(f'd/W{c}.json'))}


# ---------------- 2) 작은 차트(3개월) · 주간 수준
MINI = json.load(open('b/mini.json'))
cut3 = (TODAY - dt.timedelta(days=92)).isoformat()
nv = {'us10': safe('네이버 미10년', naver_idx, 'bond', 'US10YT%3DRR', default=[]),
      'us2': safe('네이버 미2년', naver_idx, 'bond', 'US2YT%3DRR', default=[]),
      'wti': safe('네이버 WTI', naver_idx, 'energy', 'CLcv1', default=[]) or safe('야후 WTI', yahoo_daily, 'CL=F', default=[]),
      'krw': safe('네이버 원달러', naver_idx, 'exchange', 'FX_USDKRW', default=[])}


def yoy(m):
    # 1년 전 같은 달. FRED 에 빠진 달(2025-10 셧다운 등)은 앞뒤 달 평균으로 메운다.
    def lv(k):
        if k in m:
            return m[k]
        y, mo = int(k[:4]), int(k[5:7])
        a = f'{y - (mo == 1)}-{(mo - 2) % 12 + 1:02d}-01'
        b = f'{y + (mo == 12)}-{mo % 12 + 1:02d}-01'
        return (m[a] + m[b]) / 2 if a in m and b in m else None
    prev = lambda k: f'{int(k[:4]) - 1}{k[4:]}'
    return [(k, round((m[k] / lv(prev(k)) - 1) * 100, 2)) for k in sorted(m) if lv(prev(k))][-12:]


src = {}
for k, n in nv.items():
    src[k] = [(d, v) for d, v in n if d >= cut3]
a, b = dict(src['us10']), dict(src['us2'])
src['spr'] = [(d, round((a[d] - b[d]) * 100, 1)) for d in sorted(a) if d in b]
for k, s in [('ff', 'DFEDTARU'), ('usd', 'DTWEXBGS'), ('real', 'DFII10'), ('be', 'T10YIE'), ('vix', 'VIXCLS'),
             ('hy', 'BAMLH0A0HYM2'), ('spx', 'SP500')]:
    src[k] = [(d, v) for d, v in sorted(L(s).items()) if d >= cut3]
src['kospi'] = [(d, v) for d, v in sorted(kidx('KOSPI').items()) if d >= cut3]
src['cpce'] = yoy(L('PCEPILFE'))
src['cpi'] = yoy(L('CPIAUCSL'))
for c in MINI:
    new = src.get(c['k']) or []
    if len(new) >= (6 if c.get('monthly') else 20) and new[-1][0] >= c['d'][-1][0]:
        c['d'] = [[d, v] for d, v in new]
    else:
        log.append(f"작은 차트 {c['k']} 예전 값 사용")
json.dump(MINI, open('b/mini.json', 'w'), ensure_ascii=False)


def weekly_levels():
    ser = dict(kospi=kidx('KOSPI'), kosdaq=kidx('KOSDAQ'), spx=L('SP500'), ixic=widx('.IXIC'), n225=widx('.N225'),
               ssec=widx('.SSEC'), twii=widx('.TWII'), hsi=widx('.HSI'), bse=widx('.BSESN'), usd=L('DTWEXBGS'), krw=L('DEXKOUS'), twd=L('DEXTAUS'))
    # 원/달러는 네이버(당일)로 FRED 공백을 메운다
    for d, v in nv['krw']:
        ser['krw'].setdefault(d, v)
    wk = lambda d: dt.date.fromisoformat(d).isocalendar()[:2]
    days = sorted(d for d in ser['kospi'] if d >= START.isoformat())
    label = {}
    for d in days:
        label[wk(d)] = d
    alld = sorted(set().union(*[set(m) for m in ser.values()]))
    out = {'d': [label[w] for w in sorted(label)]}
    for k, m in ser.items():
        last, vals, it = None, {}, 0
        for d in alld:
            if d in m:
                last = m[d]
            w = wk(d)
            if w in label and last is not None:
                vals[w] = last
        out[k] = [round(vals.get(w, float('nan')), 2) for w in sorted(label)]
        v = out[k]  # 첫 주가 그 나라 휴장일이면 비므로 첫 값으로 채운다 (예: 인도 2024-11-01 디왈리)
        first = next((x for x in v if x == x), None)
        out[k] = [first if (x != x and i < v.index(first)) else x for i, x in enumerate(v)] if first is not None else v
    out['kospiusd'] = [round(a / b * 1000, 4) for a, b in zip(out['kospi'], out['krw'])]
    order = ['d', 'kospi', 'kosdaq', 'spx', 'ixic', 'n225', 'ssec', 'twii', 'hsi', 'bse', 'usd', 'krw', 'kospiusd', 'twd']
    return {k: out[k] for k in order}


LV = safe('주간 수준(비교 차트)', weekly_levels)

# ---------------- 3) 주간 회귀 재추정
env = dict(os.environ, RATES_START=f'{START:%Y%m%d}', RATES_END=f'{TODAY:%Y%m%d}')
r = subprocess.run([sys.executable, 'b/reg6.py'], env=env, capture_output=True, text=True)
if r.returncode != 0:
    log.append('회귀 실패(예전 계수 사용): ' + r.stderr.strip().splitlines()[-1][:200])
R4 = json.load(open('b/reg4.json'))
nweeks = R4['idx']['kospi']['n']

tpl = open('b/tpl.html').read()


def put(name, obj):
    global tpl
    s = f'const {name}=' + json.dumps(obj, ensure_ascii=False) + ';'
    tpl, n = re.subn(r'^const ' + name + r'=\{.*\};$', lambda _: s, tpl, count=1, flags=re.M)
    if n != 1:
        log.append(f'tpl {name} 자리 못 찾음')


put('R', R4['st'])
put('IX', {k: {kk: v[kk] for kk in ('b', 'se', 't', 'r2', 'name')} for k, v in R4['idx'].items()})
put('MC', {k: {kk: v[kk] for kk in ('b', 'se', 't', 'r2')} for k, v in R4['mac'].items()})
if LV:
    put('LV', LV)
open('b/tpl.html', 'w').write(tpl)

# ---------------- 3-2) 다음 FOMC 금리 확률 (CME FedWatch 와 같은 방식, 추정)
# CME 사이트는 자동 수집을 막고 약관으로 금지해서, CME 에 상장된 30일 연방기금 선물(ZQ) 일별 종가를 야후에서 받아 직접 계산한다.
# 회의 달 선물 평균금리 = (회의 전 일수 × 시작 금리 + 회의 뒤 일수 × 끝 금리) / 그 달 일수. 다음 달에 회의가 없으면 다음 달 선물이 곧 끝 금리.
# 시작 금리 = 앞 달에 회의가 없으면 앞 달 평균 실효금리(CME 와 같음), 있으면 최근 실효금리(FRED DFF). (끝 − 시작) ÷ 0.25 = 예상 인상 횟수 → 가까운 두 칸에 나눠 확률로.
FOMC_DAYS = ['2026-12-09', '2027-01-27', '2027-03-17', '2027-04-28', '2027-06-09', '2027-07-28', '2027-09-15',
             '2027-10-27', '2027-11-17']  # 결정 발표일(연준 2026-11-12 수정 일정). 2028년 일정이 나오면 더한다.
MCODE = 'FGHJKMNQUVXZ'


def zq(y, m):
    t = f'ZQ{MCODE[m - 1]}{y % 100:02d}.CBT'
    try:
        r = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=3mo&interval=1d'))['chart']['result'][0]
        q = r['indicators']['quote'][0]['close']
        return t, {dt.datetime.fromtimestamp(a, dt.timezone.utc).date().isoformat(): v for a, v in zip(r['timestamp'], q) if v}
    except (ValueError, KeyError, TypeError, IndexError):
        return t, {}


def fedwatch():
    meet = next((d for d in FOMC_DAYS if d >= TODAY.isoformat()), None)
    if not meet:
        log.append('FOMC 일정 없음(FOMC_DAYS 에 다음 해 일정 추가 필요)'); return
    m = dt.date.fromisoformat(meet)
    nm = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    nxt_has = any(d[:7] == nm.isoformat()[:7] for d in FOMC_DAYS)
    if nxt_has:
        tk, P = zq(m.year, m.month)
    else:
        tk, P = zq(nm.year, nm.month)
    dff, tl = L('DFF'), L('DFEDTARL')
    lo = sorted(tl.items())[-1][1]
    if len(P) < 5:
        log.append(f'연방기금 선물 {tk} 못 받음(금리 확률은 예전 값)'); return
    days = sorted(P)
    N = ((nm - dt.timedelta(days=1)).day)

    pm = (m.replace(day=1) - dt.timedelta(days=1)).replace(day=1)   # 회의 달의 앞 달
    pm_has = any(x[:7] == pm.isoformat()[:7] for x in FOMC_DAYS + ['2026-10-28'])

    def start(d):
        # CME 처럼 앞 달에 회의가 없으면 '앞 달 평균 실효금리'(= 앞 달 선물 정산값)를 회의 전 금리로 쓴다. d 뒤 날짜는 d 의 값으로 채운다.
        last = [v for k, v in sorted(dff.items()) if k <= d][-1]
        if pm_has:
            return last
        v, x, cur = [], pm, None
        while x.month == pm.month:
            k = x.isoformat()
            if k <= d and k in dff:
                cur = dff[k]
            elif cur is None:
                cur = ([vv for kk, vv in sorted(dff.items()) if kk < k] or [last])[-1]
            v.append(cur)
            x += dt.timedelta(days=1)
        return sum(v) / len(v)

    def prob(d):
        s0 = start(d)
        sh = round(([v for k, v in sorted(tl.items()) if k <= d] or [lo])[-1] - lo, 2) / 0.25  # 그날 목표 하단과 지금의 차이(칸)
        avg = 100 - P[d]
        end = (avg * N - s0 * m.day) / (N - m.day) if nxt_has else avg
        n = (end - s0) / 0.25
        k = int(n // 1)
        f = n - k
        out = [0.0] * 4
        for kk, w in ((k, 1 - f), (k + 1, f)):
            out[min(3, max(0, kk + 1 + round(sh)))] += w * 100
        return [round(x, 1) for x in out]

    last = days[-1]
    pick = lambda back: max([d for d in days if d <= (dt.date.fromisoformat(last) - dt.timedelta(days=back)).isoformat()] or [days[0]])
    md2 = lambda d: f'{int(d[5:7])}/{int(d[8:10])}'
    hist = [['현재', md2(last), prob(last)], ['1일 전', md2(days[-2]), prob(days[-2])],
            ['1주 전', md2(pick(7)), prob(pick(7))], ['1개월 전', md2(pick(30)), prob(pick(30))]]
    FW = {'meet': meet, 'lo': lo, 'when': f'{md2(last)} 종가', 'p': hist[0][2], 'hist': hist,
          'title': 'CME FedWatch 방식 계산',
          'note': (f'출처: CBOT 30일 연방기금 선물 {tk[:5]} 일별 종가(야후 파이낸스, CME 상장)와 실효 연방기금금리(FRED DFF)로 '
                   f'CME FedWatch 와 같은 방식으로 매일 계산한 추정치. CME 화면은 장중 가격을 써서 몇 %p 다를 수 있다'
                   f'(맞춰 보기: 12/1 CME +25bp 88.4% · 계산 87.5%, 12/7 CME 93.6% · 계산 94.5%). 정확한 값은 위 CME FedWatch 버튼.')}
    json.dump(FW, open('b/fw.json', 'w'), ensure_ascii=False)
    return FW


FWR = safe('FOMC 금리 확률', fedwatch)

# ---------------- 4) 빌드 + 최신 값 문구
for s in ['build2.py', 'mkstandalone.py']:
    subprocess.run([sys.executable, s], cwd='b', check=True, capture_output=True)
html = open('../index.html').read()
M = {c['k']: c['d'][-1] for c in MINI}
md = lambda d: f'{int(d[5:7])}/{int(d[8:10])}'
ym = lambda d: f'{int(d[5:7])}월'
asof = max(v[0] for k, v in M.items() if k not in ('cpce', 'cpi'))
ADS = f'{asof[:4]}.{int(asof[5:7])}.{int(asof[8:10])}'
hl = (f'미 10년물 <b>{M["us10"][1]:.2f}%</b> · WTI <b>{M["wti"][1]:.2f}달러</b> · '
      f'원/달러 <b>{M["krw"][1]:,.1f}</b> · 코스피 <b>{M["kospi"][1]:,.2f}</b> <small>({md(asof)} 기준 자동 갱신)</small>')
html, n = re.subn(r'(<span class="hdl">)오늘의 헤드라인(</span><p>).*?(</p>)', lambda m: m.group(1) + '최신 시장값' + m.group(2) + hl + m.group(3), html, count=1)
if n != 1:
    log.append('헤드라인 자리 못 찾음')
rep = [
    ('<small>2026.11.13 기준</small>', f'<small>데이터 {ADS} · 해설 2026.11.13</small>'),
    ('<div class="hk">금리·유가 시나리오 · 2026.11.13</div>', f'<div class="hk">금리·유가 시나리오 · 데이터 {ADS} · 해설 2026.11.13</div>'),
    ('2024.11~2026.11', f'2024.11~{asof[:4]}.{asof[5:7]}'),
    ('105주', f'{nweeks}주'),
]
for a, b in rep:
    if a not in html:
        log.append(f'문구 못 찾음: {a[:30]}')
    html = html.replace(a, b)
open('../index.html', 'w').write(html)
json.dump({'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), 'asof': asof, 'weeks': nweeks, 'fedwatch': FWR and FWR['hist'], 'log': log},
          open('../state.json', 'w'), ensure_ascii=False, indent=1)
print('asof', asof, 'weeks', nweeks)
print('\n'.join(log) or '문제 없음')
