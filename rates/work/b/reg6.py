import json,ast,subprocess,os,datetime as dt
S0,S1=os.environ.get('RATES_START','20241101'),os.environ.get('RATES_END','20261113')  # update.py 가 오늘까지로 넘긴다
import numpy as np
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
F={k:weekly(v) for k,v in dict(y10=L('DGS10'),real=L('DFII10'),be=L('T10YIE'),wti=L('DCOILWTICO'),krw=L('DEXKOUS'),usd=L('DTWEXBGS'),
 spx=L('SP500'),ixic=widx('.IXIC'),kospi=idx('KOSPI'),kosdaq=idx('KOSDAQ'),n225=widx('.N225'),ssec=widx('.SSEC'),twii=widx('.TWII'),hsi=widx('.HSI')).items()}
base=['y10','real','be','wti','krw','usd','spx','kospi']
keys=sorted(k for k in F['y10'] if all(k in F[f] for f in base))
pairs=[(a,b) for a,b in zip(keys,keys[1:]) if (b[0]*53+b[1])-(a[0]*53+a[1])<=2]
def pc(S): return {(a,b):(S[b]/S[a]-1)*100 for a,b in pairs if a in S and b in S}
Y={p:(F['y10'][p[1]]-F['y10'][p[0]])*100 for p in pairs}
SPX=pc(F['spx']);WTI=pc(F['wti']);KRW=pc(F['krw']);USD=pc(F['usd']);KOS=pc(F['kospi'])
# --- poor man's sign restriction (Jarocinski-Karadi 2020): 금리와 S&P가 반대 방향=긴축형, 같은 방향=성장형
YM={p:(F['real'][p[1]]-F['real'][p[0]])*100 for p in pairs}
YG={p:(F['be'][p[1]]-F['be'][p[0]])*100 for p in pairs}
nm_=ng_=len(pairs)
share=float(np.cov([YM[p] for p in pairs],[Y[p] for p in pairs])[0,1]/np.var([Y[p] for p in pairs],ddof=1))
print('실질금리 몫',round(share,3))
acc=[0]
def ols(y,X):
    X=np.column_stack([np.ones(len(y)),X]);b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b
    s2=e@e/(len(y)-X.shape[1]);se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)));r2=1-e@e/((y-y.mean())@(y-y.mean()))
    r=lambda v:[round(float(x),4) for x in v]
    return dict(n=len(y),b=r(b[1:]),se=r(se[1:]),t=[round(float(b[i]/se[i]),2) for i in range(1,len(b))],r2=round(float(r2),3),wvol=round(float(y.std()),2))
def fit(R,facs,cap=30):
    ps=[p for p in pairs if p in R and abs(R[p])<cap and all(p in f for f in facs)]
    y=np.array([R[p] for p in ps]);Xf=np.column_stack([[f[p] for p in ps] for f in facs])
    m=ols(y,Xf);m['dropped']=sum(1 for p in pairs if p in R and abs(R[p])>=cap);return m
names=dict(spx='S&P 500',ixic='나스닥',kospi='코스피',kosdaq='코스닥',n225='닛케이 225',ssec='상하이종합',twii='대만 가권',hsi='항셍')
IDX={}
for k,n in names.items():
    m=fit(pc(F[k]),[YM,YG,WTI,USD],99);m['name']=n;IDX[k]=m
    print(f"{n:8s} 긴축형 {m['b'][0]:+.4f}(t {m['t'][0]:+.2f})  성장형 {m['b'][1]:+.4f}(t {m['t'][1]:+.2f})  유가 {m['b'][2]:+.3f}  달러 {m['b'][3]:+.3f}  R2 {m['r2']}")
MAC={'usd':fit(USD,[YM,YG,WTI],99),'krw':fit(KRW,[YM,YG,WTI],99)}
for k,v in MAC.items(): print(k,v['b'],v['t'],v['r2'])
codes=open('b/codes.txt').read().split()+['0039P0']
old=json.load(open('b/reg3.json'))['st']
ST={};PS={}
for c in codes:
    t=subprocess.run(['curl','-s','-m','30',f'https://api.finance.naver.com/siseJson.naver?symbol={c}&requestType=1&startTime={S0}&endTime={S1}&timeframe=day'],capture_output=True,text=True).stdout.strip()
    r=ast.literal_eval(t.replace('\n',''))[1:]
    S=weekly({f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}":float(x[4]) for x in r})
    PS[c]=pc(S)
    m=fit(pc(S),[YM,YG,WTI,KRW,KOS],30);m['name']=old.get(c,{}).get('name','매드업')
    if m['n']>=8: ST[c]=m
for c in ['003490','089590','009150','005930']:
    if c in ST: print(c,ST[c]['name'],ST[c]['b'],ST[c]['t'])
SEC={'반도체':['005930','000660','042700','058470','007660','222800','009150'],'2차전지':['373220','086520','247540','006400'],'자동차':['005380','000270','012330'],
'은행·보험':['105560','055550','086790','032830'],'조선·방산':['329180','009540','042660','012450'],'전력기기·발전설비':['034020','010120','267260','119850'],
'바이오':['207940','068270','028300','196170','214450'],'인터넷·게임·광고':['035420','035720','259960','0039P0'],'정유·화학':['010950','096770','011170','011780','051910','009830'],
'항공':['003490','089590'],'건설·지주':['000720','028260'],'전력(유틸리티)':['015760'],'소비재':['090430','097950'],'로봇':['277810']}
SR={}
for sname,mem in SEC.items():
    port={}
    for p in pairs:
        v=[PS[c][p] for c in mem if c in PS and p in PS[c] and abs(PS[c][p])<30]
        if v: port[p]=sum(v)/len(v)
    m=fit(port,[YM,YG,WTI,KRW,KOS],99);m['name']=sname;m['members']=[[c,ST[c]['name']] for c in mem if c in ST];SR[sname]=m
    print(f"{sname:10s} n{m['n']} 긴축 {m['b'][0]:+.3f}(t{m['t'][0]:+.1f}) 성장 {m['b'][1]:+.3f}(t{m['t'][1]:+.1f}) 유가 {m['b'][2]:+.3f}(t{m['t'][2]:+.1f}) 환율 {m['b'][3]:+.3f}(t{m['t'][3]:+.1f}) 코스피 {m['b'][4]:+.2f}(t{m['t'][4]:+.1f}) R2 {m['r2']}")
json.dump(dict(sec=SR,idx=IDX,mac=MAC,st=ST,share=round(share,3),nm=nm_,ng=ng_),open('b/reg4.json','w'),ensure_ascii=False)
