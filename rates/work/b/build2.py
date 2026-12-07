import json,re
old=open('tpl.html').read()
css=old[old.index('<style>')+7:old.index('</style>')]
js=old[old.index('<script>')+8:old.index('</script>')]
def cut(a,b,src=old):
    i=src.index(a);j=src.index(b,i);return src[i:j]
# ---------- reuse pieces
scen=cut('<div class="inputs">','<p class="lim" id="chain"></p>')+'<p class="lim" id="chain"></p>'
idxcard=cut('<div class="card">\n  <h4>① 지수별','\n\n <div class="card">\n  <h4>② 내 종목')
stockcard=cut('<div class="card">\n  <h4>② 내 종목','\n\n <div class="box"><h4>읽는 법')
readme=cut('<div class="box"><h4>읽는 법</h4>','\n</div>\n<div class="pf"><span>출처: 네이버 금융(국내 종목')
flow=cut('<!-- 6c 달러·유출 -->','<!-- 7 일정 -->')
korea=cut('<div class="tw"><table>\n  <thead><tr><th>경로</th>','</table></div>')+'</table></div>'
disc=cut('<!-- 8 고지 -->','</section>')+'</section>'
idxcard=idxcard.replace('① 지수별 예상 영향 (%)','국가(지수)별 예상 영향 (%)')
stockcard=stockcard.replace('② 내 종목','내 종목')
flow=flow.replace('<h2>7. 달러 강세 지속과 미국 외 시장 자금 유출 가능성</h2>','<h2>3-2. 시장 자금 유출 가능성과 달러 강세 지속 여부</h2>').replace('<b>8 / 10</b>','<b>3-2</b>')

for a,b in [('<tr><td>원/달러</td><td class="n">1,361.89</td><td class="n">+1.4%</td><td class="n">−3.9%</td><td class="n">−6.8%</td></tr>','<tr><td>원/달러</td><td class="n">1,331.70</td><td class="n">−0.8%</td><td class="n">−6.1%</td><td class="n">−11.1%</td></tr>'),
 ('FRED DTWEXBGS·DEXKOUS·DEXUSEU·DEXJPUS 11/6','FRED DTWEXBGS·DEXUSEU·DEXJPUS·DEXTAUS 11/6, 원/달러는 네이버 11/13'),
 ('원/달러는 2026.6.5 고점 1,555.96 대비 −12.5%','원/달러는 2026.6.5 고점 1,559.5(네이버) 대비 −14.6%'),
 ('미 2년물 4.73% vs 한은 3.00%','미 2년물 4.864%(11/12) vs 한은 3.00%'),
 ('<tr><td>원화</td><td><span class="pill part">◐ 부분</span></td><td>6월 고점 대비 −12.5%이나 최근 1개월 +1.4% 약세</td><td>6월 이후 원화는 강세였고 최근 약세로 돌아선 단계. 급격한 이탈 신호는 아님</td></tr>','<tr><td>원화</td><td><span class="pill off">○ 미충족</span></td><td>6월 고점 대비 −14.6%, 최근 1개월 −0.8%(네이버 11/13 1,331.70)</td><td>원화는 강세 흐름. 주가 급락에도 환율로 본 자금 이탈 신호는 약함</td></tr>')]:
    assert flow.count(a)==1,a
    flow=flow.replace(a,b)

R4=json.load(open('reg4.json'))
SEC={k:{kk:vv for kk,vv in m.items() if kk in('name','b','se','t','r2','n','members')} for k,m in R4['sec'].items()}
MINI=json.load(open('mini.json'))
# 다음 FOMC 금리 확률(fw.json). update.py 가 연방기금 선물 가격으로 매일 계산해 덮어쓴다. 처음 값은 CME 화면 12/1.
import datetime as _dt
from zoneinfo import ZoneInfo as _Z
FW=json.load(open('fw.json'))
_m=_dt.date.fromisoformat(FW['meet']);_et=_dt.datetime(_m.year,_m.month,_m.day,14,0,tzinfo=_Z('America/New_York'));_kr=_et.astimezone(_Z('Asia/Seoul'))
_wd='월화수목금토일'
FW['et']=_et.isoformat();FW['ml']=f'{_m.month}월 {_m.day}일'
def _rg(d): return f"{FW['lo']+d:.2f}~{FW['lo']+d+.25:.2f}%"
def _pc(v,b=False): return f'<b class="red">{v:.1f}%</b>' if b else f'{v:.1f}%'
FWHEAD='<thead><tr><th>목표금리</th>'+''.join(f'<th class="n">{a}<br>{b}</th>' for a,b,_ in FW['hist'])+'</tr></thead>'
_rows=[(0,'인하 '+_rg(-.25),'−25bp'),(1,_rg(0)+' (현재, 동결)',''),(2,_rg(.25),'+25bp'),(3,_rg(.5),'+50bp')]
_show=[r for r in _rows if r[0]==1 or any(h[2][r[0]]>0 for h in FW['hist'])]
FWBODY='<tbody>'+''.join(f'<tr><td>{n}'+(f' <b class="red">{t}</b>' if t else '')+'</td>'+''.join(f'<td class="n">{_pc(h[2][i],j==0 and i>=2 and h[2][i]>0)}</td>' for j,h in enumerate(FW['hist']))+'</tr>' for i,n,t in _show)+'</tbody>'

