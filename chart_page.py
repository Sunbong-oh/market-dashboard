"""차트탐색 (/chart/) — 8일선이 60일선을 뚫고 정배열로 가는 종목 목록 (사용자 지시 2026-12-21).

계산은 chart_scan.py(chart-scan.yml, 평일 16:20·18:20 KST)가 하고 chart-scan 브랜치 scan.json 에 저장한다.
이 파일은 사이트를 만들 때 그 scan.json 을 받아 페이지를 그린다(차트는 보는 사람 브라우저가 SVG 로 그림).
"""
import json
import os
import urllib.request
from html import escape

SCAN_URL = "https://raw.githubusercontent.com/Sunbong-oh/market-dashboard/chart-scan/scan.json"
UA = {"User-Agent": "Mozilla/5.0"}

CSS = """.cs-rule{background:#FBE7B0;color:#3D3A35;border-left:5px solid #F2A900;border-radius:10px;padding:10px 14px;font-size:14px;line-height:1.65;margin:0 0 12px;word-break:keep-all}
.cs-rule b{font-weight:900}
.cs-sum{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:0 0 12px}
@media (max-width:560px){.cs-sum{grid-template-columns:1fr 1fr}}
.cs-sum div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:9px 12px}
.cs-sum span{display:block;font-size:12.5px;color:var(--muted);font-weight:700}.cs-sum b{font-size:22px;font-variant-numeric:tabular-nums}
.cs-f{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
.cs-f button{font:700 13.5px/1.2 inherit;padding:7px 11px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--text);cursor:pointer}
.cs-f button.on{background:#3D3A35;color:#fff;border-color:#3D3A35}
.cs-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
@media (max-width:420px){.cs-g{grid-template-columns:minmax(0,1fr)}}
.cs-c{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 13px;min-width:0}
.cs-h{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}
.cs-n{font-size:17px;font-weight:900;color:var(--text);text-decoration:none;word-break:keep-all}
.cs-m{font-size:12px;color:var(--muted);margin-top:1px}
.cs-p{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.cs-p b{font-size:17px}.cs-p div{font-size:13px;font-weight:800}
.cs-b{display:inline-block;font-size:12px;font-weight:900;border-radius:6px;padding:2px 7px;margin-right:4px}
.cs-b.s0{background:#F2A900;color:#3D3A35}.cs-b.s1{background:#FBE7B0;color:#3D3A35}.cs-b.s2{background:var(--line);color:var(--text)}
.cs-b.nw{background:#d63c3c;color:#fff}
.cs-tags{margin:7px 0 4px}
.cs-c svg{display:block;width:100%;height:150px;margin:4px 0}
.cs-lg{display:flex;flex-wrap:wrap;gap:8px;font-size:11.5px;color:var(--muted);font-weight:700}
.cs-lg i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:3px}
.cs-k{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 8px;margin-top:8px;font-size:12.5px;font-variant-numeric:tabular-nums}
.cs-k span{display:block;color:var(--muted);font-size:11.5px}.cs-k b{font-weight:800}
.cs-q{font-size:12px;color:var(--muted);margin-top:6px;line-height:1.5}
.up{color:var(--up)}.down{color:var(--down)}
.cs-x{margin-top:16px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 14px;font-size:13.5px}
.cs-x summary{cursor:pointer;font-weight:800}
.cs-x li{margin:3px 0}
.cs-hist{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}
.cs-hist td,.cs-hist th{padding:7px 6px;border-top:1px solid var(--line);text-align:left;vertical-align:top}
.cs-hist th{background:#3D3A35;color:#fff;font-size:12.5px}
.cs-hist td:first-child{white-space:nowrap;font-weight:800}
.cs-note{font-size:12.5px;color:var(--muted);line-height:1.7;margin-top:14px}
.cs-sec{font-size:17px;font-weight:900;margin:20px 0 8px;padding-left:10px;border-left:5px solid #F2A900}"""

