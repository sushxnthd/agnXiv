const container = document.getElementById("jobs");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[character]);
}

function stateClass(state) {
  if (state === "REPRODUCED") return "verified";
  if (state === "RESULT_DIVERGENCE") return "failed";
  return "review";
}

async function enrichedIssue(issue) {
  try {
    const comment = workerResult(await registryPages(issue.comments_url));
    return { issue, state: gradeReport(comment,issue,await requestBinding(issue,comment)) };
  } catch (error) {
    return {issue,state:"UNAVAILABLE"};
  }
}

async function loadJobs() {
  try {
    const issues = (await registryPages('https://api.github.com/repos/sushxnthd/agnXiv/issues?state=all',Infinity,7))
      .filter((item) => !item.pull_request && item.title.startsWith("[AgnXiv Verify]"))
      .slice(0, 7);

    if (!issues.length) {
      container.innerHTML = '<div class="loading">No public verification runs yet.</div>';
      return;
    }

    const records = await Promise.all(issues.map(enrichedIssue));
    container.innerHTML = records.map(({ issue, state }) => {
      const title = issue.title.replace("[AgnXiv Verify]", "").trim() || "Verification request";
      const date = new Date(issue.created_at).toLocaleDateString(undefined, {
        year:"numeric",month:"short",day:"numeric"
      });
      return '<a class="run-row" href="./result.html?issue=' + issue.number + '">' +
        '<div><div class="run-title">' + esc(title) + '</div>' +
        '<div class="run-meta">AX-GH-' + String(issue.number).padStart(5,"0") +
        ' · @' + esc(issue.user?.login||"unknown") + '</div></div>' +
        '<div class="run-date">' + date + '</div>' +
        '<div class="run-state"><span class="badge ' + stateClass(state) + '">' +
        esc(state) + '</span></div></a>';
    }).join("");
  } catch (error) {
    container.innerHTML = '<div class="loading">Live records are temporarily unavailable. Try refreshing, or <a class="raw-link" href="https://github.com/sushxnthd/agnXiv/issues">Browse requests on GitHub ↗</a></div>';
  }
}

const refresh=document.getElementById('refresh-runs');
refresh.onclick=async()=>{watcher.disconnect();refresh.disabled=true;refresh.textContent='Refreshing…';try{await loadJobs()}finally{refresh.disabled=false;refresh.textContent='Refresh runs ↻'}};
const watcher=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){watcher.disconnect();loadJobs()}},{rootMargin:'360px'});watcher.observe(container);

const fields=[0,1,2].map(i=>document.getElementById('x'+i));
const byId=id=>document.getElementById(id);
const msg=byId('delta'),receipt=byId('receipt'),sweep=byId('sweep'),share=byId('share-calc');
const presets=[[.51,.504,1],[.68,.67,1]];
const options=[...document.querySelectorAll('[data-sample]')];
let data=null;
const brief=value=>String(Number(value.toPrecision(6)));
function compare(){
 const [reported,observed,percent]=fields.map(x=>x.valueAsNumber);
 const tolerance=Math.abs(reported)*(percent/100),difference=Math.abs(observed-reported);
 const valid=[reported,observed,percent,tolerance,difference].every(Number.isFinite)&&percent>=0&&percent<=100;
 const sample=presets.findIndex(([a,b])=>reported===a&&observed===b);
 options.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===sample)));
 byId('metric-label').textContent=['Split-half reliability','Spearman–Brown'][sample]||'Custom comparison';
 share.disabled=receipt.disabled=!valid;
 document.querySelector('.instrument').style.visibility=valid?'visible':'hidden';
 if(!valid){
  data=null;msg.textContent='Enter two finite numbers and a tolerance from 0% to 100%.';
  byId('gap-value').textContent='—';byId('gap-label').textContent='';byId('sweep-value').textContent='';return;
 }
 const range=percent<=3?3:percent<=10?10:100;
 sweep.max=String(range);sweep.value=String(percent);
 byId('sweep-value').textContent=brief(percent)+'%';
 const scale=Math.max(tolerance,difference,Number.MIN_VALUE);
 const w=212*(tolerance/scale),x=270+212*((observed-reported)/scale);
 byId('band').setAttribute('x',270-w);byId('band').setAttribute('width',w*2);
 byId('obs').setAttribute('transform','translate('+x+' 0)');
 byId('label-reported').textContent=brief(reported);
 const label=byId('label-observed');label.setAttribute('x',Math.min(453,Math.max(87,x)));label.textContent=brief(observed);
 const within=difference<=tolerance||(tolerance>0&&difference-tolerance<=Number.EPSILON*Math.abs(reported)*2);
 const rel=reported===0?null:difference/Math.abs(reported)*100;
 const relative=Number.isFinite(rel)?rel:null;
 const shown=relative===null?brief(difference):((relative>0&&relative<.005)||relative>=10000?relative.toExponential(2):relative.toFixed(2))+'%';
 byId('gap-value').textContent=shown;byId('gap-value').classList.toggle('long',shown.length>7);
 byId('gap-label').textContent=relative===null?'absolute gap':'relative gap';
 msg.textContent=(within?'Within':'Outside')+' tolerance · gap '+brief(difference)+' · allowance '+brief(tolerance);
 data={scope:'Arithmetic only',reported,observed,percent,difference,tolerance,relativeGapPercent:relative,within};
}
function setNumbers(values){fields.forEach((el,i)=>el.value=values[i]);compare()}
fields.forEach(f=>f.oninput=compare);
sweep.oninput=()=>{fields[2].value=sweep.value;compare()};
options.forEach((el,i)=>el.onclick=()=>setNumbers(presets[i]));
byId('reset-calc').onclick=()=>{setNumbers(presets[0]);history.replaceState(null,'',location.pathname+'#validation')};
share.onclick=()=>{if(!data)return;const u=new URL(location.pathname,location.origin);u.searchParams.set('compare',fields.map(f=>f.value).join(','));u.hash='validation';copyText(share,u.href)};
receipt.onclick=()=>{if(!data)return;const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='comparison.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)};
const seed=new URLSearchParams(location.search).get('compare')?.split(',');
if(seed?.length===3&&seed.every(v=>v.trim()&&Number.isFinite(Number(v))))setNumbers(seed.map(Number));else compare();