# ---------- remove old line() charts & data
a=js.index('function line(id,lid,series,o){');b=js.index('const p2=v=>')
js=js[:a]+js[b:]
js=re.sub(r"^line\('c[1-6]'.*\n",'',js,flags=re.M)
js=js.replace('const D=__DATA__;\n','')
# sector rendering hooked into sim()
js=js.replace(" bars(el('cidx'),it,'지수별 예상 영향');"," bars(el('cidx'),it,'지수별 예상 영향');\n renderSec(ym,yg,x2,krw,kos,rt);")
js=js.replace("let S={codes:DEF.slice(),custom:[],off:[],ioff:[]};","let S={codes:DEF.slice(),custom:[],off:[],ioff:[],soff:[]};")
js=js.replace("S={codes:DEF.slice(),custom:[],off:[],ioff:S.ioff};","S={codes:DEF.slice(),custom:[],off:[],ioff:S.ioff,soff:S.soff||[]};")
js=js.replace("cmp();\nsim();","")
NEWJS=r'''
const SEC=__SEC__;
function renderSec(ym,yg,x2,krw,kos,rt){
 if(!S.soff)S.soff=[];const el=id=>document.getElementById(id),ks=Object.keys(SEC);
 el('schips').innerHTML=ks.map(k=>`<label><input type="checkbox" data-k="${k}" ${S.soff.includes(k)?'':'checked'}>${k}</label>`).join('');
 el('schips').querySelectorAll('input').forEach(c=>c.onchange=()=>{const k=c.dataset.k;S.soff=c.checked?S.soff.filter(z=>z!==k):S.soff.concat(k);save();sim()});
 const f=[ym,yg,x2,krw,kos];
 bars(el('csec'),ks.filter(k=>!S.soff.includes(k)).map(k=>{const m=SEC[k],v=dot(m.b,f),h=hw(m.se,f);return {key:k,label:k,v,lo:v-h,hi:v+h,solid:(v-h>0)||(v+h<0)}}),'업종별 예상 영향');
 const B=(m,i,u)=>{const s=Math.abs(m.t[i])>=2,v=m.b[i]*u,a=Math.min(85,Math.abs(v)/2.5*85*(s?1:.45));return `<td class="n hm ${s?'sig':'ns'}" title="t=${m.t[i]}" style="background:color-mix(in srgb, ${v>=0?'var(--k-spx)':'var(--on)'} ${a.toFixed(0)}%, transparent)">${(v>0?'+':'')+v.toFixed(2)}</td>`};
 el('sectab').innerHTML=ks.map(k=>{const m=SEC[k];return `<tr><td><b>${k}</b><br><span class="sub">${m.members.map(x=>x[1]).join(', ')}</span></td>${B(m,0,10)}${B(m,1,10)}${B(m,2,10)}${B(m,3,1)}<td class="n ${Math.abs(m.t[4])>=2?'sig':'ns'}">${m.b[4].toFixed(2)}</td><td class="n">${(m.r2*100).toFixed(0)}%</td></tr>`}).join('');
}
// ---- mini charts (3개월)
const MINI=__MINI__;
const FW=__FW__;
function fmtv(c,v){return c.u==='원'?v.toLocaleString('ko-KR',{minimumFractionDigits:1,maximumFractionDigits:1}):v.toFixed(c.f)}
function chg(c){const a=c.d[0][1],b=c.d[c.d.length-1][1];if(c.mode==='pct')return ((b/a-1)*100>=0?'+':'')+((b/a-1)*100).toFixed(1)+'%';if(c.mode==='bp')return ((b-a)*100>=0?'+':'')+Math.round((b-a)*100)+'bp';if(c.mode==='bpabs')return ((b-a)>=0?'+':'')+Math.round(b-a)+'bp';return ((b-a)>=0?'+':'')+(b-a).toFixed(2)}
function minis(){
 const g=document.getElementById('minis');
 g.innerHTML=MINI.map((c,i)=>{const l=c.d[c.d.length-1];return `<div class="mini"><div class="mh"><span>${c.n}</span><span class="hv" id="hv${i}"></span></div><div class="mv"><b>${fmtv(c,l[1])}${c.u&&c.u!=='원'&&c.u!=='bp'?'<small>'+c.u+'</small>':c.u==='원'?'<small>원</small>':c.u==='bp'?'<small>bp</small>':''}</b><span class="mc">${chg(c)} <small>${c.monthly?'12개월':'3개월'}</small></span></div><div class="ms" id="ms${i}"></div><div class="mf">${c.src} · ${l[0]}</div></div>`}).join('');
 MINI.forEach((c,i)=>{const el=document.getElementById('ms'+i),W=260,H=74,p={l:2,r:2,t:6,b:6};const v=c.d.map(x=>x[1]);let lo=Math.min(...v),hi=Math.max(...v);if(hi===lo){hi+=.5;lo-=.5}
  const X=j=>p.l+j/(c.d.length-1)*(W-p.l-p.r),Y=x=>H-p.b-(x-lo)/(hi-lo)*(H-p.t-p.b);
  let pts=c.d.map((x,j)=>[X(j),Y(x[1])]);if(c.step){const s=[];pts.forEach((q,j)=>{if(j)s.push([q[0],pts[j-1][1]]);s.push(q)});pts=s}
  const ps=pts.map(q=>q[0].toFixed(1)+','+q[1].toFixed(1)).join(' ');
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${c.n} 추이"><line x1="0" x2="${W}" y1="${Y(c.d[0][1])}" y2="${Y(c.d[0][1])}" stroke="var(--grid)" stroke-dasharray="3 3"/><polygon points="${p.l},${H-p.b} ${ps} ${W-p.r},${H-p.b}" fill="var(--accent)" opacity=".14"/><polyline points="${ps}" fill="none" stroke="var(--ink)" stroke-width="1.6" vector-effect="non-scaling-stroke"/><line class="cx" x1="0" x2="0" y1="0" y2="${H}" stroke="var(--muted)" visibility="hidden" vector-effect="non-scaling-stroke"/></svg><span class="mx">${fmtv(c,Math.max(...v))}</span><span class="mn">${fmtv(c,Math.min(...v))}</span><i class="dot" style="left:calc(${(X(c.d.length-1)/W*100).toFixed(2)}% - 4px);top:${(Y(v[v.length-1])/H*100).toFixed(1)}%"></i>`;
  const svg=el.querySelector('svg'),cx=el.querySelector('.cx'),hv=document.getElementById('hv'+i);
  el.onpointermove=e=>{const r=svg.getBoundingClientRect(),j=Math.max(0,Math.min(c.d.length-1,Math.round((e.clientX-r.left)/r.width*(c.d.length-1))));cx.setAttribute('x1',X(j));cx.setAttribute('x2',X(j));cx.setAttribute('visibility','visible');hv.textContent=`${c.d[j][0].slice(5)} ${fmtv(c,c.d[j][1])}`};
  el.onpointerleave=()=>{cx.setAttribute('visibility','hidden');hv.textContent=''};
 });
}
// ---- FedWatch 입력
let fwRedraw=null;
function fw(){
 const DEF={fwd:FW.when,fwc:String(FW.p[0]),fw0:String(FW.p[1]),fw1:String(FW.p[2]),fw2:String(FW.p[3])},ids=Object.keys(DEF),FK='fw.'+FW.when;
 let F=DEF;try{const x=JSON.parse(localStorage.getItem(FK)||'null');if(x)F=x}catch(e){}
 ids.forEach(i=>document.getElementById(i).value=F[i]??'');
 const rg=d=>`${(FW.lo+d).toFixed(2)}~${(FW.lo+d+.25).toFixed(2)}%`,seg=[['fwc','인하',rg(-.25),'var(--k-spx)'],['fw0','동결',rg(0),'var(--muted)'],['fw1','+25bp 인상',rg(.25),'var(--accent)'],['fw2','+50bp 인상',rg(.5),'var(--on)']];
 const draw=keep=>{const g=i=>parseFloat(document.getElementById(i).value)||0,tot=seg.reduce((a,x)=>a+g(x[0]),0),out=document.getElementById('fwout'),big=document.getElementById('fwbig');
  if(keep){const o={};ids.forEach(i=>o[i]=document.getElementById(i).value);try{localStorage.setItem(FK,JSON.stringify(o))}catch(e){}}
  const when=document.getElementById('fwd').value;
  if(!tot){big.innerHTML='';out.innerHTML='<p class="lim">확률을 입력하면 여기에 그려집니다.</p>';return}
  const top=seg.map(x=>({k:x,v:g(x[0])})).filter(x=>x.v>0).sort((a,b)=>b.v-a.v).slice(0,2);
  {const W=Math.max(300,Math.min(560,big.clientWidth||560)),k=Math.max(.68,W/560),H=Math.round(304*Math.max(.8,k)),m={l:6,r:6,t:Math.round(58*k),b:48},bs=seg.filter(x=>g(x[0])>0||x[0]==='fw0'),n=bs.length,bw=Math.min(120,(W-m.l-m.r)/n*0.55),X=i=>m.l+(i+.5)*(W-m.l-m.r)/n,Y=v=>H-m.b-v/100*(H-m.t-m.b);
   const rank=bs.map(x=>g(x[0])).slice().sort((p,q)=>q-p);
   let svg=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--muted)"/>`;
   [25,50,75,100].forEach(v=>svg+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/>`);
   bs.forEach((x,i)=>{const v=g(x[0]),r=rank.indexOf(v),topN=v>0&&r<2,cx=X(i);
    svg+=`<rect x="${cx-bw/2}" y="${Y(v)}" width="${bw}" height="${Math.max(0,Y(0)-Y(v))}" fill="${x[3]}"><title>${x[2]} ${v}%</title></rect>`;
    svg+=`<text x="${cx}" y="${Y(v)-10}" text-anchor="middle" style="fill:${(x[0]==='fw1'||x[0]==='fw2')?'var(--on)':'var(--ink)'};font-weight:900;font-size:${Math.round((topN?(r===0?44:34):15)*k)}px">${v.toFixed(1)}%</text>`;
    svg+=`<text x="${cx}" y="${H-m.b+18}" text-anchor="middle" style="fill:var(--ink);font-weight:700;font-size:${Math.round(Math.max(11.5,14*k))}px">${x[2]}</text><text x="${cx}" y="${H-m.b+37}" text-anchor="middle" style="font-size:${Math.round((x[0]==='fw0'?13:17)*Math.max(.8,k))}px;font-weight:${x[0]==='fw0'?400:900};fill:${(x[0]==='fw1'||x[0]==='fw2')?'var(--on)':'var(--muted)'}">${x[1]}${x[0]==='fw0'?' (현재)':''}</text>`});
   const hk=g('fw1')+g('fw2'),hd=g('fw0'),ct=g('fwc'),vd=hk>=hd&&hk>=ct?`<span class="vd up">인상 ${hk.toFixed(1)}%</span>`:hd>=ct?`<span class="vd hold">동결 ${hd.toFixed(1)}%</span>`:`<span class="vd dn">인하 ${ct.toFixed(1)}%</span>`;
   const BP={fwc:['−25bp 인하','dn'],fw0:['동결','hold'],fw1:['+25bp 인상','up'],fw2:['+50bp 인상','up']},tp=seg.slice().sort((p,q)=>g(q[0])-g(p[0]))[0],bp=BP[tp[0]];
   big.innerHTML=`<div class="verdict">다음 FOMC 예상 ${vd}<span class="ml">가장 유력</span><span class="bpx ${bp[1]}">${bp[0]}</span><span class="ml">${tp[2]} · ${g(tp[0]).toFixed(1)}%</span></div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${FW.ml} FOMC 목표금리 확률: ${bs.map(x=>x[2]+' '+g(x[0])+'%').join(', ')}">${svg}</svg>`}
  const hike=g('fw1')+g('fw2');
  out.innerHTML=`<p class="fwsum">인상 확률 합계 <b class="red">${hike.toFixed(1)}%</b> · 동결 ${g('fw0').toFixed(1)}% · 인하 ${g('fwc').toFixed(1)}%${when?' · '+when+' 기준':''}${Math.abs(tot-100)>0.6?` · <span class="neg">합계 ${tot.toFixed(1)}%, 100%가 아님</span>`:''}</p>`};
 ids.forEach(i=>document.getElementById(i).addEventListener('input',()=>draw(true)));
 document.getElementById('fwclr').onclick=()=>{ids.forEach(i=>document.getElementById(i).value=DEF[i]);try{localStorage.setItem(FK,'null')}catch(e){}draw(false)};
 draw(false);fwRedraw=()=>draw(false);
 const dd=Math.ceil((new Date(FW.et)-new Date())/864e5);document.getElementById('dday').textContent=dd>0?`D-${dd}`:dd===0?'D-day':'종료';
}

function heroKpi(){
 const pick=[['us10','미 10년물'],['wti','WTI'],['krw','원/달러'],['kospi','코스피']],el=document.getElementById('hkpi');
 if(el)el.innerHTML=pick.map(([k,n])=>{const c=MINI.find(x=>x.k===k);if(!c)return'';const v=c.d.map(x=>x[1]),W=120,H=34,lo=Math.min(...v),hi=Math.max(...v),pts=v.map((y,i)=>`${(i/(v.length-1)*W).toFixed(1)},${(H-2-(y-lo)/(hi-lo||1)*(H-4)).toFixed(1)}`).join(' ');
  return `<div class="kp"><span class="kn">${n}</span><b>${fmtv(c,v[v.length-1])}${c.u==='%'?'%':''}</b><span class="kc">${chg(c)} · 3개월</span><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="var(--ink)" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg></div>`}).join('');
 document.querySelectorAll('[data-jump]').forEach(a=>a.addEventListener('click',()=>setTimeout(()=>document.getElementById('scen').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'}),60)));
}

// ---- 챗봇
const PREP={
q1:`<p><b>근거</b> 광의 달러지수(연준 DTWEXBGS) 현재 121.88(11/6). 주간 회귀 모형에서 유가 +10%는 달러지수 +0.32%(t=3.3)와 연관되고, 실질금리 변화는 뚜렷하지 않습니다(t=0.6).</p>
<p><b>계산</b> 유가 88.74→100달러(+12.7%), 10년물 5.10→5.00%(−10bp)를 넣으면 단기 반응은 <b class="red">+0.4~0.6%</b>, 달러지수 <b class="red">약 122.3~122.6</b>입니다(추정, 금리 성격에 따라 범위).</p>
<p><b>해석</b> 유가·금리가 지금 수준에 "고정"되는 것만으로는 달러가 크게 오르지 않습니다. 더 오르려면 연준 추가 인상으로 금리차가 벌어지거나 위험회피(VIX 급등)가 겹쳐야 합니다. 참고로 유가 100달러대·연준 급속 인상이 겹친 2022년에는 연초 115.41에서 9/26 128.45까지 <b>+11.3%</b> 올랐습니다. 같은 비율이면 상단은 약 135.6(가정에 따른 상단 참고치)입니다.</p>
<p class="cfoot">한계: 주간 반응 모형이라 수개월 누적 효과는 과소평가될 수 있음. ICE 달러인덱스(DXY)가 아닌 연준 광의 달러지수 기준. 출처: FRED, 대시보드 회귀(2024.11~2026.11).</p>`,
q2:`<p><b>근거</b> 광의 달러지수 121.88(11/6): 3개월 <b>+2.3%</b>, 1월 저점 117.44 대비 +3.8%. 다만 2025년 1월 고점 130.04보다는 6.3% 낮아 "강세 전환 초기"에 가깝습니다.</p>
<p><b>이유(데이터로 확인되는 것)</b><br>① <b>미 금리 급등</b>: 2년물 3개월 4.15→4.86%(+71bp). 9월 인상에 이어 12월 인상 확률 100%(CME) → 금리차 확대.<br>② <b>유가</b>: WTI 3개월 81→88.7달러, 10월 말 104달러. 모형상 유가 상승은 달러 강세와 함께 움직임.<br>③ <b>위험회피</b>: 하이일드 스프레드 3개월 +59bp, VIX 11/5 28.2까지 급등.<br>④ <b>유로 약세</b>: EUR/USD 3개월 −3.5%.</p>
<p><b>해석</b> 달러 강세는 "미국만 금리를 더 올린다"는 기대가 중심입니다. 반면 원화는 3개월 −6.1%(원/달러 하락)로 오히려 강해, 한국은 수출 호조가 달러 강세를 상쇄하고 있습니다.</p>
<p class="cfoot">한계: 지정학(중동 전쟁 관련 보도)·정책 뉴스의 직접 효과는 정량화하지 못함. 출처: FRED, 네이버, CME FedWatch(12/1).</p>`};
const CTX=`오늘 2026-11-13. 대시보드 데이터(출처·시점 포함):
- 미 10년물 5.103%, 2년물 4.864% (네이버, 11/12). 연방기금 목표 3.75~4.00% (9/16 +25bp, 10/28 동결 10-2).
- CME FedWatch(12/1 07:02 CT): 12/9 회의 4.00~4.25% 88.4%, 4.25~4.50% 11.6%, 동결 0%. 1개월 전(10/30) 동결 29.3%.
- WTI 근월물 88.74달러(네이버 11/12 종가, 10/30 104.12). 광의 달러지수 121.88(FRED 11/6, 3개월 +2.3%). 원/달러 1,331.70(11/13, 3개월 -6.1%). EUR/USD 1.1154(3개월 -3.5%).
- 코스피 5,448.22(11/13, 6/22 고점 대비 -40.2%), S&P 500 7,619(11/11). VIX 17.49, 하이일드 스프레드 3.30%.
- 근원 PCE 3.12%(9월), CPI 4.08%(10월), 10년 BEI 2.24%, 실업률 4.1%. 한국은행 기준금리 3.00%(보도), 11/26 금통위.
- IMF 성장률 2026/2027: 한국 3.3/2.8, 미국 2.3/2.3, 중국 4.5/4.0.
- 주간 회귀(2024.11~2026.11, 105주). 금리 변화는 실질금리(DFII10)와 기대인플레(T10YIE) 몫으로 분리(과거 78:22). 업종 유의 계수: 유가 +10%에 한국전력 -2.9%, 항공 -2.1%, 바이오 -1.3%; 원/달러 +1%에 건설·지주 -0.8%. 지수: 유가 +10%에 코스피 -2.0%, 닛케이 -1.9%, 대만 -1.5%, S&P -1.0%; 실질금리 +10bp는 상하이 -0.4%, 항셍 -0.7%만 유의. 최근 3개월 코스피 하락의 대부분은 모형 밖 요인(반도체 이익 우려 등).`;
const RULES=`너는 이 금리·유가 시나리오 대시보드의 질문 답변 도우미다. 한국어로, 6~10줄 이내, "근거 수치 → 해석 → 한계" 순서로 답한다. 아래 데이터와 simulate 도구 결과만 숫자로 쓰고, 데이터에 없는 수치는 만들지 말고 "확인 못함"이라고 쓴다. 추정은 (추정)이라고 표시한다. 투자 권유를 하지 않는다. 시나리오 질문(금리·유가가 변하면?)은 simulate 도구로 계산해 답한다.\n\n`+CTX;
function scen(x1,x2,rt){const w=rt==='m'?1:rt==='g'?0:SH,ym=w*x1,yg=(1-w)*x1,usd=dot(MC.usd.b,[ym,yg,x2]),krw=dot(MC.krw.b,[ym,yg,x2]),kos=dot(IX.kospi.b,[ym,yg,x2,usd]);
 const r=v=>Math.round(v*100)/100,idx={},sec={};Object.keys(IX).forEach(k=>idx[IX[k].name]=r(dot(IX[k].b,[ym,yg,x2,usd])));Object.keys(SEC).forEach(k=>sec[k]=r(dot(SEC[k].b,[ym,yg,x2,krw,kos])));
 return {입력:{미10년물_bp:x1,WTI_pct:x2,금리성격:rt==='m'?'긴축형':rt==='g'?'성장형':'과거평균'},주간반응_추정_pct:{광의달러지수:r(usd),원달러:r(krw),코스피:r(kos)},지수_pct:idx,업종_pct:sec,주의:'주간 수익률 회귀의 평균 반응(추정). 대부분 계수는 통계적으로 약함.'}}
let SMP=null,CT=null;const turns=[];
function bub(role,html,isText){const d=document.createElement('div');d.className='bb '+role;if(isText)d.textContent=html;else d.innerHTML=html;document.getElementById('clog').appendChild(d);return d}
async function ask(q,key){
 const cin=document.getElementById('cin'),send=document.getElementById('csend'),stop=document.getElementById('cstop');
 bub('me',q,true);
 if(key&&PREP[key]){bub('bot',PREP[key]);turns.push({role:'user',content:q},{role:'assistant',content:document.getElementById('clog').lastChild.textContent});return}
 if(!SMP){const k=/달러/.test(q)&&/(강|이유|왜)/.test(q)?'q2':/달러/.test(q)&&/(100|유가|고정|얼마)/.test(q)?'q1':null;
  if(k){bub('bot',PREP[k]);return}
  bub('bot','<p>이 주소에서는 위 예시 질문에만 답할 수 있어요. 자유 질문은 claude.ai에서 이 대시보드를 열면 Claude가 데이터로 답합니다.</p>');return}
 const out=bub('bot','생각 중…',true);out.classList.add('wait');send.disabled=true;stop.hidden=false;CT=new AbortController();
 turns.push({role:'user',content:q});while(turns.length>8)turns.shift();
 const lim=await SMP.limits().catch(()=>null),opts={cache:false,signal:CT.signal,onText:({text})=>{out.classList.remove('wait');out.textContent=text}};
 if(lim&&lim.tools)opts.tools=[{name:'simulate',description:'금리·유가 충격을 넣으면 대시보드 회귀 모형으로 달러지수·원달러·코스피·국가지수·업종의 주간 예상 변화율(%)을 돌려준다.',inputSchema:{type:'object',properties:{y10_bp:{type:'number',description:'미 10년물 변화(bp)'},wti_pct:{type:'number',description:'WTI 변화율(%)'},rate_type:{type:'string',enum:['m','g','x'],description:'m=긴축형, g=성장형, x=과거평균'}},required:['y10_bp','wti_pct']},execute:i=>scen(Number(i.y10_bp)||0,Number(i.wti_pct)||0,['m','g','x'].includes(i.rate_type)?i.rate_type:'m')}];
 try{const {text,truncated}=await SMP([{role:'user',content:RULES},...turns],opts);out.textContent=text+(truncated?'\n(답이 길어 잘렸습니다)':'');turns.push({role:'assistant',content:text})}
 catch(e){out.classList.remove('wait');const m={not_granted:'Claude 사용이 허용되지 않아 답할 수 없어요. 예시 질문은 계속 쓸 수 있어요.',sampling_disabled:'이 계정에서는 Claude를 쓸 수 없어요.',rate_limited:'질문이 많아 잠시 쉬어야 해요. 조금 뒤 다시 보내 주세요.',refused:'이 질문에는 답할 수 없어요. 다르게 물어봐 주세요.',session_expired:'다시 로그인해야 해요.'};
  if(e.code==='cancelled'){out.textContent=(e.text||'')+'\n(중지됨)'}else{out.textContent=(e.text?e.text+'\n':'')+(m[e.code]||'답을 받지 못했어요. 다시 보내 주세요.')}
  turns.pop();if(['not_granted','sampling_disabled','not_declared','capability_disabled'].includes(e.code)){SMP=null;document.getElementById('cnote').textContent='예시 질문에만 답할 수 있어요.'}}
 finally{send.disabled=false;stop.hidden=true;cin.focus()}
}
function chatInit(){
 document.querySelectorAll('.qchip').forEach(b=>b.onclick=()=>ask(b.textContent.trim(),b.dataset.q));
 document.getElementById('cform').addEventListener('submit',e=>{e.preventDefault();const v=document.getElementById('cin').value.trim();if(!v)return;document.getElementById('cin').value='';ask(v,null)});
 document.getElementById('cstop').onclick=()=>CT&&CT.abort();
 if(window.claude&&window.claude.use)window.claude.use('sample').then(f=>{if(f){SMP=f;document.getElementById('cnote').textContent='자유 질문은 Claude가 이 대시보드 데이터로 답합니다(첫 질문 때 허용을 묻고, 내 Claude 사용량을 씁니다).'}}).catch(()=>{});
 else document.getElementById('cnote').textContent='예시 질문을 누르면 대시보드 데이터로 계산한 답을 보여 줍니다. 자유 질문은 claude.ai 버전에서 가능합니다.';
}
// ---- 탭
const TABS=['country','overview','sector'];
function show(){let h=(location.hash||'').slice(1);if(!TABS.includes(h))h='country';
 TABS.forEach(t=>{document.getElementById('t-'+t).hidden=t!==h;const b=document.querySelector(`.tabs a[href="#${t}"]`);b.setAttribute('aria-current',t===h?'page':'false')});
 const slot=document.querySelector(`#t-${h} .scslot`);if(slot)slot.appendChild(document.getElementById('scen'));
 requestAnimationFrame(()=>{if(h==='overview'&&fwRedraw)fwRedraw();if(h!=='overview'){sim();if(h==='country')cmp()}});
}
addEventListener('hashchange',()=>{show();scrollTo(0,0)});
minis();heroKpi();fw();sim();cmp();show();chatInit();
addEventListener('resize',()=>{clearTimeout(window._fr);window._fr=setTimeout(()=>{fwRedraw&&fwRedraw()},200)});
'''
NEWJS=NEWJS.replace('__SEC__',json.dumps(SEC,ensure_ascii=False)).replace('__MINI__',json.dumps(MINI,ensure_ascii=False)).replace('__FW__',json.dumps(FW,ensure_ascii=False))
js=js+NEWJS
# ---------- CSS additions
css+='''
[hidden]{display:none!important}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--bg)}
.topbar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--bg);border-bottom:2px solid var(--ink);display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;justify-content:space-between;padding-block:8px}
.brand{font-weight:900;font-size:15px}.brand small{font-weight:400;color:var(--muted);margin-left:6px;font-size:11.5px}
.tabs{display:flex;gap:4px;flex-wrap:wrap}
.tabs a{font-size:13px;text-decoration:none;color:var(--ink);padding:6px 12px;border:1px solid var(--line);background:var(--surface)}
.tabs a[aria-current=page]{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:700}
.tabs a:focus-visible{outline:2px solid var(--ink)}
.tab{display:flex;flex-direction:column;gap:20px}
.minis{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.mini{border:1px solid var(--line);padding:9px 10px 7px;display:flex;flex-direction:column;gap:2px;min-width:0;background:var(--surface)}
.mh{display:flex;justify-content:space-between;gap:6px;font-size:12px;color:var(--muted)}.hv{font-variant-numeric:tabular-nums;color:var(--ink)}
.mv{display:flex;justify-content:space-between;align-items:baseline;gap:6px}.mv b{font-size:19px;font-variant-numeric:tabular-nums}.mv small{font-size:11px;font-weight:400;margin-left:2px;color:var(--muted)}
.mc{font-size:12px;font-variant-numeric:tabular-nums;white-space:nowrap}
.ms{position:relative;height:74px;touch-action:none}.ms svg{width:100%;height:74px}
.ms .mx,.ms .mn{position:absolute;right:0;font-size:9.5px;color:var(--muted);background:var(--surface);padding:0 2px;line-height:1.2}.ms .mx{top:0}.ms .mn{bottom:0}
.ms .dot{position:absolute;width:8px;height:8px;border-radius:50%;background:var(--ink);transform:translateY(-50%);border:2px solid var(--surface)}
.mf{font-size:10px;color:var(--muted)}
.fomc{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:16px}
.dd{display:flex;align-items:baseline;gap:10px}.dd b{font-size:30px;font-weight:900}
.fwin{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px}
.fwin label{display:flex;flex-direction:column;gap:2px;font-size:11.5px;color:var(--muted)}
.fwin input{font:inherit;font-size:14px;padding:5px 7px;background:var(--bg);color:var(--ink);border:1px solid var(--line);width:100%}
.stk{display:flex;height:26px;border:1px solid var(--line);margin-top:4px}.stk span{display:block;height:100%}
.stkl{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;margin-top:6px}.stkl i{display:inline-block;width:10px;height:10px;margin-right:5px;vertical-align:-1px}
.fwsum{margin:6px 0 0;font-size:12.5px}
.imf{display:flex;flex-direction:column;gap:7px}
.imf .row{display:grid;grid-template-columns:70px minmax(0,1fr) 120px;gap:8px;align-items:center;font-size:12.5px}
.imf .bw{display:flex;flex-direction:column;gap:2px}.imf .bw span{display:block;height:9px}
.imf .b26{background:var(--ink)}.imf .b27{background:var(--accent)}
.imf .nums{font-variant-numeric:tabular-nums;color:var(--muted);text-align:right;font-size:12px}
.scen{border:1px solid var(--line);background:var(--surface);padding:12px 14px;display:flex;flex-direction:column;gap:10px}
.scen h3{margin:0;font-size:14px}
a.ext{color:var(--ink);font-weight:700}
.chat{border:1px solid var(--line);background:var(--bg);padding:14px;display:flex;flex-direction:column;gap:10px;max-width:46em}
.chq{font-size:18px;font-weight:900}
.chips2{display:flex;flex-direction:column;gap:6px}
.qchip{font:inherit;font-size:13.5px;text-align:left;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-left:4px solid var(--accent);padding:8px 12px;cursor:pointer;line-height:1.45}
.qchip:hover{border-color:var(--ink)}.qchip:focus-visible{outline:2px solid var(--accent)}
.clog{display:flex;flex-direction:column;gap:8px}
.clog:empty{display:none}
.bb{padding:10px 12px;font-size:13.5px;line-height:1.6;white-space:pre-wrap;max-width:100%;min-width:0;overflow-wrap:anywhere}
.bb.me{align-self:flex-end;background:var(--accent);color:var(--accent-ink);font-weight:700;max-width:85%}
.bb.bot{align-self:flex-start;background:var(--surface);border:1px solid var(--line);white-space:normal}
.bb.bot p{margin:0 0 6px}.bb.bot p:last-child{margin:0}.bb.bot .cfoot{font-size:11px;color:var(--muted)}
.bb.wait{color:var(--muted)}
.cform{display:flex;gap:6px}
.cform input{flex:1;min-width:0;font:inherit;font-size:14px;padding:8px 10px;background:var(--surface);color:var(--ink);border:1px solid var(--line)}
.cform input:focus-visible{outline:2px solid var(--accent)}
.btn.send{background:var(--ink);color:var(--surface);border-color:var(--ink);font-weight:700;padding:6px 14px}
.vh2{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.cnote{margin:0;font-size:11px;color:var(--muted)}

.hero{display:grid;grid-template-columns:minmax(0,1fr);gap:0;background:var(--surface);border:1px solid var(--line);position:relative;overflow:hidden}
.hero::before{content:"";position:absolute;left:0;top:0;bottom:0;width:10px;background:var(--accent)}
.hz{padding:30px 28px 24px 38px;display:flex;flex-direction:column;gap:14px;min-width:0}
.hk{font-size:12px;letter-spacing:.14em;color:var(--muted);font-weight:700}
.hero h1{margin:0;font-size:38px;line-height:1.22;font-weight:900;letter-spacing:-.02em;text-wrap:balance}
.hero h1 .hl{background:linear-gradient(transparent 70%,var(--accent) 70%)}.hero h1 .nw{white-space:nowrap}
.hlead{margin:0;font-size:15.5px;line-height:1.65;max-width:40em}
.headline{display:flex;align-items:stretch;border:2px solid var(--ink);width:fit-content;max-width:100%}
.headline .hdl{background:var(--accent);color:var(--accent-ink);font-weight:900;font-size:13px;padding:8px 12px;display:flex;align-items:center;white-space:nowrap}
.headline p{margin:0;padding:8px 14px;font-size:16px;font-weight:700;line-height:1.5}
.headline p b{font-weight:900}
.hcta{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
a.btn.go{text-decoration:none;background:var(--ink);color:var(--surface);border-color:var(--ink);font-weight:700;font-size:14px;padding:9px 16px}
a.btn.go:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.hgauge{padding:26px 26px 20px;border-left:1px solid var(--line);display:flex;flex-direction:column;gap:14px;background:var(--bg);min-width:0}
.gtitle{font-size:12px;letter-spacing:.1em;color:var(--muted);font-weight:700}
.gg{display:flex;flex-direction:column;gap:5px}
.gl{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:13px}.gl b{font-size:24px;font-weight:900;font-variant-numeric:tabular-nums}
.gbar{position:relative;height:10px;background:var(--line)}.gbar i{display:block;height:100%;background:var(--accent)}.gbar i.r{background:var(--on)}
.gbar em{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.gs{font-size:11.5px;color:var(--muted)}.gs b{color:var(--ink)}
.hkpi{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--line)}
.kp{padding:12px 14px 10px 18px;display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;column-gap:10px;align-items:end;border-left:1px solid var(--line);min-width:0}
.kp:first-child{border-left:0;padding-left:38px}
.kp .kn{grid-column:1/-1;font-size:11.5px;color:var(--muted)}
.kp b{font-size:20px;font-weight:900;font-variant-numeric:tabular-nums;white-space:nowrap}
.kp .kc{grid-column:1;font-size:11px;color:var(--muted);white-space:nowrap}
.kp svg{grid-column:2;grid-row:2/4;width:100%;height:34px;align-self:center}
@media (max-width:820px){.hero{grid-template-columns:1fr}.hgauge{border-left:0;border-top:1px solid var(--line)}.hkpi{grid-template-columns:repeat(2,minmax(0,1fr))}.kp:nth-child(3){border-left:0;padding-left:18px}.kp:nth-child(n+3){border-top:1px solid var(--line)}}
@media (max-width:560px){.headline{flex-direction:column}.headline .hdl{padding:5px 10px}.headline p{font-size:14.5px;padding:8px 10px}.inputs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 10px}.inputs label input{width:100%}.inputs .chk{grid-column:1/-1}.inputs .btn{grid-column:1/-1}.rtype label{flex-wrap:wrap}.rtype label .sub{flex-basis:100%;padding-left:22px}.presets{gap:5px}.hz{padding:20px 16px 18px 24px}.hero h1{font-size:25px}.hlead{font-size:14px}.hgauge{padding:16px 16px 14px 24px}.kp,.kp:first-child{padding:10px 10px 8px 14px}.kp:first-child{padding-left:24px}.kp b{font-size:17px}}

.lim{font-size:11.5px;line-height:1.55}
.box{font-size:12.5px}.box h4{font-size:12.5px}
.cl ul{font-size:13px}
.page.disc .ph{padding-block:8px 6px}.page.disc .ph h2{font-size:12.5px}.page.disc .ph .tag{display:none}
.page.disc .pb{padding-block:8px 10px}.page.disc .pb p{font-size:10.5px;line-height:1.6;color:var(--muted)}
.page.disc .pf{font-size:10px}
details.more{font-size:12px;border-top:1px dashed var(--line);padding-top:6px}
details.more>summary{cursor:pointer;color:var(--muted);font-weight:700;font-size:12px;list-style-position:inside}
details.more[open]>summary{margin-bottom:8px}
details.more table{font-size:11.5px}
.cap1{margin:0;font-size:12.5px;font-weight:700}
.vh{margin:4px 0 0;font-size:13px}
.sumbar{display:flex;height:30px;font-size:12.5px;font-weight:700;color:#fff;gap:2px}
.sumbar span{display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden}
.sumbar .on{background:var(--on)}.sumbar .part{background:var(--part)}.sumbar .off{background:var(--off)}
.sgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.sg{border:1px solid var(--line);border-top:5px solid var(--c);padding:8px 10px;display:flex;flex-direction:column;gap:2px;background:var(--surface);min-width:0}
.sg.on{--c:var(--on)}.sg.part{--c:var(--part)}.sg.off{--c:var(--off)}
.sg .t{font-size:11.5px;color:var(--muted)}.sg b{font-size:17px;font-variant-numeric:tabular-nums;line-height:1.25}.sg .st{font-size:11.5px;font-weight:700;color:var(--c)}
.hb{display:flex;flex-direction:column;gap:8px}
.hr{display:grid;grid-template-columns:120px minmax(0,1fr) 64px;gap:8px;align-items:center;font-size:12.5px}
.hl small{display:block;color:var(--muted);font-size:10.5px}
.hbw{height:16px;background:var(--bg);border:1px solid var(--line)}.hbw i{display:block;height:100%;background:var(--accent)}
.hr b{font-variant-numeric:tabular-nums;text-align:right;color:var(--on)}
td.hm{font-variant-numeric:tabular-nums}
.sub{font-size:11px}
@media (max-width:560px){.sgrid{grid-template-columns:repeat(2,minmax(0,1fr))}.hr{grid-template-columns:96px minmax(0,1fr) 56px}.sg b{font-size:15px}}

.fwhead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
a.btn.lnk{text-decoration:none;background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:700;font-size:13px;padding:6px 12px}
a.btn.lnk:focus-visible{outline:2px solid var(--ink)}
.fwbig{display:grid;grid-template-columns:1.4fr 1fr;gap:10px}
.bt{position:relative;border:1px solid var(--line);background:var(--bg);padding:10px 12px 12px 18px;display:flex;flex-direction:column;min-width:0;overflow:hidden}
.bt i{position:absolute;left:0;top:0;bottom:0;width:6px}
.bt .br{font-size:17px;font-weight:700;font-variant-numeric:tabular-nums}
.bt .bl{font-size:12px;color:var(--muted)}
.bt b{font-size:54px;line-height:1.05;font-weight:900;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.bt b small{font-size:24px;font-weight:700;margin-left:2px}
.bt.b2 b{font-size:40px}.bt.b2 .br{font-size:15px}
.cap summary{cursor:pointer;font-size:12.5px;color:var(--ink);font-weight:700}
.cap img{display:block;max-width:100%;height:auto;margin-top:8px;border:1px solid var(--line);background:#fff}
.fwchart svg{width:100%;height:auto;display:block}
.verdict{font-size:15px;font-weight:700;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.vd{font-size:30px;font-weight:900}
.verdict .ml{font-size:13px;color:var(--muted);font-weight:400}
.bpx{font-size:30px;font-weight:900;padding:0 10px;border:2px solid currentColor;line-height:1.25}
.bpx.up{color:var(--on)}.bpx.hold{color:var(--ink)}.bpx.dn{color:var(--k-spx)}.vd.up{color:var(--on)}.vd.hold{color:var(--ink)}.vd.dn{color:var(--k-spx)}
b.red{color:var(--on);font-weight:900}
.capfig{margin:0;display:flex;flex-direction:column;gap:6px}.capfig figcaption{font-size:12px;color:var(--muted)}
.capfig img{display:block;width:100%;max-width:100%;height:auto;border:1px solid var(--line);background:#fff}
@media (max-width:480px){.fwbig{grid-template-columns:1fr}.bt b{font-size:46px}.bt.b2 b{font-size:36px}}
@media (max-width:760px){.fomc{grid-template-columns:1fr}}
table.kv{min-width:0}table.kv td:first-child{white-space:nowrap;color:var(--muted);padding-right:14px;width:1%}table.kv td.n{white-space:normal;text-align:right}
@media (max-width:560px){table.stack{min-width:0}table.stack thead{display:none}table.stack tr{display:block;border-bottom:1px solid var(--line);padding:8px 0}table.stack td{display:block;border:0;padding:2px 0;text-align:left;white-space:normal}table.stack td:nth-child(-n+2){display:inline-block;margin-right:8px;vertical-align:middle}table.stack td:first-child{font-weight:700}table.stack td:nth-child(n+3)::before{content:attr(data-l);display:block;font-size:10.5px;color:var(--muted);margin-top:2px}.minis{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.mini{padding:7px 8px 5px}.mv{flex-direction:column;align-items:flex-start;gap:0}.mv b{font-size:17px}.ms,.ms svg{height:54px}.mh{font-size:11.5px}.hv{display:none}.pb{padding:12px}.ph{padding:12px 12px 8px}.pf{padding:8px 12px}.cl{padding:16px 14px}.card{padding:10px}.kd{padding:14px}table.kv td{padding:6px 4px}.topbar{gap:6px 8px}.brand{flex:1;font-size:14px}.brand small{display:none}.topbar #tv{padding:3px 8px}.tabs{order:3;width:100%;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.tabs a{white-space:nowrap;padding:5px 10px;font-size:12.5px}}
'''
# ---------- HTML
TOP='''<div class="topbar"><div class="brand">금리·유가 시나리오 대시보드<small>2026.11.13 기준</small></div>
<nav class="tabs" aria-label="섹션"><a href="#country">1 국가 민감도·자금흐름</a><a href="#overview">2 금리</a><a href="#sector">3 업종 민감도</a></nav>
<button class="btn" id="tv" aria-pressed="false">차트 ↔ 표</button></div>
'''
def pf(src,no): return f'<div class="pf"><span>{src}</span><b>{no}</b></div>'
COVER='''<section class="page">
<div class="cover">
 <div class="cl">
  <div class="kick">1-1 · 개요 · 2026.11.13 기준</div>
  <h1>가설이 현실이 됐다: 미 10년물 <em>5.10%</em>, WTI <em>88.74달러</em></h1>
  <ul>
   <li>미 10년물 5.103%(11/12), WTI 근월물 88.74달러로 가설과 같은 수준.</li>
   <li>12/9 FOMC: CME 인상 확률 <b class="red">100%</b>, 가장 유력 <b class="red">+25bp</b>(88.4%).</li>
   <li>인상 쪽 신호 8개 중 3개 충족·2개 부분. 기대인플레(2.24%)는 아직 안정.</li>
   <li>유가 상승은 미국보다 한국·일본 지수에 더 크게 불리. 업종은 한전·항공이 가장 민감.</li>
  </ul>
 </div>
 <aside class="kd" aria-label="KEY DATA">
  <h3>KEY DATA</h3>
  <div class="r"><span>미 10년물<small>네이버 · 11/12</small></span><b>5.103%</b></div>
  <div class="r"><span>미 2년물<small>네이버 · 11/12</small></span><b>4.864%</b></div>
  <div class="r"><span>연방기금 목표<small>FRED · 11/12</small></span><b>3.75~4.00%</b></div>
  <div class="r"><span>12월 인상 확률<small>CME FedWatch · 11/12</small></span><b>100%</b></div>
  <div class="r"><span>WTI 근월물<small>네이버(NYMEX) · 11/12 종가</small></span><b>$88.74</b></div>
  <div class="r"><span>근원 PCE 전년비<small>FRED · 9월</small></span><b>3.12%</b></div>
  <div class="r"><span>CPI 전년비<small>FRED · 10월</small></span><b>4.08%</b></div>
  <div class="r"><span>원/달러<small>네이버 · 11/13</small></span><b>1,331.70</b></div>
  <div class="r"><span>코스피<small>네이버 · 11/13</small></span><b>5,448.22</b></div>
  <div class="r"><span>한국은행 기준금리<small>언론 보도 · 10/22 동결</small></span><b>3.00%</b></div>
  <div class="note">조회 2026-11-13. 시장 가격은 네이버 증권(지연 시세), 통계는 FRED. 시리즈마다 마지막 관측일이 다르다.</div>
 </aside>
</div>
'''+pf('출처: 네이버 증권, FRED(St. Louis Fed), 연준 보도자료(2026.10.28), 한국은행 결정 관련 언론 보도.','1-1')+'</section>'
FOMC='''<section class="page">
<div class="ph"><h2>1-2. 다음 FOMC와 금리 인상 가능성</h2><span class="tag">CME FedWatch · 시장 대리지표</span></div>
<div class="pb">
 <div class="fomc">
  <div class="card"><h4>다음 FOMC</h4>
   <div class="dd"><b>__FWDAYS__</b><span class="pill part" id="dday"></span></div>
   <span class="sub">__FWWHEN__</span>
   <table class="kv"><tbody>
    <tr><td>현재 목표</td><td class="n"><b>__FWCUR__</b></td></tr>
    <tr><td>9/16</td><td class="n">+25bp 인상 (12–0)</td></tr>
    <tr><td>10/28</td><td class="n">동결 (10–2, Cook·Hammack 인상 주장)</td></tr>
    <tr><td>SEP 연말 금리</td><td class="n">4.1% (9월 전망, 6월 3.8%)</td></tr>
    <tr><td>한은 금통위</td><td class="n">11/26 (보도 기준)</td></tr>
   </tbody></table>
   <span class="sub">출처: 연준 보도자료 2026.10.28, 9/16 결정 관련 AP 계열 보도, 일정은 일정 사이트 다수 일치(연준 원문 대조 미실시).</span>
  </div>
  <div class="card"><div class="fwhead"><h4>다음 FOMC(__FWML__) 금리 확률 — __FWTITLE__</h4><a class="btn lnk" href="https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html" target="_blank" rel="noopener">CME FedWatch 열기 ↗</a></div>
   <div class="fwchart" id="fwbig"></div>
   <div id="fwout"></div>
   <div class="tw"><table style="min-width:0">
    __FWHEAD__
    __FWBODY__</table></div>
   <span class="sub">__FWNOTE__</span>
   <details class="cap"><summary>직접 값 넣어 보기 (CME 화면에서 옮겨 적기)</summary>
   <div class="fwin">
    <label>기준 시각<input id="fwd" type="text" placeholder="예: 11/13 09:00"></label>
    <label>인하 __R0__<input id="fwc" type="number" step="0.1" min="0" max="100" inputmode="decimal"></label>
    <label>동결 __R1__<input id="fw0" type="number" step="0.1" min="0" max="100" inputmode="decimal"></label>
    <label>+25bp __R2__<input id="fw1" type="number" step="0.1" min="0" max="100" inputmode="decimal"></label>
    <label>+50bp __R3__<input id="fw2" type="number" step="0.1" min="0" max="100" inputmode="decimal"></label>
    <label>&nbsp;<button class="btn" id="fwclr" type="button">__FWWHENS__ 값으로 되돌리기</button></label>
   </div></details>
  </div>
 </div>
 <div class="tw"><table>
  <thead><tr><th>시장 대리지표</th><th class="n">값</th><th class="n">실효 연방기금금리 3.88% 대비</th><th>출처·시점</th></tr></thead>
  <tbody>
   <tr><td>3개월 T-bill</td><td class="n">4.30%</td><td class="n">+42bp</td><td>FRED DGS3MO · 11/10</td></tr>
   <tr><td>6개월 T-bill</td><td class="n">4.38%</td><td class="n">+50bp</td><td>FRED DGS6MO · 11/10</td></tr>
   <tr><td>1년 국채</td><td class="n">4.56%</td><td class="n">+68bp</td><td>FRED DGS1 · 11/10</td></tr>
   <tr><td>2년 국채</td><td class="n">4.864%</td><td class="n">+98bp</td><td>네이버 · 11/12</td></tr>
  </tbody></table></div>
 <p class="lim">해석: 만기가 짧은 금리부터 정책금리보다 높아 시장은 향후 3~6개월 안의 추가 인상을 반영하고 있다. 2년물은 11/6 4.52%에서 11/12 4.86%로 일주일 새 34bp 올랐다. T-bill은 국채 공급·만기 프리미엄 영향을 받으므로 이 차이를 확률로 바꾸지 않았다. CME FedWatch의 12월 인상 확률 100%와 방향이 같다.</p>
</div>
'''+pf('출처: CME FedWatch(2026-12-01 07:02 CT 기준), FRED DFF·DGS3MO·DGS6MO·DGS1, 네이버 증권 US2YT, 연준 보도자료.','1-2')+'</section>'

