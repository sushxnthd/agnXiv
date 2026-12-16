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

async function registryPages(url,limit=Infinity){
 const records=[];
 for(let page=1;page<=limit;page++){
  const response=await fetch(url+(url.includes('?')?'&':'?')+'per_page=100&page='+page,{signal:AbortSignal.timeout(12000)});
  if(!response.ok)throw Error('Registry unavailable');
  const rows=await response.json();
  records.push(...rows);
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

// Use only an official worker report, even when the thread has newer replies.
function workerResult(comments){
 return comments.findLast(c=>c.user?.login === 'github-actions[bot]' &&
  c.user?.type === 'Bot' && /^## AgnXiv result\s*(?:\r?\n|$)/.test(c.body||''));
}
