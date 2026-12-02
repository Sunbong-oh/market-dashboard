"""다섯 항목(나스닥, 미 10년물, WTI, 필라델피아 반도체, VIX) 최근 약 3개월 일별 종가를 네이버 증권에서 받아 JSON으로 저장.
사용: python3 -I fetch_five.py <출력.json>   (API 키 불필요)"""
import json, subprocess, sys, datetime as dt
out = sys.argv[1]
today = dt.date.today(); start = today - dt.timedelta(days=100)
def curl(u):
    return subprocess.run(['curl', '-s', '-m', '30', u], capture_output=True, text=True).stdout
def world(code):
    r = json.loads(curl(f'https://api.stock.naver.com/chart/foreign/index/{code}/day?startDateTime={start:%Y%m%d}&endDateTime={today:%Y%m%d}'))
    return [(f"{x['localDate'][:4]}-{x['localDate'][4:6]}-{x['localDate'][6:]}", float(x['closePrice'])) for x in r]
def market(cat, code):
    rows = []
    for page in range(1, 6):
        res = json.loads(curl(f'https://m.stock.naver.com/front-api/marketIndex/prices?category={cat}&reutersCode={code}&page={page}&pageSize=20')).get('result') or []
        rows += [(x['localTradedAt'][:10], float(x['closePrice'].replace(',', ''))) for x in res]
        if not res: break
    return sorted({r for r in rows if r[0] >= start.isoformat()})
S = {'ixic': world('.IXIC'), 'us10': market('bond', 'US10YT%3DRR'), 'wti': market('energy', 'CLcv1'),
     'sox': world('.SOX'), 'vix': world('.VIX')}
res = {}
for k, s in S.items():
    if len(s) < 2: sys.exit(f'자료 누락: {k} 데이터를 받지 못함 — 진행 중단')
    s = s[-66:]; l, p, f = s[-1], s[-2], s[0]
    if k == 'us10': d1, d3 = (l[1]-p[1])*100, (l[1]-f[1])*100
    elif k == 'vix': d1, d3 = l[1]-p[1], l[1]-f[1]
    else: d1, d3 = (l[1]/p[1]-1)*100, (l[1]/f[1]-1)*100
    res[k] = dict(series=s, last=l, prev=p, first=f, d1=round(d1, 2), d3=round(d3, 2))
    print(k, l, '직전', p, '변화', round(d1, 2))
json.dump(res, open(out, 'w'), ensure_ascii=False)