_lab=f"{_m.month}월 {_m.day-1}~{_m.day}일";_sep=' 경제전망(SEP)·점도표 포함.' if _m.month in (3,6,9,12) else ''
for _a,_b in [('__FWDAYS__',_lab),('__FWWHEN__',f"결정 발표 {_m.month}/{_m.day}({_wd[_m.weekday()]}) 14:00 ET, 한국 시간 {_kr.month}/{_kr.day}({_wd[_kr.weekday()]}) {_kr:%H:%M}.{_sep}"),
  ('__FWCUR__',_rg(0)),('__FWML__',FW['ml']),('__FWTITLE__',FW['title']),('__FWHEAD__',FWHEAD),('__FWBODY__',FWBODY),('__FWNOTE__',FW['note']),
  ('__R0__',_rg(-.25)),('__R1__',_rg(0)),('__R2__',_rg(.25)),('__R3__',_rg(.5)),('__FWWHENS__',FW['when'].split(' ')[0])]:
    assert _a in FOMC,_a;FOMC=FOMC.replace(_a,_b)
MINIS='''<section class="page">
<div class="ph"><h2>1-3. 주요 지표 — 값과 최근 3개월</h2><span class="tag">2026.8.13 ~ 최신 · 월간 지표는 12개월</span></div>
<div class="pb">
 <div class="minis" id="minis"></div>
 <p class="lim">카드 위에 마우스를 올리면 날짜별 값이 보입니다. 점선은 기간 시작값, 위·아래 숫자는 기간 최고·최저입니다. WTI는 네이버의 NYMEX 근월물 선물이고, FRED 현물(DCOILWTICO)과는 같은 날에도 값이 다릅니다(11/3 현물 99.64달러, 선물 96.09달러).</p>
</div>
'''+pf('출처: 네이버 증권(미 10년·2년물, WTI 근월물, 원/달러, 코스피), FRED(DFEDTARU·DTWEXBGS·DFII10·T10YIE·VIXCLS·BAMLH0A0HYM2·SP500·PCEPILFE·CPIAUCSL), 조회 2026-11-13.','1-3')+'</section>'
CHECK='''<section class="page">
<div class="ph"><h2>1-4. 추가 금리 인상 여건 체크</h2><span class="tag">신호등 = 인상 쪽 신호의 강도</span></div>
<div class="pb">
 <div class="tw"><table>
  <thead><tr><th>신호</th><th>상태</th><th>근거 수치</th><th>읽는 법</th></tr></thead>
  <tbody>
   <tr><td>헤드라인 물가</td><td><span class="pill on">● 충족</span></td><td>CPI 4.08%(10월), 3개월 연율 5.7%</td><td>유가발 상승이 뚜렷. 다만 WTI가 10월 말 104달러에서 88.74달러로 내려와 다음 달부터 압력은 줄 수 있음(해석)</td></tr>
   <tr><td>근원 물가 확산</td><td><span class="pill part">◐ 부분</span></td><td>근원 PCE 3.12%(9월), 근원 CPI 2.87%(10월)</td><td>목표 상회. 3개월 연율이 계속 6개월 평균 위면 충족</td></tr>
   <tr><td>기대인플레이션 이탈</td><td><span class="pill off">○ 미충족</span></td><td>10년 BEI 2.24%(11/12), 3개월 변화 0bp</td><td>인상을 정당화하는 가장 강한 조건이 아직 없음</td></tr>
   <tr><td>고용·성장</td><td><span class="pill part">◐ 부분</span></td><td>실업률 4.1%(10월), 5~10월 월평균 +82천</td><td>과열은 아니나 정책 부담을 흡수할 여력은 있음</td></tr>
   <tr><td>시장의 인상 반영</td><td><span class="pill on">● 충족</span></td><td>CME 12월 인상 확률 100%(+25bp 88.4%, +50bp 11.6%, 12/1), 2년물 4.864%</td><td>시장은 12월 인상을 사실상 확정으로 본다. 연준이 동결하면 큰 충격(해석)</td></tr>
   <tr><td>장기금리의 긴축 대행</td><td><span class="pill off">○ 인상 필요 감소</span></td><td>10년물 5.103%, 실질 10년 2.78%(11/10)</td><td>장기금리가 이미 금융여건을 조인다. 일부는 기간프리미엄(0.87%p, 11/6)</td></tr>
   <tr><td>연준 위원 성향</td><td><span class="pill on">● 충족</span></td><td>10/28 10–2 인상 소수의견, 9월 SEP 연말 4.1%</td><td>12/9 점도표에서 확인 필요</td></tr>
   <tr><td>금융안정</td><td><span class="pill off">○ 제동 신호 없음</span></td><td>VIX 17.49(11/11), 하이일드 스프레드 3.30%(3개월 +59bp)</td><td>제동 요인은 아직 약함. 스프레드 오름세는 주시</td></tr>
  </tbody></table></div>
 <div class="two">
  <div class="box"><h4>인상이 가능한 조건</h4><ul><li>근원 PCE 3개월 연율이 3%를 넘어선다.</li><li>BEI가 뚜렷이 오른다.</li><li>실업률이 4%대 초반에서 유지된다.</li><li>2년물이 정책금리 상단 위에 머문다.</li></ul></div>
  <div class="box"><h4>인상이 어려운 조건</h4><ul><li>유가 하락으로 헤드라인이 빠르게 내려온다.</li><li>고용이 마이너스로 돌아선다.</li><li>10년물 5%대가 주택·은행·국채 수요에 부담을 준다.</li><li>연준이 "확산 시에만 대응" 틀을 유지한다(Warsh 9/16 발언 취지).</li></ul></div>
 </div>
 <p class="lim">과거 비교(일반 역사 지식, 이 세션에서 재검증 안 함): 1990 걸프전·2008 유가 급등 때 연준은 인상하지 않았고, 2022~23에는 근원·임금 확산이 있어 대폭 인상했다. 확률은 단정하지 않는다.</p>
</div>
'''+pf('출처: FRED, 네이버 증권, 연준 FOMC 성명(2026.10.28). 판단은 분석자 해석.','1-4')+'</section>'
IMF='''<section class="page">
<div class="ph"><h2>1-5. IMF 경제성장률 전망</h2><span class="tag">실질 GDP 성장률, %</span></div>
<div class="pb">
 <div class="leg"><span><i style="background:var(--ink)"></i>2026</span><span><i style="background:var(--accent)"></i>2027</span></div>
 <div class="imf">__IMFROWS__</div>
 <p class="lim">IMF DataMapper(NGDP_RPCH), 조회 2026-11-13. 어느 WEO 회차 값인지는 확인하지 못했다. 소비자물가 전망: 한국 2026 2.7% · 2027 2.3%, 미국 3.6% · 2.8%(PCPIPCH).</p>
</div>
'''+pf('출처: IMF World Economic Outlook DataMapper API.','1-5')+'</section>'
imf=[('세계',3.5,3.1,3.4),('미국',2.3,2.3,2.3),('중국',5.0,4.5,4.0),('한국',1.1,3.3,2.8),('일본',1.2,0.7,0.7),('대만',8.8,10.7,4.3),('독일',0.2,1.3,1.1)]
mx=11
rows=''.join(f'<div class="row"><span>{n}</span><div class="bw"><span class="b26" style="width:{a/mx*100:.1f}%"></span><span class="b27" style="width:{b/mx*100:.1f}%"></span></div><span class="nums">{c:.1f} · <b style="color:var(--ink)">{a:.1f}</b> · {b:.1f}</span></div>' for n,p,a,b in [(x[0],x[1],x[2],x[3]) for x in imf] for c in [p])
IMF=IMF.replace('__IMFROWS__','<div class="row" style="color:var(--muted);font-size:11px"><span></span><span></span><span class="nums">2025 · 2026 · 2027</span></div>'+rows)