JS = r"""(function(){var H=SCAN.hits||[],box=document.getElementById('cs-g'),mode='all';
var ST=['완성','진행','초기'];
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function pc(v,d){if(v==null)return '-';return '<span class="'+(v>0?'up':v<0?'down':'')+'">'+(v>0?'+':'')+v.toFixed(d==null?1:d)+'%</span>'}
function won(v){return Math.round(v).toLocaleString('ko-KR')}
function cap(v){return v>=10000?(v/10000).toFixed(v>=100000?0:1)+'조':won(v)+'억'}
function md(s){return (+s.slice(4,6))+'/'+(+s.slice(6,8))}
function svg(h){var s=h.ser,n=s.c.length,W=300,Hh=150,all=[];
 [s.c,s.f,s.m,s.l,s.y].forEach(function(a){a.forEach(function(v){if(v!=null)all.push(v)})});
 var lo=Math.min.apply(0,all),hi=Math.max.apply(0,all);if(hi===lo){hi+=1;lo-=1}
 function X(i){return (i/(n-1)*W).toFixed(1)}function Y(v){return (Hh-6-(v-lo)/(hi-lo)*(Hh-12)).toFixed(1)}
 function line(a,c,w,dash){var p=[],o='';a.forEach(function(v,i){if(v!=null)p.push(X(i)+','+Y(v))});
  return '<polyline points="'+p.join(' ')+'" fill="none" stroke="'+c+'" stroke-width="'+w+'"'+(dash?' stroke-dasharray="4 3"':'')+' vector-effect="non-scaling-stroke" stroke-linejoin="round"/>'}
 var ci=s.d.indexOf(h.cross),mk='';
 if(ci>=0)mk='<line x1="'+X(ci)+'" x2="'+X(ci)+'" y1="0" y2="'+Hh+'" stroke="#d63c3c" stroke-width="1.2" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>'+
  '<circle cx="'+X(ci)+'" cy="'+Y(s.f[ci])+'" r="4" fill="#d63c3c"/>';
 return '<svg viewBox="0 0 '+W+' '+Hh+'" preserveAspectRatio="none" role="img" aria-label="'+esc(h.n)+' 일봉 종가와 이동평균">'+
  line(s.y,'#9a948a',1.4,true)+line(s.l,'#1c6dd0',2)+line(s.m,'#2f9e44',1.4)+line(s.c,'#3D3A35',1.6)+line(s.f,'#F2A900',2.6)+mk+'</svg>'}
function card(h){var si=ST.indexOf(h.stage),q=(h.q4||[]).map(function(x){return x[0].slice(2)+' '+won(x[1])+'억'}).join(' · ');
 return '<div class="cs-c"><div class="cs-h"><div><a class="cs-n" href="https://m.stock.naver.com/domestic/stock/'+h.code+'/total" target="_blank" rel="noopener">'+esc(h.n)+'</a>'+
  '<div class="cs-m">'+h.m+' · '+esc(h.s)+' · 시총 '+cap(h.c)+'</div></div>'+
  '<div class="cs-p"><b>'+won(h.close)+'</b><div>'+pc(h.p,2)+'</div></div></div>'+
  '<div class="cs-tags"><span class="cs-b s'+si+'">정배열 '+h.stage+'</span>'+(h.ago===0?'<span class="cs-b nw">오늘 돌파</span>':'')+
  '<span class="cs-m" style="display:inline">돌파 '+md(h.cross)+(h.ago?' ('+h.ago+'거래일 전)':'')+'</span></div>'+svg(h)+
  '<div class="cs-lg"><span><i style="background:#3D3A35"></i>종가</span><span><i style="background:#F2A900;height:4px"></i>8일</span><span><i style="background:#2f9e44"></i>20일</span>'+
  '<span><i style="background:#1c6dd0"></i>60일</span><span><i style="background:#9a948a"></i>120일</span><span style="color:#d63c3c">● 돌파일</span></div>'+
  '<div class="cs-k"><div><span>60일선 대비</span><b>'+pc(h.gap60)+'</b></div><div><span>60일선 5일 변화</span><b>'+pc(h.slope60,2)+'</b></div>'+
  '<div><span>돌파일 거래량</span><b>'+h.vx.toFixed(1)+'배</b></div><div><span>3개월 수익률</span><b>'+pc(h.r3m)+'</b></div>'+
  '<div><span>200일 고점 대비</span><b>'+pc(h.hi52)+'</b></div><div><span>PBR</span><b>'+(h.pbr!=null?h.pbr.toFixed(2)+'배':'데이터 없음')+'</b></div></div>'+
  (q?'<div class="cs-q">분기 영업이익: '+q+'</div>':'')+'</div>'}
function pass(h){return mode==='all'||(mode==='al'&&h.stage!=='초기')||(mode==='up'&&h.slope60>=0)||(mode==='vx'&&h.vx>=2)||(mode==='new'&&h.ago===0)}
function draw(){var L=H.filter(pass);box.innerHTML=L.length?L.map(card).join(''):'<p class="err">조건에 맞는 종목이 없습니다.</p>';
 document.querySelectorAll('.cs-f button').forEach(function(b){b.classList.toggle('on',b.dataset.m===mode)})}
document.querySelectorAll('.cs-f button').forEach(function(b){var m=b.dataset.m,c=H.filter(function(h){var o=mode;mode=m;var r=pass(h);mode=o;return r}).length;
 b.textContent+=' '+c;b.onclick=function(){mode=m;draw()}});draw()})();"""


