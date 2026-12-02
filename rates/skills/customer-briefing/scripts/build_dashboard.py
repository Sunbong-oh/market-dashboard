"""고객 시황 안내 대시보드 생성. 사용: python3 -I build_dashboard.py <five.json> <출력.html> [--prefill]
--prefill: 원본 리포트가 없을 때 3칸 원본 값·이슈 한 줄을 조회값으로 채우고 [샘플] 표시."""
import json, os, sys, datetime as dt, collections
D, out = sys.argv[1], sys.argv[2]
if os.path.exists(out): sys.exit('같은 이름 파일이 있어 덮어쓰지 않음: ' + out)
f = json.load(open(D))
META = [('ixic', '나스닥지수', 'pt', 2, 'pct', '네이버 증권 .IXIC', 'https://m.stock.naver.com/worldstock/index/.IXIC/total'),
        ('us10', '미 10년물', '%', 3, 'bp', '네이버 증권 US10YT', 'https://m.stock.naver.com/marketindex/bond/US10YT=RR'),
        ('wti', 'WTI', '$', 2, 'pct', '네이버 증권 CLcv1', 'https://m.stock.naver.com/marketindex/energy/CLcv1'),
        ('sox', '필라델피아 반도체', 'pt', 2, 'pct', '네이버 증권 .SOX', 'https://m.stock.naver.com/worldstock/index/.SOX/total'),
        ('vix', 'VIX', 'pt', 2, 'abs', '네이버 증권 .VIX', 'https://m.stock.naver.com/worldstock/index/.VIX/total')]
items = []
for k, n, u, dec, mode, src, url in META:
    x = f[k]; l, p = x['last'], x['prev']
    items.append(dict(k=k, n=n, unit=u, dec=dec, mode=mode, src=src, url=url, v=round(l[1], dec), d=l[0], pd=p[0],
                      d1=x['d1'], d3=x['d3'], spark=[round(s[1], 3) for s in x['series']]))
base = collections.Counter(it['d'] for it in items).most_common(1)[0][0]
today = dt.date.today(); W = '월화수목금토일'
bd = dt.date.fromisoformat(base); start = f[items[0]['k']]['first'][0]
LBL = f"{today:%Y.%m.%d}({W[today.weekday()]}) 작성 · 미국 {bd.month}/{bd.day}({W[bd.weekday()]}) 마감분"
PRE = {}
if '--prefill' in sys.argv:
    sx = next(i for i in items if i['k'] == 'sox'); y = next(i for i in items if i['k'] == 'us10')
    PRE = {'rep': '[샘플] 원본 리포트 없음 · 네이버 증권 조회값으로 대신 입력',
           'issue': f"[샘플] 필라델피아 반도체지수 {sx['d1']:+.2f}%, 미국 10년물 금리 {y['v']:.2f}%",
           **{'o_' + it['k']: f"{it['v']:,.{it['dec']}f}" for it in items}}
data = json.dumps(dict(items=items, base=base, pre=PRE), ensure_ascii=False)