HERO="""<section class="hero" aria-label="대시보드 소개">
 <div class="hz">
  <div class="hk">금리·유가 시나리오 · 2026.11.13</div>
  <h1><span class="nw">고유가·고금리가</span> <span class="nw">계속된다면,</span><br><span class="nw">증시는 어떻게 움직일까</span></h1>
  <div class="headline"><span class="hdl">오늘의 헤드라인</span><p>미 10년물 <b>5.10%</b> 돌파 · WTI <b>88.74달러</b> · 12/9 FOMC <b class="red">+25bp 인상 유력(88.4%)</b></p></div>
  <div class="chat" id="chat">
   <div class="chq">무엇이 궁금하세요?</div>
   <div class="chips2" role="group" aria-label="예시 질문">
    <button type="button" class="qchip" data-q="q1">유가가 100달러가 유지되고 미국채 10년물 금리가 5%에 고정되면 달러 인덱스는 얼마까지 올라갈까?</button>
    <button type="button" class="qchip" data-q="q2">요즘 달러 인덱스가 강한 이유가 뭐야?</button>
   </div>
   <div class="clog" id="clog" aria-live="polite"></div>
   <form class="cform" id="cform"><label class="vh2" for="cin">질문 입력</label><input id="cin" type="text" autocomplete="off" placeholder="예: 12월에 25bp 올리면 코스피와 항공주는?"><button class="btn send" type="submit" id="csend">보내기</button><button class="btn" type="button" id="cstop" hidden>중지</button></form>
   <p class="cnote" id="cnote">예시 질문을 누르면 이 대시보드 데이터로 계산한 답을 바로 보여 줍니다.</p>
  </div>
  <p class="hlead">고유가·고금리 상황이 지속된다는 가정 하에, 금리·유가·환율 각각의 값이 변할 때 증시에 미치는 영향력을 시뮬레이션해 봅니다.</p>
  <div class="hcta"><a class="btn go" href="#country" data-jump="scen">시뮬레이션 시작 ↓</a><span class="sub">값을 바꾸면 국가·업종·내 종목 막대가 바로 움직입니다</span></div>
 </div>
</section>
"""

