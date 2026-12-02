import json,ast,datetime as dt,numpy as np
def L(s): return {x['date']:float(x['value']) for x in json.load(open('d/'+s+'.json'))['observations'] if x['value']!='.'}
def idx(s):
    r=ast.literal_eval(open(f'd/{s}.txt').read().strip().replace('\n',''))[1:]
    return {f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}":float(x[4]) for x in r}
def widx(c): return {f"{x['localDate'][:4]}-{x['localDate'][4:6]}-{x['localDate'][6:]}":float(x['closePrice']) for x in json.load(open(f'd/W{c}.json'))}
def wk(d): y,w,_=dt.date.fromisoformat(d).isocalendar();return (y,w)
def weekly(m):
    o={}
    for d in sorted(m): o[wk(d)]=m[d]
    return o
F={k:weekly(v) for k,v in dict(y10=L('DGS10'),real=L('DFII10'),be=L('T10YIE'),wti=L('DCOILWTICO'),usd=L('DTWEXBGS'),spx=L('SP500'),
 ixic=widx('.IXIC'),kospi=idx('KOSPI'),kosdaq=idx('KOSDAQ'),n225=widx('.N225'),ssec=widx('.SSEC'),twii=widx('.TWII'),hsi=widx('.HSI')).items()}
base=['y10','real','be','wti','usd','spx','kospi']
keys=sorted(k for k in F['y10'] if all(k in F[f] for f in base))
pairs=[(a,b) for a,b in zip(keys,keys[1:]) if (b[0]*53+b[1])-(a[0]*53+a[1])<=2]
def d(k,mode):
    return {p:((F[k][p[1]]-F[k][p[0]])*100 if mode=='bp' else (F[k][p[1]]/F[k][p[0]]-1)*100) for p in pairs if p[0] in F[k] and p[1] in F[k]}
REAL,BE,WTI,USD,Y=d('real','bp'),d('be','bp'),d('wti','pct'),d('usd','pct'),d('y10','bp')
def ols(R,facs):
    ps=[p for p in pairs if p in R and all(p in f for f in facs)]
    y=np.array([R[p] for p in ps]);X=np.column_stack([np.ones(len(ps))]+[[f[p] for p in ps] for f in facs])
    b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b;s2=e@e/(len(y)-X.shape[1]);se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)))
    return b[1:],se[1:],1-e@e/((y-y.mean())@(y-y.mean())),len(y)
names=dict(spx='S&P 500',ixic='나스닥',kospi='코스피',kosdaq='코스닥',n225='닛케이',ssec='상하이',twii='대만',hsi='항셍')
# 실제 3개월(8/14~11/13 주간) 요인 변화
a=[p for p in pairs if p[0]>=(2026,33)]
tot=lambda R:sum(R.get(p,0) for p in a)
fac={'real':tot(REAL),'be':tot(BE),'wti':tot(WTI),'usd':tot(USD),'y10':tot(Y)}
print('3개월 요인 누적(주간 합): 실질 %.0fbp, BEI %.0fbp, 10년 %.0fbp, WTI %.1f%%, 달러 %.1f%%'%(fac['real'],fac['be'],fac['y10'],fac['wti'],fac['usd']))
print('\n새 모형 [실질금리, 기대인플레(BEI), 유가, 달러] — 계수(t)')
M={}
for k,n in names.items():
    R=d(k,'pct');b,se,r2,nn=ols(R,[REAL,BE,WTI,USD]);M[k]=(b,se)
    pred=b[0]*fac['real']+b[1]*fac['be']+b[2]*fac['wti']+b[3]*fac['usd'];act=tot(R)
    print(f"{n:6s} 실질+10bp {b[0]*10:+.2f}(t{b[0]/se[0]:+.1f}) BEI+10bp {b[1]*10:+.2f}(t{b[1]/se[1]:+.1f}) 유가+10% {b[2]*10:+.2f}(t{b[2]/se[2]:+.1f}) 달러+1% {b[3]:+.2f}(t{b[3]/se[3]:+.1f}) R2 {r2:.2f} | 3개월 모형 {pred:+.1f}% 실제 {act:+.1f}%")
json.dump({k:dict(name=names[k],b=[float(x) for x in M[k][0]],se=[float(x) for x in M[k][1]]) for k in M},open('b/idx_new.json','w'),ensure_ascii=False)
