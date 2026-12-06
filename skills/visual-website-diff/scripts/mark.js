(() => {
if(window.__vwdLoaded)return;window.__vwdLoaded=1;
const BLOCK=new Set('p li h1 h2 h3 h4 h5 h6 td th dt dd div section article header footer nav main aside ul ol dl table tr thead tbody tfoot figure figcaption blockquote label button form details summary pre'.split(' '));
const SKIP=new Set('script style noscript template svg head title'.split(' '));
const OWN=e=>e.id==='vwd-bar'||e.id==='vwd-banner'||e.classList?.contains('vwd-callout')||e.classList?.contains('vwd-was');
const SELF=document.currentScript;
const HL=!!(window.CSS&&CSS.highlights&&window.Highlight);
const BASE=SELF&&SELF.src?new URL('.',SELF.src).href:location.origin+'/__review/';
const ROOT=((SELF&&SELF.dataset.root)||'/').replace(/\/?$/,'/');
const key=p=>{ if(p.startsWith(ROOT)) p=p.slice(ROOT.length-1); return p.replace(/^\/+|\/+$/g,'').replace(/\//g,'__')||'home'; };
const cache={};
function runs(){ const out=[]; let cur=null;
  const walk=(n)=>{ for(const c of n.childNodes){ if(c.nodeType===3){ if(!c.data) continue; if(!cur){cur={nodes:[],text:''}; out.push(cur);} cur.nodes.push([c,cur.text.length]); cur.text+=c.data; }
    else if(c.nodeType===1){ const t=c.tagName.toLowerCase(); if(SKIP.has(t)||OWN(c)) continue; const b=BLOCK.has(t)||(t==='a'&&!!c.parentElement.closest('nav,header,footer')); if(b) cur=null; walk(c); if(b) cur=null; } } };
  walk(document.body); return out.filter(r=>r.text.trim()); }
function rangeIn(run,a,b){ const at=(off,end)=>{ let lo=0,hi=run.nodes.length-1; while(lo<hi){const m=(lo+hi+1)>>1; if(run.nodes[m][1]<=off) lo=m; else hi=m-1;} return [run.nodes[lo][0],off-run.nodes[lo][1]]; };
  const r=document.createRange(); const [sn,so]=at(a); const [en,eo]=at(b-1); r.setStart(sn,so); r.setEnd(en,eo+1); return r; }
const esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
function style(){ let st=document.getElementById('vwd-style'); if(!st){st=document.createElement('style');st.id='vwd-style';document.head.appendChild(st);}
 const PRESET={yellow:'#ffe600',green:'#9dff8a',blue:'#8fd3ff',orange:'#ffb347'};
 const mk=new URLSearchParams(location.search).get('mark');
 const MARK=PRESET[mk]||(mk&&/^[0-9a-f]{6}$/i.test(mk)?'#'+mk:'#ffe600');
 st.textContent=`::highlight(vwd-changed){background-color:${MARK};color:#111} img.vwd-img{outline:5px solid ${MARK};outline-offset:3px}
#vwd-bar{position:fixed;right:16px;bottom:90px;z-index:10000;background:#111;color:#ffe600;font:600 14px sans-serif;padding:8px 12px;border-radius:10px;display:flex;gap:8px;align-items:center} #vwd-bar button{background:#ffe600;color:#111;border:0;border-radius:6px;padding:4px 10px;cursor:pointer;font:700 12px/1 sans-serif;white-space:nowrap} #vwd-bar button:hover{background:#fff27a}
#vwd-banner{position:fixed;left:50%;transform:translateX(-50%);top:70px;z-index:10000;background:#111;color:#ffe600;font:800 14px sans-serif;padding:8px 16px;border-radius:10px}
.vwd-was{display:block;flex-basis:100%;width:100%;max-width:100%;box-sizing:border-box;margin:6px 0 8px;background:#111;color:#fff;font:500 12.5px/1.45 sans-serif;padding:7px 10px;border-radius:8px;text-align:left;letter-spacing:0;text-transform:none;white-space:normal} .vwd-was b{display:block;font-size:10px;letter-spacing:.06em;color:#ffe600;margin:3px 0 1px} .vwd-was del{background:#7a1020;color:#ffb3b3} .vwd-was .vwd-sep{display:block;height:1px;background:#444;margin:5px 0}
.vwd-callout{position:absolute;z-index:9999;background:#111;border-radius:8px;padding:6px 8px;font:500 12px/1.4 sans-serif;color:#fff;box-shadow:0 4px 14px rgba(0,0,0,.25);white-space:normal}
.vwd-callout b{display:block;font-size:10px;letter-spacing:.06em;color:#ffe600;margin:2px 0} .vwd-callout del{background:#7a1020;color:#ffb3b3} .vwd-callout .vwd-arrow{position:absolute;top:6px;font-size:16px;color:#111;font-weight:900}`; }
let last='';
async function run(force){
  const k=key(location.pathname);
  if(!(k in cache)){ try{ const r=await fetch(BASE+'pages/'+k+'.json',{cache:'no-store'}); cache[k]=r.ok?await r.json():null; }catch(e){ cache[k]=null; } }
  const data=cache[k]; style();
  document.querySelectorAll('.vwd-callout,.vwd-was,#vwd-banner').forEach(e=>e.remove()); if(HL) CSS.highlights.delete('vwd-changed');
  document.querySelectorAll('img.vwd-img').forEach(i=>i.classList.remove('vwd-img'));
  const rs=runs(); const ranges=[]; const anchors=[];
  if(data&&data.newPage){ const main=document.querySelector('main')||document.body; for(const r of rs){ if(main.contains(r.nodes[0][0])){ const s=r.text.length-r.text.trimStart().length; ranges.push(rangeIn(r,s,r.text.trimEnd().length)); } }
    const b=document.createElement('div'); b.id='vwd-banner'; b.textContent='NEW PAGE \u2014 everything on it is new'; document.body.appendChild(b);
    document.querySelectorAll('main img').forEach(i=>i.classList.add('vwd-img')); }
  else if(data){
    const byText={}; for(const r of rs){ (byText[r.text]=byText[r.text]||[]).push(r); }
    for(const e of data.entries){ const r=(byText[e.text]||[])[e.nth]; if(!r) continue;
      const mine=[]; for(const [a,b] of e.spans){ if(b>a){ const rg=rangeIn(r,a,b); ranges.push(rg); mine.push(rg);} }
      const p=r.nodes[0][0].parentElement.closest('[hidden]'); if(p) p.hidden=false; const dt=r.nodes[0][0].parentElement.closest('details'); if(dt&&!dt.open) dt.open=true;
      anchors.push({e,rg:mine[0]||rangeIn(r,r.text.length-r.text.trimStart().length,r.text.trimEnd().length),node:r.nodes[0][0]}); }
    for(const s of (data.imgs||[])) document.querySelectorAll('img').forEach(i=>{ if(i.getAttribute('src')===s) i.classList.add('vwd-img'); });
  }
  if(HL) CSS.highlights.set('vwd-changed', new Highlight(...ranges));
  const boxes=new Map();
  for(const {e,node} of anchors){
    let html='';
    if(e.old!==null&&e.old!==undefined){ let o='',p=0; for(const [a,b] of e.gone){ o+=esc(e.old.slice(p,a))+'<del>'+esc(e.old.slice(a,b))+'</del>'; p=b;} o+=esc(e.old.slice(p)); html+='<b>\u25b2 OLD TEXT</b>'+o; }
    else if(e.isNew) html+='<b>\u25b2 NEW \u2014 not on the page before</b>';
    for(const x of (e.removed||[])) html+='<b>REMOVED HERE</b><del>'+esc(x)+'</del>';
    if(!html) continue;
    const blk=node.parentElement.closest('nav,header,footer')||node.parentElement.closest('p,li,td,th,dt,dd,h1,h2,h3,h4,h5,h6,label,button,summary,figcaption,div,section')||node.parentElement;
    const inside=blk.matches('td,th,li,dd,dt');
    let box=boxes.get(blk);
    if(!box){ box=document.createElement('div'); box.className='vwd-was'; if(inside) blk.appendChild(box); else blk.after(box); boxes.set(blk,box); }
    else box.insertAdjacentHTML('beforeend','<span class="vwd-sep"></span>');
    box.insertAdjacentHTML('beforeend',html);
  }
  const pts=[...document.querySelectorAll('img.vwd-img'),...anchors.map(a=>a.rg)].map(x=>x.getBoundingClientRect()).filter(b=>b.height>0).map(b=>b.top+scrollY).sort((a,b)=>a-b).filter((y,i,arr)=>i===0||y-arr[i-1]>40);
  let bar=document.getElementById('vwd-bar'); if(!bar){ bar=document.createElement('div'); bar.id='vwd-bar'; bar.innerHTML='<button type="button" title="Previous change">\u2039 Prev</button><span></span><button type="button" title="Next change">Next \u203a</button>'; document.body.appendChild(bar); }
  bar.__pts=pts; if(bar.__k===undefined||force) bar.__k=-1;
  const go=()=>{ const t=bar.__pts; if(!t.length) return; window.scrollTo({top:t[bar.__k]-200}); bar.children[1].textContent=`Change ${bar.__k+1}/${t.length}`; if(!location.hash||/^#change-\d+$/.test(location.hash)) history.replaceState(history.state,'','#change-'+(bar.__k+1)); };
  bar.children[0].onclick=()=>{ const n=bar.__pts.length; if(!n) return; bar.__k=bar.__k<=0?n-1:bar.__k-1; go(); };
  bar.children[2].onclick=()=>{ const n=bar.__pts.length; if(!n) return; bar.__k=(bar.__k+1)%n; go(); };
  bar.children[1].textContent = data&&data.newPage ? 'New page' : (pts.length ? (bar.__k>=0?`Change ${bar.__k+1}/${pts.length}`:`${pts.length} change${pts.length===1?'':'s'}`) : 'No changes on this page');
  const deep=/^#change-(\d+)$/.exec(location.hash); if(deep&&bar.__k<0&&pts.length){ bar.__k=Math.min(+deep[1],pts.length)-1; go(); }
  window.__vwdMarked={entries:data&&data.entries?data.entries.length:0,matched:anchors.length,ranges:ranges.length,spots:pts.length};
  last=k+':'+anchors.length;
}
let path=null,t=null; const later=(ms,f)=>{ clearTimeout(t); t=setTimeout(()=>run(f).catch(console.error),ms); };
setInterval(()=>{ if(location.pathname!==path){ path=location.pathname; later(1200,true); } },400);
addEventListener('load',()=>later(800,true)); addEventListener('resize',()=>later(500,false));
setInterval(()=>{ if(document.hidden) return; const h=HL&&CSS.highlights.get('vwd-changed'); const k=key(location.pathname); const d=cache[k];
  const lost = h && [...h].some(r=>!r.startContainer.isConnected||!r.endContainer.isConnected);
  const missing = d && !d.newPage && window.__vwdMarked && window.__vwdMarked.matched < d.entries.length;
  const boxesGone = window.__vwdMarked && window.__vwdMarked.matched>0 && document.querySelectorAll('.vwd-was').length===0 && !(d&&d.newPage);
  window.__vwdRetry=window.__vwdRetry||{}; const n=window.__vwdRetry[k]||0;
  if(lost||boxesGone||(missing&&n<5)){ if(missing) window.__vwdRetry[k]=n+1; later(300,false); } },1000);
let st=null; addEventListener('scroll',()=>{ clearTimeout(st); st=setTimeout(()=>{ const k=key(location.pathname); const d=cache[k]; if(d&&!d.newPage&&window.__vwdMarked&&window.__vwdMarked.matched<d.entries.length) run(false).catch(console.error); },900); },{passive:true});
})();
