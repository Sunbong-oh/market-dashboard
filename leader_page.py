"""주도주 (/leader/) — 주도주 사이클 네 가지 신호로 본 후보·관심 종목 탈락 신호 (사용자 요청 2026-12-22).
판정은 첨부 PDF(한규범 「주도주 사이클로 읽는 2027년 투자전략」) 기준만 쓴다. 4주선 이탈·8일/60일선 같은 다른 규칙은 넣지 않는다.

계산은 kb-market-report 저장소 leader_screen.py(leader-screen.yml, 평일 16:20 KST)가 하고
leader-live 브랜치 latest.json 에 덮어쓴다. 이 페이지는 껍데기만 만들고, 여는 사람 브라우저가
그 JSON 을 바로 읽어 그린다 → 홈페이지를 다시 만들지 않아도 매일 최신 값이 보인다.
관심 종목 = kb-market-report leader_watch.json(텔레그램과 같은 목록) + 이 브라우저에서 더하고 뺀 종목(localStorage).
"""

DATA_URL = "https://raw.githubusercontent.com/Sunbong-oh/kb-market-report/leader-live/latest.json"

CSS = """.ld-rule{background:#FBE7B0;color:#3D3A35;border-left:5px solid #F2A900;border-radius:10px;padding:10px 14px;font-size:14px;line-height:1.65;margin:0 0 12px;word-break:keep-all}
.ld-rule b{font-weight:900}
.ld-sum{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:0 0 12px}
@media (max-width:560px){.ld-sum{grid-template-columns:1fr 1fr}}
.ld-sum div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:9px 12px}
.ld-sum span{display:block;font-size:12.5px;color:var(--muted);font-weight:700}.ld-sum b{font-size:22px;font-variant-numeric:tabular-nums}
.ld-sum small{display:block;font-size:11.5px;color:var(--muted);font-weight:600}
.ld-tab{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.ld-tab button{font:700 14px/1.2 inherit;padding:8px 13px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--text);cursor:pointer}
.ld-tab button.on{background:#3D3A35;color:#fff;border-color:#3D3A35}
.ld-sec{font-size:17px;font-weight:900;margin:18px 0 8px;padding-left:10px;border-left:5px solid #F2A900}
.ld-rs{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;margin:8px 0 0;padding:6px 10px;border-radius:10px;background:#FAF8F3;border:1px solid #efe6cf;font-size:12.5px;color:var(--muted)}
.ld-rs b{font-weight:900;font-variant-numeric:tabular-nums}
.ld-srt{display:flex;gap:6px;margin:-2px 0 8px}.ld-srt button{font:inherit;font-size:12.5px;font-weight:700;padding:5px 11px;border-radius:999px;border:1px solid var(--line,#ddd);background:var(--card);color:var(--text);cursor:pointer}
.ld-srt button.on{background:#3D3A35;border-color:#3D3A35;color:#fff}
.ld-sec small{font-size:12.5px;color:var(--muted);font-weight:600;margin-left:6px}
.ld-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:10px}
@media (max-width:420px){.ld-g{grid-template-columns:minmax(0,1fr)}}
.ld-c{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 13px;min-width:0;border-top:4px solid var(--line)}
.ld-c.l-1{border-top-color:#2f9e44}.ld-c.l1{border-top-color:#F2A900}.ld-c.l2{border-top-color:#f76707}.ld-c.l3{border-top-color:#d63c3c}
.ld-h{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}
.ld-n{font-size:17px;font-weight:900;color:var(--text);text-decoration:none;word-break:keep-all}
.ld-m{font-size:12px;color:var(--muted);margin-top:1px}
.ld-p{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.ld-p b{font-size:17px}.ld-p div{font-size:12.5px;color:var(--muted)}
.ld-b{display:inline-block;font-size:12px;font-weight:900;border-radius:6px;padding:2px 7px;margin:0 4px 3px 0}
.ld-b.g{background:#F2A900;color:#3D3A35}.ld-b.y{background:#FBE7B0;color:#3D3A35}.ld-b.k{background:#3D3A35;color:#fff}
.ld-b.r{background:#d63c3c;color:#fff}.ld-b.o{background:#f76707;color:#fff}.ld-b.n{background:var(--line);color:var(--text)}
.ld-msg{font-size:13.5px;font-weight:800;margin:6px 0 2px}
.ld-c svg{display:block;width:100%;height:140px}
.ld-ch{position:relative;margin:6px 0 0}
.ld-dot{position:absolute;width:11px;height:11px;border-radius:50%;transform:translate(-50%,-50%);box-sizing:border-box;border:2px solid #F2A900;pointer-events:auto}
.ld-dot.gc{background:#F2A900;box-shadow:0 0 0 1.5px #3D3A35}
.ld-dot.dc{background:var(--card);border-color:#d63c3c;border-width:3px}
.ld-xs{font-size:12px;color:var(--muted);margin:4px 0 2px;line-height:1.5}
.ld-xs b{font-weight:800;color:var(--text)}
.ld-lg .gc,.ld-lg .dc{display:inline-block;width:9px;height:9px;border-radius:50%;vertical-align:-1px;margin-right:3px;box-sizing:border-box;border:2px solid #F2A900}
.ld-lg .gc{background:#F2A900;box-shadow:0 0 0 1px #3D3A35}.ld-lg .dc{background:transparent;border-color:#d63c3c;border-width:2.5px}
.ld-x{position:relative;height:15px;margin:0 0 4px;font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums;border-top:1px solid var(--line)}
.ld-x span{position:absolute;top:1px;transform:translateX(-50%);white-space:nowrap}.ld-x span.l{transform:none}.ld-x span.r{transform:translateX(-100%)}
.ld-x i{position:absolute;top:-4px;width:1px;height:4px;background:var(--muted)}
.ld-lg{display:flex;flex-wrap:wrap;gap:8px;font-size:11.5px;color:var(--muted);font-weight:700}
.ld-lg i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:3px}
.ld-k{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 8px;margin-top:8px;font-size:12.5px;font-variant-numeric:tabular-nums}
.ld-k span{display:block;color:var(--muted);font-size:11.5px}.ld-k b{font-weight:800}
.ld-op{font-size:12px;color:var(--muted);margin-top:6px;line-height:1.55}
.ld-act{margin-top:8px;text-align:right}
.ld-act button{font:700 12.5px/1 inherit;padding:6px 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--text);cursor:pointer}
.ld-act button.add{background:#F2A900;border-color:#F2A900;color:#3D3A35}
.up{color:var(--up)}.down{color:var(--down)}
.ld-q{width:100%;box-sizing:border-box;font:600 16px/1.3 inherit;padding:11px 14px;border-radius:12px;border:1px solid var(--line);background:var(--card);color:var(--text);margin-bottom:10px}
.ld-t{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}
.ld-t th{background:#3D3A35;color:#fff;font-size:12.5px;padding:7px 6px;text-align:left}
.ld-t td{padding:7px 6px;border-top:1px solid var(--line)}
.ld-t tr.ld-top td{font-weight:800;background:rgba(242,169,0,.13)}.ld-t tr.ld-top td:first-child{box-shadow:inset 4px 0 #F2A900}
.ld-note{font-size:12.5px;color:var(--muted);line-height:1.7;margin-top:16px}
.ld-empty{background:var(--card);border:1px dashed var(--line);border-radius:12px;padding:14px;color:var(--muted);font-size:14px}"""