# --- tab 2
SECT='''<section class="page">
<div class="ph"><h2>2-1. 시나리오별 업종 민감도</h2><span class="tag">업종 동일가중 포트폴리오 · 주간 회귀 105주</span></div>
<div class="pb">
 <div class="scslot"></div>
 <div class="card"><h4>업종별 예상 영향 (%)</h4>
  <div class="cw" id="csec"></div>
  <div class="chips" id="schips" role="group" aria-label="표시할 업종 선택"></div>
  <span class="sub">막대는 점추정, 가는 선은 95% 범위(근사). 연한 막대는 0과 구분되지 않는 값입니다. 업종 수익률은 소속 종목의 동일가중 평균입니다.</span>
 </div>
 <div class="tw"><table>
  <thead><tr><th>업종 · 구성 종목</th><th class="n">긴축형 금리<br>+10bp</th><th class="n">성장형 금리<br>+10bp</th><th class="n">유가<br>+10%</th><th class="n">원/달러<br>+1%</th><th class="n">코스피<br>베타</th><th class="n">R²</th></tr></thead>
  <tbody id="sectab"></tbody></table></div>
 <div class="two">
  <div class="box"><h4>이 데이터에서 뚜렷한 민감도 (|t|≥2)</h4><ul>
   <li>유가 +10%: 한국전력 −2.9%, 항공 −2.1%, 바이오 −1.3% (정유·화학 +1.6%, t=1.9로 경계선)</li>
   <li>실질금리 +10bp: 뚜렷한 업종 없음</li>
   <li>원/달러 +1%(원화 약세): 건설·지주 −0.8%</li>
  </ul></div>
  <div class="box"><h4>시장(코스피) 민감도</h4><ul>
   <li>높음: 반도체 1.08, 전력기기·발전설비 0.85, 2차전지 0.80, 로봇 0.77</li>
   <li>낮음: 소비재 0.01, 항공 0.15, 한국전력 0.18, 바이오·인터넷 0.20</li>
   <li>코스피가 흔들리는 시나리오에서는 시장 베타가 금리·유가 직접 효과보다 크다.</li>
  </ul></div>
 </div>
</div>
'''+pf('출처: 네이버 금융 일봉(50개 종목, 코스피), FRED DGS10·DCOILWTICO·DEXKOUS·SP500, OLS 회귀, 조회 2026-11-13. 업종 분류는 작성자 임의 분류.','2-1')+'</section>'
STOCK='<section class="page">\n<div class="ph"><h2>2-2. 내 종목</h2><span class="tag">종목 추가·삭제·체크</span></div>\n<div class="pb">\n'+stockcard+'\n'+readme+'\n</div>\n'+pf('출처: 네이버 금융 일봉, FRED, OLS 회귀, 금리는 FRED DFII10(실질)·T10YIE(기대인플레)로 분해, 조회 2026-11-13.','2-2')+'</section>'
# --- tab 3
CTRY='<section class="page">\n<div class="ph"><h2>3-1. 시나리오별 국가 민감도</h2><span class="tag">연준 인상기 · 2022형 · 평시 비교</span></div>\n<div class="pb">\n'+idxcard.replace('<div class="chips" id="ichips" role="group" aria-label="표시할 지수 선택"></div>\n  <div class="cw" id="cidx"></div>','<div class="scslot"></div>\n  <div class="cw" id="cidx"></div>\n  <div class="chips" id="ichips" role="group" aria-label="표시할 지수 선택"></div>')+'\n</div>\n'+pf('출처: 네이버 증권(해외지수 .N225·.SSEC·.TWII·.HSI·.IXIC, 코스피·코스닥), FRED SP500·DGS10·DCOILWTICO·DTWEXBGS, 조회 2026-11-13.','3-1')+'</section>'
KOREA='<section class="page">\n<div class="ph"><h2>3-3. 한국경제 전달 경로</h2><span class="tag">경로별 방향 · 근거 · 한계</span></div>\n<div class="pb">\n'+korea.replace('원/달러 1,361.89(11/6), 광의 달러지수 121.88.','원/달러 1,331.70(네이버 11/13), 광의 달러지수 121.88(11/6).').replace('WTI는 10월 100달러대에서 현재 88.43달러(사용자 제공)로 내려왔으나','WTI 근월물은 10/30 104.12달러에서 11/12 88.74달러(네이버)로 내려왔으나')+'\n</div>\n'+pf('출처: FRED, 네이버 증권, IMF DataMapper, 산업통상부 10월 수출입 동향(보도), 한국은행 금통위 관련 보도.','3-3')+'</section>'