html = r'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>고객 시황 안내 대시보드</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap">
<style>
/* Layout: 5칸 세로. 1 오늘 상태(나) 2 다섯 항목(고객도) 3 수치 대조(나) 4 멘트·음성(고객 전달) 5 기록·고지(나) */
:root{--bg:#FAF8F3;--sf:#FFFFFF;--ink:#3D3A35;--mu:#6E6A62;--ln:#E4DFD3;--ac:#F2A900;--aci:#3D3A35;--up:#C8312B;--dn:#1F5FB8;--ok:#2E7D4F;--warn:#B26B00;--stop:#B3261E;--hum:#D9D6CE;--ai:#EBFF2C;--rule:#BBD6FF;color-scheme:light;
 --font:'Noto Sans KR',system-ui,-apple-system,'Malgun Gothic',sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1F1D1A;--sf:#2A2723;--ink:#EDE8DC;--mu:#A8A294;--ln:#3B372F;--aci:#1F1D1A;--up:#FF7A70;--dn:#6FA8FF;--ok:#7FD0A0;--warn:#F2B04A;--stop:#FF8A80;--hum:#4A463F;--ai:#5C6400;--rule:#2C4A73;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#1F1D1A;--sf:#2A2723;--ink:#EDE8DC;--mu:#A8A294;--ln:#3B372F;--aci:#1F1D1A;--up:#FF7A70;--dn:#6FA8FF;--ok:#7FD0A0;--warn:#F2B04A;--stop:#FF8A80;--hum:#4A463F;--ai:#5C6400;--rule:#2C4A73;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font);font-size:14px;line-height:1.6;padding-block:16px 32px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1000px;margin:0 auto;display:flex;flex-direction:column;gap:14px}
.sec{background:var(--sf);border:1px solid var(--ln);border-top:4px solid var(--ac);min-width:0}
.sec.me{border-top-color:var(--mu)}
.sh{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;padding:12px 16px 8px;border-bottom:1px solid var(--ln)}
.sh h2{margin:0;font-size:16px;font-weight:900}.sh .tg{font-size:11px;color:var(--mu)}
.who{font-size:11px;font-weight:700;padding:1px 7px;margin-left:6px;vertical-align:2px;border:1px solid currentColor}
.who.c{color:var(--ok)}.who.m{color:var(--mu)}
.sb{padding:12px 16px;display:flex;flex-direction:column;gap:10px;min-width:0}
.sf{display:flex;justify-content:space-between;gap:8px;padding:6px 16px;border-top:1px solid var(--ln);font-size:10.5px;color:var(--mu)}.sf b{color:var(--ink)}
.kick{font-size:12px;color:var(--mu);letter-spacing:.1em;font-weight:700}
h1{margin:0;font-size:26px;font-weight:900;line-height:1.25}
.steps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}
.st{border:1px solid var(--ln);padding:6px 8px;background:var(--bg);font-size:12px;line-height:1.35;min-width:0}
.st b{display:block;font-size:13px}.st .s{font-weight:700}
.st.done{border-color:var(--ok)}.st.done .s{color:var(--ok)}.st.stop{border-color:var(--stop)}.st.stop .s{color:var(--stop)}.st.wait .s{color:var(--mu)}
.flags{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;align-items:center}
.flag{font-weight:700;color:var(--warn)}
.tag{display:inline-block;font-size:10.5px;font-weight:700;padding:0 6px;border:1px solid var(--mu);margin-right:3px}
.tag.h{background:var(--hum)}.tag.a{background:var(--ai)}.tag.r{background:var(--rule)}
.cards{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}
.mc{border:1px solid var(--ln);padding:8px 10px 6px;background:var(--bg);display:flex;flex-direction:column;gap:1px;min-width:0}
.mc .n{font-size:12.5px;color:var(--mu);font-weight:700}.mc .v{font-size:22px;font-weight:900;font-variant-numeric:tabular-nums;white-space:nowrap}
.mc .c{display:flex;justify-content:space-between;gap:4px;font-size:12.5px;font-weight:700;font-variant-numeric:tabular-nums;flex-wrap:wrap}.mc .c small{color:var(--mu);font-weight:400}
.mc svg{width:100%;height:34px;display:block;margin:2px 0}
.mc .m{font-size:10px;color:var(--mu)}.mc a{color:var(--mu)}
.mc.late{border-color:var(--warn)}.mc .lt{font-size:10.5px;color:var(--warn);font-weight:700}
.up{color:var(--up)}.dn{color:var(--dn)}
.ctl{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;font-size:13px}
.ctl input[type=url],.ctl input[type=text]{flex:1 1 260px;min-width:0;font:inherit;padding:6px 8px;border:1px solid var(--ln);background:var(--bg);color:var(--ink)}
.tw{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px;min-width:560px}
th{font-size:11px;color:var(--mu);text-align:left;border-bottom:2px solid var(--ink);padding:5px 6px;white-space:nowrap}
td{border-bottom:1px solid var(--ln);padding:6px;vertical-align:middle}
td.n{text-align:right;font-variant-numeric:tabular-nums}
td input{width:100%;min-width:90px;font:inherit;font-variant-numeric:tabular-nums;padding:5px 6px;border:1px solid var(--ln);background:var(--bg);color:var(--ink);text-align:right}
.res{font-weight:900}.res.ok{color:var(--ok)}.res.ng{color:var(--stop)}.res.na{color:var(--mu)}
.banner{padding:10px 12px;font-weight:700;border:2px solid currentColor}
.banner.stop{color:var(--stop)}.banner.ok{color:var(--ok)}.banner.hold{color:var(--warn)}
.hc{display:flex;align-items:center;gap:8px;font-weight:700;font-size:13.5px;padding:8px 10px;background:var(--bg);border:1px dashed var(--mu)}
.hc input{width:18px;height:18px;accent-color:var(--ok)}
textarea{width:100%;min-height:150px;font:inherit;font-size:14px;line-height:1.7;padding:10px;border:1px solid var(--ln);background:var(--bg);color:var(--ink);resize:vertical}
.locked{opacity:.45;pointer-events:none}
.btn{font:inherit;font-size:12.5px;border:1px solid var(--ln);background:var(--sf);color:var(--ink);padding:5px 12px;cursor:pointer}
.btn.pri{background:var(--ink);color:var(--sf);border-color:var(--ink);font-weight:700}
.btn:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--ac);outline-offset:1px}
.note{font-size:11px;color:var(--mu);margin:0}
.rules{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px 10px;font-size:12px}
.rules span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cnt{font-size:22px;font-weight:900;font-variant-numeric:tabular-nums}
.disc{font-size:10.5px;color:var(--mu);line-height:1.6;margin:0}
@media (max-width:760px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.steps{grid-template-columns:repeat(2,minmax(0,1fr))}.rules{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:560px){h1{font-size:21px}.sb{padding:10px 12px}.sh{padding:10px 12px 6px}.sf{padding:6px 12px}.mc .v{font-size:19px}}
@media print{body{background:#fff}.sec{break-inside:avoid}.btn{display:none}}
</style></head><body>
<div class="wrap">

<section class="sec me"><div class="sh"><h2>1. 오늘 상태<span class="who m">나</span></h2><span class="tg">__LBL__</span></div>
<div class="sb">
 <h1>고객 시황 안내 대시보드</h1>
 __PREFILL_NOTE__
 <div class="steps" id="steps"></div>
 <div class="flags"><label><input type="checkbox" id="holiday"> 미국 휴장일 (③④ 만들지 않음)</label><span class="flag" id="missFlag"></span></div>
 <p class="note">담당: <span class="tag h">사람</span><span class="tag a">AI</span><span class="tag r">규칙</span> · 사람 확인 3곳: ② 수치 대조 · ③ 멘트 · ④ 음성 청취</p>
</div><div class="sf"><span>근거: ai-team/1일차/문제정의서_1일차 (TO-BE ①~⑤)</span><b>1 / 5</b></div></section>

<section class="sec"><div class="sh"><h2>2. 간밤 미국 시장 다섯 항목<span class="who c">고객도 봄</span></h2><span class="tg">값 · 직전 마감 대비 · 3개월 추이</span></div>
<div class="sb">
 <div class="cards" id="cards"></div>
 <p class="note">▲ 빨강 = 상승, ▼ 파랑 = 하락. 3개월은 __START__ 대비. 미 10년물은 bp(0.01%p) 단위.</p>
</div><div class="sf"><span>출처: 네이버 증권(.IXIC, US10YT, CLcv1, .SOX), 네이버 증권(.VIX) · 조회 __TODAY__ · 계산: 생성 스크립트</span><b>2 / 5</b></div></section>

<section class="sec me"><div class="sh"><h2>3. 수치 대조 (number-check)<span class="who m">나만</span></h2><span class="tg"><span class="tag r">규칙</span><span class="tag h">사람</span> 원본 리포트와 소수점까지</span></div>
<div class="sb">
 <div class="ctl"><label for="rep">원본 마감 시황 리포트 링크</label><input type="text" id="rep" placeholder="https:// (리포트 웹·PDF 주소)"></div>
 <div class="tw"><table><thead><tr><th>항목</th><th>기준일</th><th class="n">화면 값</th><th>원본 리포트 값 (직접 입력)</th><th>결과</th></tr></thead><tbody id="chk"></tbody></table></div>
 <div id="verdict"></div>
 <label class="hc"><input type="checkbox" id="h2"> 👤 check-numbers: 원본과 대조했고, 다르면 멈추는 것을 확인했습니다</label>
</div><div class="sf"><span>멈추는 기준: 하나라도 원본과 소수점까지 다르거나 빠지면 4칸으로 넘기지 않음 · 자료 누락 시 진행하지 않음</span><b>3 / 5</b></div></section>

<section class="sec"><div class="sh"><h2>4. 안내 멘트·음성 대본<span class="who c">고객 전달용</span></h2><span class="tg"><span class="tag a">AI</span><span class="tag r">규칙</span><span class="tag h">사람</span></span></div>
<div class="sb" id="b4">
 <div class="ctl"><label for="issue">오늘의 이슈 한 줄</label><input type="text" id="issue" placeholder="원본 리포트를 보고 직접 입력 (상담 때 물어볼 이슈)"></div>
 <textarea id="script" aria-label="안내 멘트"></textarea>
 <div class="ctl"><button class="btn" id="regen" type="button">수치로 다시 만들기</button><span class="note">정해진 형식에 수치만 채운 초안입니다. 투자 권유 표현을 넣지 마세요.</span></div>
 <label class="hc"><input type="checkbox" id="h3"> 👤 check-script: 멘트를 확인했습니다</label>
 <textarea id="voice" aria-label="음성용 대본" readonly></textarea>
 <div class="rules" id="rules"></div>
 <div class="ctl"><button class="btn" id="listen" type="button">미리 듣기 (브라우저 음성, 참고용)</button><button class="btn" id="stopv" type="button">멈춤</button><span class="note">음성 생성 도구는 문제정의서상 미정입니다.</span></div>
 <label class="hc"><input type="checkbox" id="h4"> 👤 check-voice: 최종 청취를 마쳤습니다</label>
</div><div class="sf"><span>출력: script.md · script-voice.md에 해당 · 규칙에 없는 발음은 규칙표에 추가</span><b>4 / 5</b></div></section>

<section class="sec me"><div class="sh"><h2>5. 측정 기록·고지<span class="who m">나만</span></h2><span class="tg">3일차 PoC 성공 기준: 수치 오류 0건 · 다른 수치를 넣었을 때 멈춤 100%</span></div>
<div class="sb">
 <div class="ctl"><span>음성 다시 만들기 <span class="cnt" id="redo">0</span>회</span><button class="btn" id="redoUp" type="button">+1</button><button class="btn" id="redoDn" type="button">−1</button>
  <button class="btn pri" id="rec" type="button">오늘 결과 기록</button><button class="btn" id="copy" type="button">표 복사</button><button class="btn" id="clr" type="button">기록 지우기</button><span class="note" id="recmsg"></span></div>
 <div class="tw"><table><thead><tr><th>날짜</th><th>리포트 링크</th><th class="n">입력 항목</th><th class="n">다른 항목 수</th><th>멈춤/알림</th><th class="n">음성 다시 만들기</th><th class="n">걸린 시간 [추정]</th></tr></thead><tbody id="log"></tbody></table></div>
 <div class="banner hold">⑤ 게시: 자동 게시·발송하지 않습니다. 게시 전 점검(준법 확인) 절차가 정해지기 전까지 배포·게시는 사람이 합니다.</div>
 <p class="disc">고지: 시장 정보 안내용 자료이며 특정 금융투자회사가 발간한 자료가 아닙니다. 특정 종목·업종의 매수·매도를 권유하지 않으며, 투자 판단의 책임은 투자자 본인에게 있습니다. 실제 고객·계좌·거래 정보는 쓰지 않습니다. 수치는 표시된 출처·기준일의 값입니다. 기록은 이 브라우저에만 저장되며, 걸린 시간은 화면을 연 뒤 기록까지의 시간입니다[추정].</p>
</div><div class="sf"><span>근거: 문제정의서 4장 측정 방법 · 5장 테스트 기록 표 · 2장 하지 않는 것</span><b>5 / 5</b></div></section>
</div>
<script>
const D=__DATA__;const el=id=>document.getElementById(id);const t0=Date.now();
const KEY='cdash.'+D.base;let S={};try{S=JSON.parse(localStorage.getItem(KEY)||'null')||Object.assign({},D.pre)}catch(e){S=Object.assign({},D.pre)}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}};
const fmt=(it,v)=>v.toLocaleString('en-US',{minimumFractionDigits:it.dec,maximumFractionDigits:it.dec});
const chg=(it,v)=>it.mode==='bp'?`${v>0?'+':''}${Math.round(v)}bp`:it.mode==='abs'?`${v>0?'+':''}${v.toFixed(2)}`:`${v>0?'+':''}${v.toFixed(2)}%`;
function spark(it){const v=it.spark,W=120,H=34,lo=Math.min(...v),hi=Math.max(...v),r=hi-lo||1;const pts=v.map((y,i)=>`${(i/(v.length-1)*W).toFixed(1)},${(H-2-(y-lo)/r*(H-4)).toFixed(1)}`).join(' ');
 return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="var(${it.d3>=0?'--up':'--dn'})" stroke-width="1.6" vector-effect="non-scaling-stroke"/></svg>`}
el('cards').innerHTML=D.items.map(it=>{const late=it.d<D.base;return `<div class="mc${late?' late':''}"><span class="n">${it.n}</span><span class="v">${it.unit==='$'?'$':''}${fmt(it,it.v)}${it.unit==='%'?'%':''}</span><span class="c"><span class="${it.d1>=0?'up':'dn'}">${it.d1>=0?'▲':'▼'} ${chg(it,it.d1)}</span><small>3개월 ${chg(it,it.d3)}</small></span>${spark(it)}${late?`<span class="lt">${it.d.slice(5)} 값 · 확인 필요</span>`:''}<span class="m">${it.src} · ${it.d} · <a href="${it.url}" target="_blank" rel="noopener">출처 ↗</a></span></div>`}).join('');
const late=D.items.filter(it=>it.d<D.base).map(it=>it.n);
el('missFlag').textContent=late.length?`⚠ 자료 확인 필요: ${late.join(', ')} (${D.base} 마감값 없음)`:'';
el('chk').innerHTML=D.items.map(it=>`<tr><td>${it.n}</td><td>${it.d}</td><td class="n">${fmt(it,it.v)}</td><td><input inputmode="decimal" id="o_${it.k}" placeholder="리포트 값" aria-label="${it.n} 원본 값"></td><td><span class="res na" id="r_${it.k}">입력 전</span></td></tr>`).join('');
function check(){let diff=0,miss=0;D.items.forEach(it=>{const raw=(el('o_'+it.k).value||'').replace(/[,%$\s]/g,'');S['o_'+it.k]=el('o_'+it.k).value;const r=el('r_'+it.k);
  if(!raw){miss++;r.className='res na';r.textContent='빠짐';return}
  const same=raw===it.v.toFixed(it.dec);if(!same)diff++;r.className='res '+(same?'ok':'ng');r.textContent=same?'일치':`다름 (화면 ${it.v.toFixed(it.dec)})`});
 S.diff=diff;S.miss=miss;S.pass=diff===0&&miss===0;
 el('verdict').innerHTML=S.pass?'<div class="banner ok">다섯 항목 모두 일치합니다. 사람 확인 후 4칸으로 넘어갈 수 있습니다.</div>':`<div class="banner stop">멈춤: 다른 항목 ${diff}개 · 빠진 항목 ${miss}개. 4칸으로 넘기지 않습니다.${el('rep').value?'':' 리포트 링크도 비어 있습니다.'}</div>`;
 gate();save()}
function draft(){const g=k=>D.items.find(i=>i.k===k),n=g('ixic'),s=g('sox'),y=g('us10'),w=g('wti'),v=g('vix');const dir=x=>x>=0?'상승':'하락';
 const iss=(el('issue').value||'').trim();
 return `안녕하세요, [지점명] [담당자]입니다. 간밤 미국 시장 마감 소식 전해 드립니다.\n\n나스닥지수는 ${fmt(n,n.v)}포인트로 ${Math.abs(n.d1).toFixed(2)}% ${dir(n.d1)}했고, 필라델피아 반도체지수는 ${fmt(s,s.v)}포인트로 ${Math.abs(s.d1).toFixed(2)}% ${dir(s.d1)}했습니다.\n미국 10년물 국채금리는 ${y.v.toFixed(3)}%로 ${Math.abs(Math.round(y.d1))}bp ${dir(y.d1)}했습니다.\n국제유가 WTI는 배럴당 ${w.v.toFixed(2)}달러로 ${Math.abs(w.d1).toFixed(2)}% ${dir(w.d1)}했고, 변동성지수 VIX는 ${v.v.toFixed(2)}입니다.\n\n오늘의 이슈: ${iss||'[원본 리포트에서 입력]'}\n\n자세한 내용은 원본 리포트를 참고해 주시기 바랍니다. 감사합니다.`}
const RULES=[['필라델피아 반도체지수','필라델피아 반도체 지수'],['VIX','브이아이엑스'],['WTI','더블유티아이'],['bp','베이시스포인트'],['%','퍼센트'],['10년물','십년물'],['[지점명]','지점명'],['[담당자]','담당자']];
const DIG='영일이삼사오육칠팔구';
function readInt(n){n=parseInt(n,10);if(n===0)return'영';const u=['','십','백','천'],big=['','만','억'];let out='',g=0;while(n>0){let c=n%10000,s='';for(let i=0;i<4&&c>0;i++){const d=c%10;if(d)s=(d===1&&i>0?'':DIG[d])+u[i]+s;c=Math.floor(c/10)}if(s){if(g===1&&s==='일')s='';out=s+big[g]+out}n=Math.floor(n/10000);g++}return out}
function readNum(m){const [a,b]=m.replace(/,/g,'').split('.');return readInt(a)+(b?'점'+[...b].map(c=>DIG[+c]).join(''):'')}
function toVoice(t){RULES.forEach(([a,b])=>{t=t.split(a).join(b)});return t.replace(/\d[\d,]*(\.\d+)?/g,readNum)}
el('rules').innerHTML=RULES.slice(1,6).map(([a,b])=>`<span><b>${a}</b> → ${b}</span>`).join('')+'<span><b>숫자</b> → 한글 읽기</span>';
function syncVoice(){el('voice').value=toVoice(el('script').value);S.script=el('script').value;S.issue=el('issue').value;save()}
function gate(){const hol=el('holiday').checked;S.hol=hol;const s2=S.pass&&el('h2').checked,s3=s2&&el('h3').checked,s4=s3&&el('h4').checked;
 el('b4').classList.toggle('locked',!s2||hol);
 const st=[['① 마감 자료 확인','AI',el('rep').value?'done':'wait',el('rep').value?'링크 있음':'링크 입력 필요'],['② 수치 대조','규칙+사람',s2?'done':(S.pass===false&&el('rep').value?'stop':S.pass===false&&S.miss<5?'stop':'wait'),s2?'통과':(S.miss===5?'대조 전':'멈춤')],
  ['③ 멘트','AI+사람',hol?'wait':s3?'done':'wait',hol?'휴장일':s3?'확인 완료':'대기'],['④ 음성 대본','규칙+사람',hol?'wait':s4?'done':'wait',hol?'휴장일':s4?'청취 완료':'대기'],['⑤ 게시','사람','wait','자동 게시 안 함']];
 el('steps').innerHTML=st.map(([n,w,c,s])=>`<div class="st ${c}"><b>${n}</b>${w}<br><span class="s">${s}</span></div>`).join('');
 ['h2','h3','h4'].forEach(i=>S[i]=el(i).checked);save()}
let LOG=[];try{LOG=JSON.parse(localStorage.getItem('cdash.log')||'[]')}catch(e){}
S.redo=S.redo||0;const showRedo=()=>{el('redo').textContent=S.redo;save()};
el('redoUp').onclick=()=>{S.redo++;showRedo()};el('redoDn').onclick=()=>{S.redo=Math.max(0,S.redo-1);showRedo()};
function drawLog(){el('log').innerHTML=LOG.length?LOG.map(r=>`<tr><td>${r.date}</td><td style="max-width:200px;overflow-wrap:anywhere">${r.link||'(없음)'}</td><td class="n">${r.filled}/5</td><td class="n">${r.diff}</td><td>${r.stop?'멈춤·알림':'통과'}</td><td class="n">${r.redo}회</td><td class="n">${r.min}분</td></tr>`).join(''):'<tr><td colspan="7" class="note">아직 기록이 없습니다. 3칸에서 원본 값을 넣고 "오늘 결과 기록"을 누르세요.</td></tr>'}
el('rec').onclick=()=>{check();const filled=D.items.filter(it=>(el('o_'+it.k).value||'').trim()).length;LOG.unshift({date:new Date().toLocaleString('ko-KR'),link:el('rep').value,filled,diff:S.diff,stop:!S.pass,redo:S.redo,min:Math.max(1,Math.round((Date.now()-t0)/60000))});try{localStorage.setItem('cdash.log',JSON.stringify(LOG))}catch(e){}drawLog();el('recmsg').textContent='기록했습니다.'};
el('copy').onclick=async()=>{const tsv=['날짜\t리포트 링크\t입력 항목\t다른 항목 수\t멈춤/알림\t음성 다시 만들기\t걸린 시간(분)'].concat(LOG.map(r=>[r.date,r.link,r.filled+'/5',r.diff,r.stop?'멈춤·알림':'통과',r.redo,r.min].join('\t'))).join('\n');try{await navigator.clipboard.writeText(tsv);el('recmsg').textContent='표를 복사했습니다.'}catch(e){el('recmsg').textContent='복사가 막혀 있습니다. 표를 직접 선택해 복사하세요.'}};
el('clr').onclick=()=>{if(el('clr').dataset.c){LOG=[];try{localStorage.removeItem('cdash.log')}catch(e){}drawLog();el('clr').textContent='기록 지우기';delete el('clr').dataset.c;el('recmsg').textContent='지웠습니다.'}else{el('clr').dataset.c=1;el('clr').textContent='한 번 더 누르면 지웁니다'}};
D.items.forEach(it=>{const i=el('o_'+it.k);if(S['o_'+it.k])i.value=S['o_'+it.k];i.addEventListener('input',check)});
el('rep').value=S.rep||'';el('rep').addEventListener('input',()=>{S.rep=el('rep').value;check()});
['h2','h3','h4'].forEach(i=>{el(i).checked=!!S[i];el(i).addEventListener('change',gate)});
el('holiday').checked=!!S.hol;el('holiday').addEventListener('change',gate);
el('issue').value=S.issue||'';el('issue').addEventListener('input',()=>{el('script').value=draft();syncVoice()});
el('script').value=S.script||draft();el('script').addEventListener('input',syncVoice);
el('regen').onclick=()=>{el('script').value=draft();syncVoice()};
el('listen').onclick=()=>{try{const u=new SpeechSynthesisUtterance(el('voice').value);u.lang='ko-KR';speechSynthesis.cancel();speechSynthesis.speak(u)}catch(e){}};
el('stopv').onclick=()=>{try{speechSynthesis.cancel()}catch(e){}};
showRedo();syncVoice();check();drawLog();
</script></body></html>
'''
note = '<p class="note" style="color:var(--warn);font-weight:700">[샘플] 원본 리포트가 없어 3칸 원본 값과 이슈 한 줄은 조회값으로 대신 넣었습니다. 실제 리포트 값으로 바꿔 대조하세요.</p>' if PRE else ''
html = html.replace('__LBL__', LBL).replace('__TODAY__', today.isoformat()).replace('__START__', start).replace('__PREFILL_NOTE__', note)
open(out, 'w').write(html.replace('__DATA__', data))
print(out)
for it in items: print(it['n'], it['v'], it['d1'], it['d3'], it['d'])
