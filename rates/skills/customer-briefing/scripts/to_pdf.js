// 사용: NODE_PATH=$(npm root -g) node to_pdf.js <대시보드.html>  → 같은 이름 .pdf (있으면 중단)
const {chromium}=require('playwright');const fs=require('fs');
const src=process.argv[2],out=src.replace(/\.html$/,'.pdf');
if(fs.existsSync(out)){console.error('같은 이름 PDF가 있어 덮어쓰지 않음: '+out);process.exit(1)}
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1100,height:1400},colorScheme:'light'});
await p.goto('file://'+src);await p.waitForTimeout(800);
await p.addStyleTag({content:'.btn{display:none!important}.locked{opacity:1!important}'});
await p.evaluate(()=>{document.querySelectorAll('textarea').forEach(t=>{const d=document.createElement('div');d.textContent=t.value;d.style.cssText='white-space:pre-wrap;border:1px solid var(--ln);background:var(--bg);padding:10px;font-size:14px;line-height:1.7';t.replaceWith(d)});const s4=document.getElementById('b4').closest('section');s4.style.breakBefore='page';s4.style.breakInside='auto'});
const lbl=await p.$eval('.sh .tg',e=>e.textContent);
await p.emulateMedia({media:'screen'});
await p.pdf({path:out,format:'A4',printBackground:true,scale:0.72,margin:{top:'12mm',bottom:'14mm',left:'10mm',right:'10mm'},displayHeaderFooter:true,
 headerTemplate:`<div style="font-size:7px;width:100%;padding:0 10mm;color:#6E6A62;font-family:sans-serif">고객 시황 안내 대시보드 · ${lbl}</div>`,
 footerTemplate:'<div style="font-size:7px;width:100%;padding:0 10mm;color:#6E6A62;font-family:sans-serif;display:flex;justify-content:space-between"><span>출처: 네이버 증권 · 특정 금융투자회사 발간 자료가 아님 · 투자 권유 아님</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'});
console.log(out);await b.close()})();
