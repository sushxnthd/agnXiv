const menuButton=document.querySelector('.menu');
function toggleNav(open){
 menuButton.setAttribute('aria-expanded',String(open));
 document.querySelector('.rooms').classList.toggle('open',open);
 document.querySelector('.bar').classList.toggle('is-open',open);
 document.documentElement.classList.toggle('sheet-open',open);
}
menuButton.onclick=()=>toggleNav(menuButton.getAttribute('aria-expanded')!=='true');
document.querySelector('.rooms').onclick=()=>toggleNav(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggleNav(false)});
matchMedia('(min-width:961px)').addEventListener('change',()=>toggleNav(false));
const topbar=document.querySelector('.bar');
addEventListener('scroll',()=>topbar.classList.toggle('is-scrolled',scrollY>8),{passive:true});
const reveals=new IntersectionObserver(entries=>entries.forEach(({target,isIntersecting})=>{
 if(isIntersecting){target.classList.add('is-visible');reveals.unobserve(target)}
}),{rootMargin:'0px 0px 8% 0px'});
document.querySelectorAll('[data-reveal]').forEach(el=>el.dataset.reveal==='load'?el.classList.add('is-visible'):reveals.observe(el));
for(const button of document.querySelectorAll('[data-st-prompt]')){
 button.onclick=async()=>{
   const label=button.querySelector('.sp-label');
   try{await navigator.clipboard.writeText(button.dataset.stPrompt);label.textContent='Copied';button.classList.add('is-copied');setTimeout(()=>{label.textContent='Copy setup prompt';button.classList.remove('is-copied')},1800)}
   catch{window.prompt('Copy this text',button.dataset.stPrompt)}
 };
}
const chart=document.querySelector('[data-rh-canvas]');
if(chart){
 const draw=()=>{
  const w=chart.clientWidth,h=chart.clientHeight,dpr=Math.min(2,devicePixelRatio||1);
  chart.width=w*dpr;chart.height=h*dpr;
  const c=chart.getContext('2d');c.scale(dpr,dpr);
  const x=v=>18+(w-36)*v/2;
  c.fillStyle='#f3f3f1';c.fillRect(18,52,x(1)-18,h-96);
  c.font='12px "Geist Mono",monospace';c.textAlign='center';
  for(let k=0;k<=100;k++){
   const a=x(k/50);c.fillStyle=k%25?'#bbb':'#181818';
   c.fillRect(a,h-44,1,k%5?5:10);
   if(!(k%25))c.fillText(k/50+'%',a,h-12)
  }
  c.fillStyle='#111';c.fillRect(x(1),38,1,h-82);c.fillText('1% TOLERANCE',x(1),23);
  for(const [i,name,t] of [[0,'Split-half',100*.006/.51],[1,'Spearman–Brown',100*.01/.68]]){
   const y=(h-92)*(.32+.4*i)+52;
   c.fillStyle='#111';c.fillRect(x(0),y,x(t)-18,1);c.fillRect(x(t)-5,y-5,10,10);
   c.textAlign='left';c.fillText(name,x(0)+8,y-15);c.fillText(t.toFixed(2)+'%',x(t)+12,y+4)
  }
 };
 new ResizeObserver(draw).observe(chart);document.fonts.ready.then(draw);
}

async function registryPages(url,limit=Infinity,needed=Infinity){
 const records=[];
 for(let page=1;page<=limit;page++){
  const response=await fetch(url+(url.includes('?')?'&':'?')+'per_page=100&page='+page,{signal:AbortSignal.timeout(12000)});
  if(!response.ok)throw Error([403,429].includes(response.status)?'GitHub request limit reached. Try again later or open the issue directly.':'Registry unavailable');
  const rows=await response.json();
  records.push(...rows);
  if(Number.isFinite(needed)&&records.filter(i=>!i.pull_request&&i.title?.startsWith('[AgnXiv Verify]')).length>=needed)break;
  if(rows.length<100||!response.headers.get('link')?.includes('rel="next"'))break;
 }
 return records;
}

for(const button of document.querySelectorAll('[data-copy]')){
 const label=button.innerText;
 button.onclick=async()=>{
  const value=document.querySelector(button.dataset.copy).textContent;
  try{await navigator.clipboard.writeText(value);button.innerText='Copied ✓';setTimeout(()=>button.innerText=label,2000)}
  catch{window.prompt('Copy this text',value)}
 };
}