_chk=re.search(r'\s*<label class="chk">.*?</label>',scen,re.S).group(0)
_inputs=re.search(r'<div class="inputs">.*?\n </div>',scen,re.S).group(0).replace(_chk,'')
_rtype=re.search(r'<fieldset class="rtype" id="rgset">.*?</fieldset>\s*<fieldset class="rtype" id="rtset">.*?</fieldset>',scen,re.S).group(0)
_pre=re.search(r'<div class="presets">.*?</div>',scen,re.S).group(0)
_chain='<p class="lim" id="chain"></p>'
scen='<div class="scen-top" style="display:flex;flex-direction:column;gap:8px">\n '+_chk.strip()+'\n '+_rtype+'\n '+_pre+'\n '+_chain+'\n</div>\n'+_inputs
assert scen.index('id="ch"')<scen.index('id="i1"')
SCEN='<div class="scen" id="scen"><h3>시나리오 입력 <span class="sub">(국가·업종 탭 공통)</span></h3>\n'+scen+'\n</div>'

# ===== 시각화 우선 구성 =====
def tiles(items):
    cnt={'on':0,'part':0,'off':0}
    for it in items: cnt[it[1]]+=1
    n=len(items)
    lab={'on':'충족','part':'부분','off':'미충족'}
    bar='<div class="sumbar">'+''.join(f'<span class="{k}" style="flex:{cnt[k]}">{lab[k]} {cnt[k]}</span>' for k in ['on','part','off'] if cnt[k])+'</div>'
    ic={'on':'●','part':'◐','off':'○'}
    g='<div class="sgrid">'+''.join(f'<div class="sg {st}"><span class="t">{nm}</span><b>{val}</b><span class="st">{ic[st]} {stt}</span></div>' for nm,st,val,stt in items)+'</div>'
    return bar+g
