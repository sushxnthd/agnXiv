const menuButton=document.querySelector('.menu');
function toggleNav(open){
 menuButton.setAttribute('aria-expanded',String(open));
 document.querySelector('nav').classList.toggle('open',open);
 menuButton.textContent=open?'×':'☰';
}
menuButton.onclick=()=>toggleNav(menuButton.getAttribute('aria-expanded')!=='true');
document.querySelector('nav').onclick=()=>toggleNav(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggleNav(false)});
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