JS = r"""(function(){
var URL_='__URL__',J=null,ROWS={},tab='watch',LS='leaderWatch';
var $=function(id){return document.getElementById(id)};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function won(v){return v==null?'-':Math.round(v).toLocaleString('ko-KR')}
function cap(v){return !v?'-':v>=10000?(v/10000).toFixed(v>=100000?0:1)+'조':won(v)+'억'}
function pc(v,p){if(v==null)return '<span>-</span>';return '<span class="'+(v>0?'up':v<0?'down':'')+'">'+(v>0?'+':'')+v.toFixed(Math.abs(v)>=100?0:1)+'%'+(p?'p':'')+'</span>'}
function md(s){return s?(+s.slice(4,6))+'/'+(+s.slice(6,8)):'-'}
function ymd(s){return s?s.slice(0,4)+'.'+s.slice(4,6)+'.'+s.slice(6,8):'-'}
function mine(){try{return JSON.parse(localStorage.getItem(LS))||{add:[],del:[]}}catch(e){return{add:[],del:[]}}}
function saveMine(m){try{localStorage.setItem(LS,JSON.stringify(m))}catch(e){}}
function watchCodes(){var m=mine(),base=(J.watch||[]).map(function(w){return w.code});
 var L=base.filter(function(c){return m.del.indexOf(c)<0});m.add.forEach(function(c){if(L.indexOf(c)<0)L.push(c)});return L}
function isW(c){return watchCodes().indexOf(c)>=0}
window.ldToggle=function(c){var m=mine(),base=(J.watch||[]).map(function(w){return w.code});
 if(isW(c)){m.add=m.add.filter(function(x){return x!==c});if(base.indexOf(c)>=0&&m.del.indexOf(c)<0)m.del.push(c)}
 else{m.del=m.del.filter(function(x){return x!==c});if(base.indexOf(c)<0&&m.add.indexOf(c)<0)m.add.push(c)}
 saveMine(m);draw()};
var LV={'-1':['정상','g'],'1':['공세종말점 접근','y'],'2':['경고 4-13주 DC','o'],'3':['확정 4-26주 DC','r']};
var GR={'후보':'k','섹터 대기':'g','델타 경고':'r','실적 미확인':'n'};
function ma(a,n){return a.map(function(v,i){if(i<n-1)return null;var s=0;for(var k=i-n+1;k<=i;k++)s+=a[k];return s/n})}
function dates(r){var n=(r.cl||[]).length,w=J.wk||[];
 if(w.length>=n&&w[w.length-1]===r.d1)return w.slice(w.length-n);
 var o=[],d=new Date(+r.d1.slice(0,4),+r.d1.slice(4,6)-1,+r.d1.slice(6,8));  // 기준 주와 다르면(거래정지 등) 마지막 날에서 7일씩 거꾸로
 for(var i=n-1;i>=0;i--){var x=new Date(d.getTime()-(n-1-i)*7*864e5);o[i]=''+x.getFullYear()+('0'+(x.getMonth()+1)).slice(-2)+('0'+x.getDate()).slice(-2)}return o}
function xaxis(r){var D=dates(r),n=D.length,o='',last=-99;  // 양 끝 날짜 글자와 겹치지 않게 가운데 20~80% 안, 16% 이상 띄워 월 표시
 for(var i=1;i<n;i++){var x=i/(n-1)*100;if(D[i].slice(4,6)!==D[i-1].slice(4,6)&&x>=22&&x<=78&&x-last>=16){
  o+='<i style="left:'+x.toFixed(1)+'%"></i><span style="left:'+x.toFixed(1)+'%">'+D[i].slice(2,4)+'.'+D[i].slice(4,6)+'</span>';last=x}}
 return '<div class="ld-x" aria-hidden="true"><span class="l" style="left:0">'+ymd(D[0]).slice(2)+'</span>'+o+'<span class="r" style="left:100%">'+ymd(D[n-1]).slice(2)+'</span></div>'}
function crosses(c){  // 4주선이 13주선·26주선을 위로 뚫으면 골든크로스, 아래로 뚫으면 데드크로스 (원자료의 4-13·4-26주 기준)
 var m4=ma(c,4),out=[];[[13,ma(c,13)],[26,ma(c,26)]].forEach(function(q){var m=q[1];
  for(var i=1;i<c.length;i++){if(m4[i]==null||m[i]==null||m4[i-1]==null||m[i-1]==null)continue;
   var a=m4[i-1]-m[i-1],b=m4[i]-m[i];if(a<=0&&b>0)out.push({i:i,k:q[0],g:1,v:m4[i]});else if(a>=0&&b<0)out.push({i:i,k:q[0],g:0,v:m4[i]})}});
 return out.sort(function(x,y){return x.i-y.i})}
function svg(r){var c=r.cl||[],n=c.length;if(n<5)return '';var W=300,H=140,ser=[[c,'#3D3A35',1.6],[ma(c,4),'#F2A900',2.4],[ma(c,13),'#2f9e44',1.4],[ma(c,26),'#1c6dd0',1.6],[ma(c,52),'#9a948a',1.4,1]],all=[];
 ser.forEach(function(s){s[0].forEach(function(v){if(v!=null)all.push(v)})});var lo=Math.min.apply(0,all),hi=Math.max.apply(0,all);if(hi===lo){hi+=1;lo-=1}
 function X(i){return (i/(n-1)*W).toFixed(1)}function Y(v){return (H-6-(v-lo)/(hi-lo)*(H-12)).toFixed(1)}
 var o='';ser.forEach(function(s){var p=[];s[0].forEach(function(v,i){if(v!=null)p.push(X(i)+','+Y(v))});
  if(p.length>1)o+='<polyline points="'+p.join(' ')+'" fill="none" stroke="'+s[1]+'" stroke-width="'+s[2]+'"'+(s[3]?' stroke-dasharray="4 3"':'')+' vector-effect="non-scaling-stroke" stroke-linejoin="round"/>'});
 var D=dates(r),X=crosses(c),dots=X.map(function(x){var nm='4-'+x.k+'주 '+(x.g?'골든':'데드')+'크로스';
  return '<b class="ld-dot '+(x.g?'gc':'dc')+'" style="left:'+(x.i/(n-1)*100).toFixed(2)+'%;top:'+(Y(x.v)/H*100).toFixed(2)+'%" title="'+ymd(D[x.i])+' '+nm+'"></b>'}).join('');
 var last=X.slice(-3).reverse().map(function(x){return '<b>'+D[x.i].slice(2,4)+'.'+D[x.i].slice(4,6)+'.'+D[x.i].slice(6,8)+'</b> 4-'+x.k+'주 '+(x.g?'골든':'데드')+'크로스'}).join(' · ');
 return '<div class="ld-ch"><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" role="img" aria-label="'+esc(r.n)+' 주봉 종가와 이동평균, '+ymd(D[0])+'~'+ymd(r.d1)+'">'+o+'</svg>'+dots+'</div>'+xaxis(r)+
  '<div class="ld-lg"><span><i style="background:#3D3A35"></i>주봉 종가</span><span><i style="background:#F2A900;height:4px"></i>4주</span><span><i style="background:#2f9e44"></i>13주</span><span><i style="background:#1c6dd0"></i>26주</span><span><i style="background:#9a948a"></i>52주</span>'+
  '<span><em class="gc"></em>골든크로스</span><span><em class="dc"></em>데드크로스(탈락 신호)</span><span>최근 '+n+'주</span></div>'+
  (last?'<div class="ld-xs">최근 크로스(4주선 기준): '+last+'</div>':'')}
function mkN(r){return r.mk==='KQ'?'코스닥':'코스피'}
function rsLine(r){if(r.rs4==null&&r.rs13==null)return '';  // 참고 정보: 시장 대비 상대강도 (판정에는 쓰지 않음)
 return '<div class="ld-rs">'+mkN(r)+' 대비 <span>4주 <b>'+pc(r.rs4,1)+'</b></span><span>13주 <b>'+pc(r.rs13,1)+'</b></span></div>'}
function opLine(r){var y=J.year,o=r.op||{},ks=Object.keys(o).sort();if(!ks.length)return '<div class="ld-op">영업이익 컨센서스 없음'+(r.ct?'':' (수집 대기)')+'</div>';
 return '<div class="ld-op">영업이익(억원, '+esc(r.src||'')+(r.ct?' · '+r.ct.slice(5).replace('-','/')+' 조회':'')+'): '+ks.map(function(k){return k.slice(2)+(+k>=y?'E ':'년 ')+won(o[k])}).join(' → ')+'</div>'}
function card(r){var w=isW(r.c);
 if(r.short)return '<div class="ld-c l0"><div class="ld-h"><div><a class="ld-n" href="https://m.stock.naver.com/domestic/stock/'+r.c+'/total" target="_blank" rel="noopener">'+esc(r.n)+'</a><div class="ld-m">'+r.c+' · '+esc(r.s||'')+'</div></div>'+
  '<div class="ld-p"><b>'+won(r.close)+'</b><div>'+md(r.d1)+'</div></div></div><div class="ld-msg">상장 '+r.weeks+'주 · 52주선이 없어 정배열 판정 불가</div>'+
  '<div class="ld-m">4주선 '+won(r.m4)+(r.m13?' · 13주선 '+won(r.m13):'')+'</div>'+rsLine(r)+svg(r)+
  '<div class="ld-act"><button class="'+(w?'':'add')+'" onclick="ldToggle(\''+r.c+'\')">'+(w?'관심 해제':'+ 관심 추가')+'</button></div></div>';
 var lv=LV[String(r.lv)]||['-','n'],tags='';
 tags+='<span class="ld-b '+lv[1]+'">'+lv[0]+'</span>';
 tags+=r.bull?'<span class="ld-b k">정배열 '+r.bw+'주째</span>':'<span class="ld-b n">정배열 아님</span>';
 if(r.gr)tags+='<span class="ld-b '+(GR[r.gr]||'n')+'">'+r.gr+'</span>';
 (r.new||[]).forEach(function(x){tags+='<span class="ld-b '+(x==='정배열 완성'?'g':'r')+'">이번 주 '+x+'</span>'});
 if(r.nw)tags+='<span class="ld-b g">🆕 새 정배열</span>';
 if(r.rk)tags+='<span class="ld-b '+(r.rk<=J.rule.top?'y':'n')+'">업종 '+r.rk+'위</span>';
 if(r.tk)tags+='<span class="ld-b '+(r.tk<=J.rule.top?'y':'n')+'">테마 '+esc(r.tn2)+' '+r.tk+'위</span>';
 var y1=String(J.year+1).slice(2);
 return '<div class="ld-c l'+r.lv+'"><div class="ld-h"><div><a class="ld-n" href="https://m.stock.naver.com/domestic/stock/'+r.c+'/total" target="_blank" rel="noopener">'+esc(r.n)+'</a>'+
  '<div class="ld-m">'+r.c+' · '+esc(r.s)+(r.cap?' · 시총 '+cap(r.cap):'')+'</div></div>'+
  '<div class="ld-p"><b>'+won(r.px)+'</b><div>'+md(r.d1)+' 주봉</div></div></div>'+
  '<div style="margin-top:6px">'+tags+'</div><div class="ld-msg">'+esc(r.msg)+'</div>'+rsLine(r)+svg(r)+
  '<div class="ld-k"><div><span>'+y1+'E 실적 델타</span><b>'+(r.tn?'<span class="up">흑자 전환</span>':pc(r.dn,1))+'</b></div><div><span>'+y1+'E 이익 증가율</span><b>'+pc(r.gn)+'</b></div><div><span>올해 증가율</span><b>'+pc(r.gc)+'</b></div>'+
  '<div><span>4주선</span><b>'+won(r.m4)+'</b></div><div><span>13주선</span><b>'+won(r.m13)+'</b></div><div><span>26주선</span><b>'+won(r.m26)+'</b></div>'+
  '<div><span>52주선</span><b>'+won(r.m52)+'</b></div><div><span>52주 수익률</span><b>'+pc(r.r52)+'</b></div><div><span>종가 고점 대비</span><b>'+pc(r.hi?(r.px/r.hi-1)*100:null)+'</b></div></div>'+
  opLine(r)+(r.bull?'<div class="ld-op">정배열 시작 '+ymd(r.bs)+' · 4주선/13주선 '+(r.st!=null?r.st.toFixed(2)+'배':'-')+'</div>':'')+
  '<div class="ld-act"><button class="'+(w?'':'add')+'" onclick="ldToggle(\''+r.c+'\')">'+(w?'관심 해제':'+ 관심 추가')+'</button></div></div>'}
function grid(L,empty){return L.length?'<div class="ld-g">'+L.map(card).join('')+'</div>':'<div class="ld-empty">'+empty+'</div>'}
var WS='lv';window.ldSort=function(k){WS=k;draw()};
function vWatch(){var L=watchCodes().map(function(c){return ROWS[c]}).filter(Boolean);
 var nn=function(v){return v==null?-9999:v};
 L.sort(WS==='rs13'?function(a,b){return nn(b.rs13)-nn(a.rs13)}:WS==='rs4'?function(a,b){return nn(b.rs4)-nn(a.rs4)}:function(a,b){return (b.lv==null?-2:b.lv)-(a.lv==null?-2:a.lv)});
 var miss=watchCodes().filter(function(c){return !ROWS[c]});
 var sb=function(k,l){return '<button class="'+(WS===k?'on':'')+'" onclick="ldSort(\''+k+'\')">'+l+'</button>'};
 return '<div class="ld-sec">관심 종목 탈락 신호<small>'+(WS==='lv'?'위험한 순':'시장 대비 상대강도 높은 순')+' · '+L.length+'종목</small></div>'+
  '<div class="ld-srt">'+sb('lv','위험한 순')+sb('rs4','상대강도 4주')+sb('rs13','상대강도 13주')+'</div>'+grid(L,'관심 종목이 없습니다. 종목 검색에서 더하세요.')+
  (miss.length?'<p class="ld-note">데이터 없음: '+miss.join(', ')+' (다음 실행부터 보입니다)</p>':'')+
  '<p class="ld-note">상대강도 = 최근 4주·13주 종목 수익률 − 같은 기간 코스피(코스닥 종목은 코스닥) 수익률(%p). 시장보다 강하게 오르는지 보는 참고 정보이고, 주도주 판정(PDF 기준)에는 쓰지 않습니다.</p>'+
  '<p class="ld-note">기본 목록은 텔레그램 알림과 같은 leader_watch.json 입니다. 여기서 더하거나 뺀 종목은 <b>이 브라우저에만</b> 저장되고 텔레그램 목록은 바뀌지 않습니다.</p>'}
function cmpC(a,b){return (b.nw?1:0)-(a.nw?1:0)||(b.dn==null?-999:b.dn)-(a.dn==null?-999:a.dn)}
function vCand(){var F=J.rows.filter(function(r){return r.fresh});var o='',G=[['후보','정배열 + 내년 델타 플러스 + 업종·테마 Top '+J.rule.top],['섹터 대기','델타 플러스, 업종·테마 모두 Top '+J.rule.top+' 밖'],['델타 경고','내년 이익 증가율이 꺾임'],['실적 미확인','컨센서스 없음']];
 G.forEach(function(g){var L=F.filter(function(r){return r.gr===g[0]}).sort(g[0]==='후보'?function(a,b){return (b.dn==null?-999:b.dn)-(a.dn==null?-999:a.dn)}:cmpC);
  o+='<div class="ld-sec">'+g[0]+'<small>'+g[1]+' · '+L.length+'종목</small></div>'+grid(L,'해당 종목 없음')});
 return '<div class="ld-rule"><b>정배열(주봉 4&gt;13&gt;26&gt;52주선) 후 1년 안</b>인 시총 '+won(J.rule.min_cap)+'억원 이상 종목입니다(PDF: 주도주의 공세는 정배열 형성 이후 1년 차에 가속). '+
  '🆕 = 최근 '+J.rule.new_weeks+'주 안에 정배열이 된 종목. 섹터는 네이버 업종 또는 테마(예: 보안주(정보)) 중 하나가 Top '+J.rule.top+'이면 통과입니다.</div>'+o}
function vSector(){var R=J.ranks||[],T=J.tranks||[];return '<div class="ld-sec">테마 순위<small>종목별 52주 수익률 중앙값 · 종목 '+(J.rule.min_theme||5)+'개 이상 테마 · 상위 30</small></div>'+
 (T.length?'<table class="ld-t"><thead><tr><th>순위</th><th>테마</th><th>52주 중앙값</th><th>정배열</th></tr></thead><tbody>'+
 T.slice(0,30).map(function(s){return '<tr class="'+(s.rank<=J.rule.top?'ld-top':'')+'"><td>'+s.rank+'</td><td>'+esc(s.s)+'</td><td>'+pc(s.med)+'</td><td>'+s.bull+'/'+s.n+'</td></tr>'}).join('')+'</tbody></table>':'<div class="ld-empty">테마 순위 없음</div>')+
 '<div class="ld-sec">업종 순위<small>종목별 52주 수익률 중앙값 · 종목 '+J.rule.min_sector+'개 이상 업종</small></div>'+
 '<table class="ld-t"><thead><tr><th>순위</th><th>업종</th><th>52주 중앙값</th><th>정배열</th><th>지난주</th></tr></thead><tbody>'+
 R.map(function(s){var ch=s.prev?s.prev-s.rank:null;return '<tr class="'+(s.rank<=J.rule.top?'ld-top':'')+'"><td>'+s.rank+'</td><td>'+esc(s.s)+'</td><td>'+pc(s.med)+'</td><td>'+s.bull+'/'+s.n+'</td><td>'+
  (ch==null?'<span class="ld-m">-</span>':ch>0?'<span class="up">▲'+ch+'</span>':ch<0?'<span class="down">▼'+(-ch)+'</span>':'-')+'</td></tr>'}).join('')+'</tbody></table>'+
 '<p class="ld-note">PDF의 업종 순위표(한스델타 자체 분류)를 네이버 업종·테마로 근사한 값입니다. 네이버 업종은 넓어서 보안주가 소프트웨어·IT서비스·통신장비 등으로 흩어지므로 테마 순위를 함께 봅니다. 굵은 줄이 Top '+J.rule.top+'.</p>'}
var Q='';
function vSearch(){return '<input id="ld-q" class="ld-q" placeholder="종목 이름이나 코드 (예: 안랩, 053800)" value="'+esc(Q)+'" autocomplete="off"><div id="ld-r"></div>'}
function doSearch(){var q=Q.trim().toLowerCase(),box=$('ld-r');if(!box)return;if(!q){box.innerHTML='<div class="ld-empty">시총 '+won(J.rule.min_cap)+'억원 이상 '+J.rows.length.toLocaleString()+'종목과 관심 종목을 찾을 수 있습니다.</div>';return}
 var L=Object.keys(ROWS).map(function(c){return ROWS[c]}).filter(function(r){return r.n.toLowerCase().indexOf(q)>=0||r.c.indexOf(q)===0});
 L.sort(function(a,b){return (a.n.toLowerCase()===q?-1:0)-(b.n.toLowerCase()===q?-1:0)||(b.cap||0)-(a.cap||0)});box.innerHTML=grid(L.slice(0,12),'찾는 종목이 없습니다.')}
function draw(){var v={watch:vWatch,cand:vCand,sector:vSector,search:vSearch}[tab]();$('ld-v').innerHTML=v;
 document.querySelectorAll('.ld-tab button').forEach(function(b){b.classList.toggle('on',b.dataset.t===tab)});
 if(tab==='search'){var i=$('ld-q');i.oninput=function(){Q=i.value;doSearch()};doSearch()}}
function summary(){var F=J.rows.filter(function(r){return r.fresh}),W=watchCodes().map(function(c){return ROWS[c]}).filter(Boolean);
 var warn=W.filter(function(r){return r.lv>=1}).length;
 $('ld-sum').innerHTML='<div><span>기준 주봉</span><b>'+md(J.date)+'</b><small>'+(J.partial?'이번 주 진행 중(그날 종가)':'주봉 확정')+'</small></div>'+
  '<div><span>주도주 후보</span><b>'+F.filter(function(r){return r.gr==='후보'}).length+'</b><small>정배열 1년 안 '+F.length+'종목 중</small></div>'+
  '<div><span>관심 종목 경고</span><b>'+warn+'</b><small>탈락 신호 있음 / '+W.length+'종목</small></div>'+
  '<div><span>계산</span><b style="font-size:16px">'+esc(J.made.slice(5).replace('-','/'))+'</b><small>평일 16:20 KST 갱신</small></div>'}
fetch(URL_+'?t='+Math.floor(Date.now()/300000),{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(j){J=j;
 j.rows.forEach(function(r){ROWS[r.c]=r});(j.short||[]).forEach(function(r){r.short=1;ROWS[r.c]=r});
 summary();document.querySelectorAll('.ld-tab button').forEach(function(b){b.onclick=function(){tab=b.dataset.t;draw()}});draw()
}).catch(function(e){$('ld-v').innerHTML='<div class="ld-empty">아직 계산 결과를 받지 못했습니다 ('+esc(e.message)+'). 평일 장 마감 뒤 16:20 무렵 채워집니다.</div>'})
})();"""