def wrapd(sec,start,summary):
    i=sec.index(start); j=sec.index('\n</div>\n<div class="pf">',i)
    return sec[:i]+f'<details class="more"><summary>{summary}</summary>'+sec[i:j]+'</details>'+sec[j:]
# 1-2 대리지표: 표 -> 막대
PX=[('3개월 T-bill',4.30,42,'FRED 11/10'),('6개월 T-bill',4.38,50,'FRED 11/10'),('1년 국채',4.56,68,'FRED 11/10'),('2년 국채',4.864,98,'네이버 11/12')]
pxbars='<div class="card"><h4>시장 금리 − 실효 연방기금금리(3.88%) <span class="sub">bp, 클수록 인상 기대가 큼</span></h4><div class="hb">'+''.join(f'<div class="hr"><span class="hl">{n}<small>{v}%</small></span><span class="hbw"><i style="width:{bp/100*100:.0f}%"></i></span><b>+{bp}bp</b></div>' for n,v,bp,src in PX)+'</div></div>'
a=FOMC.index('<div class="tw"><table class="stack">') if '<table class="stack">' in FOMC else FOMC.index('<div class="tw"><table>\n  <thead><tr><th>시장 대리지표</th>')
b=FOMC.index('</table></div>',a)+len('</table></div>')
FOMC=FOMC[:a]+pxbars+'\n <details class="more"><summary>대리지표 표·해석</summary>'+FOMC[a:b]+FOMC[b:].split('\n</div>\n<div class="pf">')[0]+'</details>\n</div>\n<div class="pf">'+FOMC[b:].split('\n</div>\n<div class="pf">',1)[1]
# 1-4 체크리스트: 타일 + 요약막대, 표는 접기
CK=[('헤드라인 물가','on','CPI 4.08%','충족'),('근원 물가 확산','part','근원 PCE 3.12%','부분'),('기대인플레 이탈','off','BEI 2.24%','미충족'),('고용·성장','part','실업률 4.1%','부분'),
    ('시장의 인상 반영','on','CME 인상 100%','충족'),('장기금리 긴축 대행','off','10년 5.10%','인상 필요 감소'),('연준 위원 성향','on','10–2 소수의견','충족'),('금융안정','off','VIX 17.5','제동 신호 없음')]
