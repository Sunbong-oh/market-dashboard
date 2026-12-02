import json, runpy, contextlib, io
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('v/ana.py', run_name='x')
WK, allw, val, names, L, weekly = g['WK'], g['allw'], g['val'], g['names'], g['L'], g['weekly']
WK['ff'] = weekly(L('DFF'))
ep = [r for r in g['out']['episodes'] if r['start'] == '2021-12-31'][0]
EW0=g['wk'](ep['start']);EW1=g['wk'](ep['end'])
RG = {'asof': '2010.7~2026.11', 'ep': f"{ep['start']}~{ep['end']} 10년물 {ep['dy']:+}bp", 'k': {}}
for k in list(names)+['krw','usd']:
    ws = [w for w in allw if w >= (2010, 30) and all(w in WK[f] for f in ('y10', 'ff', k))]
    sl, se = [], []
    for off in range(13):
        s = ws[off::13]; x = []; y = []
        for a, b in zip(s, s[1:]):
            if (val('ff', b) - val('ff', a)) * 100 >= 25:
                x.append((val('y10', b) - val('y10', a)) * 100); y.append((val(k, b) / val(k, a) - 1) * 100)
        x, y = np.array(x), np.array(y); X = np.column_stack([np.ones(len(x)), x]); bb = np.linalg.lstsq(X, y, rcond=None)[0]
        e = y - X @ bb; v = e @ e / (len(y) - 2) * np.linalg.inv(X.T @ X)
        sl.append(bb[1]); se.append(np.sqrt(v[1, 1]))
    RG['k'][k] = dict(hike=round(float(np.mean(sl)) * 100, 2), hse=round(float(np.mean(se)) * 100, 2),
                      s22=round(((val(k,EW1)/val(k,EW0)-1)*100 if k in ('krw','usd') else ep[k]) / ep['dy'] * 100, 2), n=len(x))
    print(names.get(k,k), RG['k'][k])
json.dump(RG, open('v/rg.json', 'w'), ensure_ascii=False)
