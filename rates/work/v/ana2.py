import json, runpy
import numpy as np
g = runpy.run_path('v/ana.py', run_name='x')  # 데이터 재사용(출력 반복됨)
WK, allw, val, names, L, weekly = g['WK'], g['allw'], g['val'], g['names'], g['L'], g['weekly']
WK['ff'] = weekly(L('DFF'))
print('\n=== 연준 인상기(13주 중 기준금리 +25bp 이상) vs 그 외: 13주 수익률 ~ 10년물 변화(bp) 기울기 (100bp당 %) ===')
res = {}
for k in names:
    ws = [w for w in allw if w >= (2010, 30) and all(w in WK[f] for f in ('y10', 'ff', k))]
    out = {'hike': ([], []), 'other': ([], [])}
    for off in range(13):  # 13개 시작점 평균(비중첩 표본 13세트)
        s = ws[off::13]
        for a, b in zip(s, s[1:]):
            grp = 'hike' if (val('ff', b) - val('ff', a)) * 100 >= 25 else 'other'
            out[grp][0].append((val('y10', b) - val('y10', a)) * 100); out[grp][1].append((val(k, b) / val(k, a) - 1) * 100)
    line = []
    for grp, (x, y) in out.items():
        x, y = np.array(x), np.array(y); b = np.polyfit(x, y, 1)
        res.setdefault(k, {})[grp] = dict(slope100=round(b[0]*100, 2), n=len(x) // 13)
        line.append(f"{grp} {b[0]*100:+.1f}%/100bp (분기 n≈{len(x)//13})")
    print(names[k], ' | '.join(line))
json.dump(res, open('v/out2.json', 'w'), ensure_ascii=False)