i=CHECK.index('<div class="tw"><table>');CHECK=CHECK[:i]+'<p class="cap1">인상 쪽 신호 8개 중</p>'+tiles(CK)+'\n <details class="more"><summary>신호별 근거·읽는 법</summary>'+CHECK[i:]
CHECK=CHECK.replace('\n</div>\n<div class="pf">','</details>\n</div>\n<div class="pf">',1)
# 2-1 업종: 요약 박스 접기
SECT=wrapd(SECT,'<div class="two">','이 데이터에서 뚜렷한 민감도 요약')
# 2-2 읽는 법·한계 접기
STOCK=wrapd(STOCK,'<div class="box"><h4>읽는 법</h4>','읽는 법·한계')
# 3-2 자금흐름: 신호 타일, 표·회귀·조건 접기
FL=[('달러 추세','part','+2.3% (3개월)','부분'),('한미 금리차','on','2년 4.86 vs 3.00%','충족'),('한국 주식 상대 부진','on','코스피 −17.2%','충족'),('원화','off','−0.8% (1개월)','미충족'),('위험회피','part','VIX 17.5','부분'),('유로·엔','part','EUR −3.5%','부분')]
i=flow.index('<div class="tw"><table',flow.index('</div>\n </div>\n',flow.index('달러·원화 위치')))
flow=flow[:i]+'<h4 class="vh">자금 유출·달러 강세 신호 6개</h4>'+tiles(FL)+'\n <details class="more"><summary>신호 근거·회귀 결과·조건</summary>'+flow[i:]
flow=flow.replace('\n</div>\n<div class="pf">','</details>\n</div>\n<div class="pf">',1)
# 3-3 한국경제: 타일, 표 접기
KP=[('① 원/달러·외국인 수급','part','1,331.7원','부담'),('② 한은 정책 여지','on','금리차 −0.75~−1.00%p','제약'),('③ 교역조건','on','WTI $88.74','부담'),('④ 수출','off','10월 +93.7%','방어'),('⑤ 가계·기업 이자','on','미 10년 5.10%','부담')]
i=KOREA.index('<div class="tw"><table>');KOREA=KOREA[:i]+tiles(KP).replace('<div class="sumbar">','<div class="sumbar" hidden>')+'\n <details class="more"><summary>경로별 근거·한계</summary>'+KOREA[i:]
KOREA=KOREA.replace('\n</div>\n<div class="pf">','</details>\n</div>\n<div class="pf">',1)
disc=disc.replace('<section class="page">','<section class="page disc">',1)


def renum(sec,pairs):
    for a,b in pairs:
        sec=sec.replace(f'<h2>{a}. ',f'<h2>{b}. ').replace(f'<b>{a}</b>',f'<b>{b}</b>')
    return sec
FOMC=renum(FOMC,[('1-2','2-1')]);MINIS=renum(MINIS,[('1-3','2-2')]);CHECK=renum(CHECK,[('1-4','2-3')]);IMF=renum(IMF,[('1-5','2-4')])
SECT=renum(SECT,[('2-1','3-1')]);STOCK=renum(STOCK,[('2-2','3-2')])
assert 'id="cidx"></div>\n  <div class="chips" id="ichips"' in CTRY, 'country card reorder failed'
CTRY=renum(CTRY,[('3-1','1-1')]);flow=renum(flow,[('3-2','1-2')]);KOREA=renum(KOREA,[('3-3','1-3')])

def tab(i,body,disc_no): return f'<div class="tab" id="t-{i}" hidden>\n{body}\n{disc.replace("<b>10 / 10</b>","<b>"+disc_no+"</b>")}\n</div>'
HTML='<div class="wrap">\n'+TOP+HERO+tab('country',CTRY+flow+KOREA,'1-4')+tab('overview',FOMC+MINIS+CHECK+IMF,'2-5')+tab('sector',SECT+STOCK,'3-3')+'\n</div>\n<div hidden>'+SCEN+'</div>'
head=old[:old.index('<style>')]
out=head+'<style>'+css+'</style>\n'+HTML+'\n<script>'+js+'</script>\n'
import re as _re
out=_re.sub(r'<table>(\s*<thead><tr><th>(?:신호|경로|시장 대리지표)</th>)',r'<table class="stack">\1',out)
out=out.replace('</script>\n',"document.querySelectorAll('table.stack').forEach(t=>{const h=[...t.querySelectorAll('thead th')].map(x=>x.textContent.trim());t.querySelectorAll('tbody tr').forEach(r=>[...r.children].forEach((c,i)=>c.dataset.l=h[i]||''))});\n</script>\n",1)
open('dash2.html','w').write(out)
print(len(out))