def build(out, page):
    d = out / "leader"
    d.mkdir(parents=True, exist_ok=True)
    body = (f'<style>{CSS}</style>'
            '<div class="ld-rule">📌 <b>주도주 = 정배열(주봉 4&gt;13&gt;26&gt;52주선) + 내년 실적 델타 플러스 + 업종·테마 순위 Top 10</b>, 정배열 후 1년 안. '
            '<b>탈락</b> = 내년 델타 음전환·정배열 2년(104주) 경과(공세종말점 접근) → 4-13주 데드크로스(경고) → 4-26주 데드크로스(확정). '
            '모두 첨부 PDF 기준입니다.</div>'
            '<div class="ld-sum" id="ld-sum"></div>'
            '<div class="ld-tab"><button data-t="watch">관심 종목</button><button data-t="cand">주도주 후보</button>'
            '<button data-t="sector">업종 순위</button><button data-t="search">종목 검색</button></div>'
            '<div id="ld-v"><div class="ld-empty">불러오는 중…</div></div>'
            '<p class="ld-note">· 실적 델타 = 올해 대비 내년 영업이익 증가율 − 올해 증가율(%p). 2025년까지 회사 공시, 2026년부터 FnGuide 컨센서스(WiseReport).<br>'
            '· 주봉·업종·테마·시가총액 = 네이버 증권. 평일 16:20 KST 계산(월~목은 이번 주 주봉이 그날 종가로 진행 중), 텔레그램 요약은 금요일만.<br>'
            '· 판정 틀: 한규범 「주도주 사이클로 읽는 2027년 투자전략」(2026.12.15)의 네 가지 신호(시간·실적 델타·4-26주 데드크로스·섹터 순위)만 씁니다. 업종 순위는 한스델타 분류 대신 네이버 업종으로 근사.<br>'
            '· 규칙으로 고른 자동 점검 목록이며 매수·매도 권유가 아닙니다. 투자 결과의 책임은 투자자 본인에게 있습니다.</p>'
            f'<script>{JS.replace("__URL__", DATA_URL)}</script>')
    d.joinpath("index.html").write_text(page("🚀 주도주", body, "../", "leader/", "LEADER CYCLE",
                                             "주도주 후보와 관심 종목 탈락 신호 · 평일 장 마감 뒤 갱신"), encoding="utf-8")