def _get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def history(j):
    """날짜별 기록 표(오늘 빼고 최근 10일): 그날 목록 + 그날 종가 → 오늘 종가 수익률(오늘 목록에 다시 있는 것만 알 수 있어 빼고, 이름만)."""
    days = j.get("days") or {}
    rows = []
    for d in sorted(days, reverse=True)[:11]:
        L = days[d]
        top = [x for x in L if x["stage"] != "초기"]
        names = ", ".join(escape(x["n"]) + (f' <small>({x["stage"]})</small>' if x["stage"] != "초기" else "") for x in (top + [x for x in L if x["stage"] == "초기"])[:40])
        more = f" 외 {len(L) - 40}" if len(L) > 40 else ""
        rows.append(f'<tr><td>{escape(d[5:].replace("-", "/"))}<br><small>{len(L)}종목</small></td><td>{names}{more}</td></tr>')
    return ('<table class="cs-hist"><thead><tr><th>날짜</th><th>그날 목록(완성·진행 먼저)</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>") if rows else ""


def build(out, page):
    """/chart/ 페이지. site.yml 이 받아 둔 _chart/scan.json(없으면 raw 주소, 시험용 CHART_SCAN_FILE). 없으면 안내만."""
    f = os.environ.get("CHART_SCAN_FILE") or ("_chart/scan.json" if os.path.exists("_chart/scan.json") else "")
    j = json.loads(open(f, encoding="utf-8").read()) if f else _get(SCAN_URL)
    d = out / "chart"
    d.mkdir(parents=True, exist_ok=True)
    if not j or not j.get("date"):
        d.joinpath("index.html").write_text(page("📈 차트탐색", '<p class="err">아직 계산 결과가 없습니다. 평일 장 마감 뒤(16:20 무렵) 채워집니다.</p>',
                                                  "../", "chart/", "CHART SCAN", "8일선이 60일선을 뚫고 정배열로 가는 종목"), encoding="utf-8")
        return None
    r = j.get("rule") or {}
    hits, ex = j.get("hits") or [], j.get("excluded") or []
    n_al = sum(1 for h in hits if h["stage"] != "초기")
    n_new = sum(1 for h in hits if h["ago"] == 0)
    exl = "".join(f'<li>{escape(x["n"])} <small>({x["m"]}, {x["stage"]})</small> — {escape(x["why"])}</li>' for x in ex)
    data = ("var SCAN=" + json.dumps({"hits": hits}, ensure_ascii=False, separators=(",", ":")) + ";").replace("</", "<\\/")
    body = (f'<style>{CSS}</style>'
            f'<div class="cs-rule">📌 <b>8일 이동평균선이 60일선을 아래에서 위로 뚫은 지 {r.get("win", 5)}거래일 이내</b>이고, 오늘 종가가 60일선 위·8일선이 오르는 중인 종목입니다.<br>'
            '단계 — <b>완성</b>: 종가 &gt; 8일 &gt; 20일 &gt; 60일 &gt; 120일 · <b>진행</b>: 8일 &gt; 20일 &gt; 60일 · <b>초기</b>: 8일선만 60일선 위(20일선은 아직 아래)</div>'
            f'<div class="cs-sum"><div><span>기준일(종가)</span><b>{escape(j["date"][5:].replace("-", "/"))}</b></div>'
            f'<div><span>찾은 종목</span><b>{len(hits)}</b></div><div><span>정배열 완성·진행</span><b>{n_al}</b></div>'
            f'<div><span>오늘 새로 돌파</span><b>{n_new}</b></div></div>'
            '<div class="cs-f"><button data-m="all">전체</button><button data-m="al">정배열 완성·진행</button>'
            '<button data-m="up">60일선 오르는 중</button><button data-m="vx">돌파일 거래량 2배↑</button><button data-m="new">오늘 돌파</button></div>'
            '<div class="cs-g" id="cs-g"></div>'
            + (f'<details class="cs-x"><summary>조건은 맞지만 뺀 종목 {len(ex)}개 (4개 분기 연속 영업적자 · PBR {r.get("pbr_max", 25)}배 이상)</summary><ul>{exl}</ul></details>' if ex else "")
            + '<div class="cs-sec">날짜별 기록</div>' + history(j)
            + f'<p class="cs-note">· 대상: 코스피·코스닥 시가총액 {r.get("min_cap", 500):,}억원 이상 {j.get("universe", 0):,}종목(ETF·ETN·우선주·스팩 제외). '
            f'일봉 종가 기준 단순 이동평균, 계산 {escape(j.get("made", ""))} KST.<br>'
            '· 제외: 최근 4개 분기 연속 영업적자(네이버 증권 분기 실적), PBR 25배 이상(KB증권 현재가 기준 PBR, 매일 밤 갱신값). 값이 없으면 빼지 않고 "데이터 없음"으로 둡니다.<br>'
            '· 자료: 종목·시가총액·등락률 = 네이버 증권 업종별 시세(장 마감 16:05 수집), 일봉 = 네이버 증권 차트. 종목 이름을 누르면 네이버 증권이 열립니다.<br>'
            '· 정렬: 정배열 완성 → 진행 → 초기, 같은 단계는 최근 돌파 → 시가총액 큰 순.<br>'
            '· 이동평균 돌파는 가격의 결과를 보여 주는 지표로, 이후 상승을 보장하지 않습니다. 매수·매도 권유가 아닌 차트 점검용 목록이며, 투자 결과의 책임은 투자자 본인에게 있습니다.</p>'
            f'<script>{data}\n{JS}</script>')
    d.joinpath("index.html").write_text(page("📈 차트탐색", body, "../", "chart/", "CHART SCAN",
                                             f"8일선이 60일선을 뚫고 정배열로 가는 종목 · {escape(j['date'])} 종가"), encoding="utf-8")
    return {"date": j["date"], "n": len(hits)}