async function copyText(button,text){
 const old=button.textContent;
 try{await navigator.clipboard.writeText(text);button.textContent='Copied ✓';button.disabled=true;setTimeout(()=>{button.textContent=old;button.disabled=false},1600)}
 catch{window.prompt('Copy this text',text)}
}
function workerField(raw,label){
 const line=String(raw||'').split(/\r?\n/).find(row=>row.startsWith('**'+label+':**'));
 return line?line.slice(label.length+5).replace(/[\x60*]/g,'').trim():'';
}
async function requestBinding(issue,comment){
 if(!comment)return 'Pending';
 const hash=workerField(comment.body,'Request SHA-256');
 if(!hash)return 'Legacy';
 if(!crypto.subtle)return 'Unavailable';
 const bytes=new TextEncoder().encode((issue.body||'').replace(/\r\n?/g,'\n'));
 const digest=await crypto.subtle.digest('SHA-256',bytes);
 const actual=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('');
 return actual===hash?'Matched':'Mismatch';
}
function gradeReport(comment,issue,binding){
 if(!comment)return issue.state==='open'?'AWAITING_RESULT':'INCONCLUSIVE';
 if(binding==='Mismatch'||binding==='Unavailable')return 'REQUEST_UNCONFIRMED';
 const get=k=>workerField(comment.body,k).toUpperCase(),status=get('Status');
 if(status==='FAILED')return 'EXECUTION_BLOCKED';
 if(status==='NEEDS_REVIEW')return 'EVIDENCE_INCOMPLETE';
 const grade=get('Evidence grade'),verdict=get('Raw numeric verdict')||get('Verdict');
 if(grade==='CONDITIONAL')return 'CONDITIONAL_EVIDENCE';
 if(status!=='SUCCEEDED'||grade!=='STRONG'||binding!=='Matched')return 'INCONCLUSIVE';
 if(verdict==='VERIFIED')return 'REPRODUCED';
 if(verdict==='PARTIALLY_VERIFIED')return 'PARTIALLY_REPRODUCED';
 if(verdict==='CONTRADICTED')return 'RESULT_DIVERGENCE';
 return 'INCONCLUSIVE';
}
function normalizePaper(value){
 return value.trim().replace(/^arxiv:\s*/i,'').replace(/^https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf)\//i,'').split(/[?#]/)[0].replace(/\/$/,'').replace(/\.pdf$/i,'').replace(/V(\d+)$/,'v$1');
}
function githubRoot(value){
 return value.trim().replace(/^https?:\/\/github\.com\//i,'').replace(/\/+$/,'').replace(/\.git$/i,'');
}
function publicRepo(value){
 return /^[a-z\d][a-z\d-]{0,38}\/(?!\.{1,2}$)[a-z\d_.-]{1,100}$/i.test(githubRoot(value));
}
function showRetry(node,callback){
 const b=document.createElement('button');
 b.type='button';b.className='button ghost retry';b.textContent='Try again ↻';
 b.onclick=()=>{b.remove();callback()};node.append(b)
}
for(const a of document.querySelectorAll('.rooms>a')){
 if(location.pathname.endsWith('.html')&&a.pathname===location.pathname&&!a.hash)a.setAttribute('aria-current','page');
}
document.querySelectorAll('.modal-backdrop').forEach(box=>{
 const link=box.querySelector('.modal-actions a');
 link.target='_blank';link.rel='noopener noreferrer';
 const copy=document.createElement('button');
 copy.type='button';copy.className='text-button copy-issue';copy.textContent='Copy issue text';
 copy.onclick=()=>copyText(copy,new URL(link.href).searchParams.get('body'));
 box.querySelector('.modal-actions').append(copy);
 box.addEventListener('keydown',event=>{
   if(event.key!=='Tab')return;
   const focusable=[...box.querySelectorAll('a[href],button:not(:disabled)')];
   const first=focusable[0],last=focusable.at(-1);
   if(document.activeElement===(event.shiftKey?first:last)){
    event.preventDefault();(event.shiftKey?last:first).focus()
   }
 });
});
const quick=document.createElement('dialog');
quick.className='quick';quick.setAttribute('aria-label','Search agnXiv');
quick.innerHTML='<div class="quick-top"><span>agnXiv / Quick search</span><button type="button" aria-label="Close quick search">Esc</button></div><form action="./lookup.html"><input name="q" maxlength="200" aria-label="Paper ID or attempt number" placeholder="Paper ID or attempt number" required><button aria-label="Search">→</button></form><div class="quick-links"><a href="./verify.html">Verify a claim <span>↗</span></a><a href="./result.html?issue=26">Open the DeepWalk record <span>↗</span></a><a href="./#validation">Compare two numbers <span>↗</span></a><a href="./docs.html">Read the quickstart <span>↗</span></a></div>';
document.body.append(quick);
quick.querySelector('button').onclick=()=>quick.close();
quick.addEventListener('click',event=>{if(event.target===quick||event.target.closest('a'))quick.close()});
function showSearch(){toggleNav(false);quick.showModal();quick.querySelector('input').focus()}
const searchKey=document.createElement('button');
searchKey.type='button';searchKey.className='search-key';searchKey.title='Quick search (/)';searchKey.setAttribute('aria-label','Quick search');searchKey.setAttribute('aria-keyshortcuts','/ Control+k Meta+k');
searchKey.innerHTML='<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M12 12l6 6"/></svg><kbd>/</kbd>';
searchKey.onclick=showSearch;
document.querySelector('.bar-end').prepend(searchKey);
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||quick.open||document.querySelector('.modal-backdrop:not(.hidden)')||e.target.matches('input,textarea,select,[contenteditable]'))return;
 if(e.key==='/'||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k')){e.preventDefault();showSearch()}
});

// Use only an official worker report, even when the thread has newer replies.
function workerResult(comments){
 return comments.findLast(c=>c.user?.login === 'github-actions[bot]' &&
  c.user?.type === 'Bot' && /^## AgnXiv result\s*(?:\r?\n|$)/.test(c.body||''));
}
