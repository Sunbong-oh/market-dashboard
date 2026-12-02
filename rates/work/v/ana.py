import json, ast, datetime as dt
import numpy as np
D = 'v/d/'
def L(s): return {x['date']: float(x['value']) for x in json.load(open(D+s+'.json'))['observations'] if x['value'] != '.'}
def W(c): return {f"{x['localDate'][:4]}-{x['localDate'][4:6]}-{x['localDate'][6:]}": float(x['closePrice']) for x in json.load(open(D+'W'+c+'.json'))}
def K(c):
    r = ast.literal_eval(open(D+c+'.txt').read().strip().replace('\n', ''))[1:]
    return {f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}": float(x[4]) for x in r}
def wk(d): y, w, _ = dt.date.fromisoformat(d).isocalendar(); return (y, w)
def weekly(m):
    o = {}
    for d in sorted(m): o[wk(d)] = (d, m[d])
    return o
S = dict(y10=L('DGS10'), real=L('DFII10'), be=L('T10YIE'), wti=L('DCOILWTICO'), usd=L('DTWEXBGS'), krw=L('DEXKOUS'),
         spx=W('.INX'), ixic=W('.IXIC'), kospi=K('KOSPI'), kosdaq=K('KOSDAQ'), n225=W('.N225'), twii=W('.TWII'), hsi=W('.HSI'), ssec=W('.SSEC'))
WK = {k: weekly(v) for k, v in S.items()}
names = dict(spx='S&P 500', ixic='나스닥', kospi='코스피', kosdaq='코스닥', n225='닛케이', twii='대만', hsi='항셍', ssec='상하이')
allw = sorted(WK['y10'])
def val(k, w): return WK[k][w][1] if w in WK[k] else None
out = {}

# 1) 10년물 주간 변화 분포
dy = [(allw[i], (val('y10', allw[i]) - val('y10', allw[i-1])) * 100) for i in range(1, len(allw))]
big = sorted(dy, key=lambda x: -x[1])[:5]
print('1990~ 주간 10년물 최대 상승', [(WK['y10'][w][0], round(v)) for w, v in big])
for h in (4, 13, 26):
    m = max(((val('y10', allw[i]) - val('y10', allw[i-h])) * 100, WK['y10'][allw[i]][0]) for i in range(h, len(allw)))
    print(f'{h}주 최대 상승 {m[0]:.0f}bp ({m[1]})')

# 2) 과거 10년물 +100bp 이상 상승 구간: 저점→고점 (26주 이내)
y = [(w, val('y10', w)) for w in allw]
eps = []; i = 0
while i < len(y):
    best = None
    for j in range(i+1, min(i+27, len(y))):
        if (y[j][1] - y[i][1]) * 100 >= 100:
            # 이 시작점에서 26주 안 고점까지 확장
            jj = max(range(i+1, min(i+27, len(y))), key=lambda t: y[t][1]); best = jj; break
    if best is None: i += 1; continue
    # 시작점을 직전 13주 저점으로 당김
    i0 = min(range(max(0, i-13), i+1), key=lambda t: y[t][1])
    eps.append((i0, best)); i = best + 1
rows = []
for i0, j in eps:
    w0, w1 = y[i0][0], y[j][0]
    r = dict(start=WK['y10'][w0][0], end=WK['y10'][w1][0], weeks=j-i0, dy=round((y[j][1]-y[i0][1])*100))
    if w0 in WK['real'] and w1 in WK['real']:
        r['dreal'] = round((val('real', w1)-val('real', w0))*100)
    if w0 in WK['wti'] and w1 in WK['wti']: r['wti'] = round((val('wti', w1)/val('wti', w0)-1)*100, 1)
    for k in names:
        if w0 in WK[k] and w1 in WK[k]:
            seg = [val(k, w) for w in allw if w0 <= w <= w1 and w in WK[k]]
            pk = np.maximum.accumulate(seg); dd = min(np.array(seg)/pk - 1)
            r[k] = round((val(k, w1)/val(k, w0)-1)*100, 1); r[k+'_dd'] = round(dd*100, 1)
    rows.append(r)
print('\n10년물 +100bp 이상 상승 구간 (26주 이내)')
for r in rows:
    print(r['start'], '→', r['end'], f"{r['weeks']}주 {r['dy']:+}bp 실질{r.get('dreal','-')} WTI{r.get('wti','-')}",
          ' '.join(f"{names[k]} {r[k]:+.1f}(MDD{r[k+'_dd']:.0f})" for k in names if k in r))
out['episodes'] = rows

# 3) 2010~ 주간 회귀 (대시보드와 같은 식) vs 13주 비중첩 회귀
def ols(yv, X):
    X = np.column_stack([np.ones(len(yv)), X]); b = np.linalg.lstsq(X, yv, rcond=None)[0]; e = yv - X @ b
    se = np.sqrt(np.diag(e @ e / (len(yv)-X.shape[1]) * np.linalg.inv(X.T @ X)))
    return b[1:], se[1:], 1 - e @ e / ((yv-yv.mean()) @ (yv-yv.mean()))
def reg(h, start, k):
    ws = [w for w in allw if w >= start and all(w in WK[f] for f in ('real', 'be', 'wti', 'usd', k))]
    ws = ws[::h]; Y = []; X = []
    for a, b in zip(ws, ws[1:]):
        Y.append((val(k, b)/val(k, a)-1)*100)
        X.append([(val('real', b)-val('real', a))*100, (val('be', b)-val('be', a))*100, (val('wti', b)/val('wti', a)-1)*100, (val('usd', b)/val('usd', a)-1)*100])
    return ols(np.array(Y), np.array(X)), len(Y)
share = 0.778
print('\n시나리오: 10년물 +100bp(실질 77.8 / BEI 22.2), WTI +10%, 달러 0 → 예상 변화')
out['reg'] = {}
for k in names:
    line = []
    for h, start, lab in ((1, (2024, 45), '주간·2년'), (1, (2010, 30), '주간·16년'), (13, (2010, 30), '분기·16년')):
        (b, se, r2), n = reg(h, start, k)
        p = b[0]*100*share + b[1]*100*(1-share) + b[2]*10
        line.append(f'{lab} {p:+.1f}% (실질β {b[0]:+.3f}±{se[0]:.3f}, n{n})')
        out['reg'].setdefault(k, {})[lab] = dict(pred=round(p, 2), b=[round(x, 4) for x in b], se=[round(x, 4) for x in se], n=n, r2=round(r2, 3))
    print(names[k], ' | '.join(line))
json.dump(out, open('v/out.json', 'w'), ensure_ascii=False, indent=0)
