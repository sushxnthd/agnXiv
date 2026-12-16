function drawPlate(){
 const mount=document.getElementById('art');
 let seed=125,rand=()=>((seed=seed*16807%2147483647)/2147483647);
 let svg='<svg viewBox="-600 0 2440 540" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">';
 function line(d,cls=''){svg+='<path class="'+cls+'" d="'+d+'"/>'}
 function box(x,y,w,h,cls='',style=''){svg+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" class="'+cls+'" style="'+style+'"/>'}
 for(let i=0;i<18;i++){
  const y=62+i*21;
  const path='M-610 '+y+' H-500 C-210 '+y+' -180 '+(y*.52+130)+' 0 '+(y*.52+130)+' S146 '+(253+i*2)+' 250 '+(253+i*2);
  line(path);if(i%4===1)line(path,'pulse');
  for(let j=0;j<4;j++)box(-495+rand()*245,y-3,6,6,'white')
 }
 for(let k=2;k>=0;k--)box(250+k*10,140-k*10,260,260,'frame');
 for(let i=0;i<144;i++){
  const x=i%12,y=Math.floor(i/12);
  if(rand()<.27)continue;
  box(261+x*20,151+y*20,18,18,'pixel','--a:'+(.14+rand()*.85)+';animation-delay:-'+rand()*6+'s')
 }
 for(let i=0;i<7;i++){
  line('M530 '+(148+i*35)+' H570 L590 '+(148+i*35));
 }
 for(let i=0;i<63;i++){
  const x=590+i%9*48,y=124+Math.floor(i/9)*44;
  if(rand()<.16)continue;
  if(i%9!==8&&rand()<.63)line('M'+x+' '+y+'h50');
  if(i<54&&rand()<.36)line('M'+x+' '+y+'v46');
  for(let k=Math.floor(rand()*4);k>=0;k--)box(x+k*3,y-k*3,21,21,k===0&&rand()<.25?'white':'frame')
 }
 for(let i=0;i<5;i++){
  const x=613+i*85,y=155+(i%3)*74;
  line('M'+x+' '+y+'V'+(50+i*10)+' H1030 L1106 100','route');
  box(x-5,y-5,10,10,'white')
 }
 box(1106,76,48,48,'frame');line('M1116 101l10 10 18-22','tick');line('M1154 100H1850');
 for(let i=0;i<13;i++)box(1180+i*54,94,12,12,'diamond')
 for(let [x,y,label] of [[0,470,'Inputs'],[250,470,'Verifier'],[590,470,'Measurements'],[1080,170,'Record']])svg+='<text x="'+x+'" y="'+y+'">'+label.toUpperCase()+'</text>';
 mount.innerHTML=svg+'</svg>';
}
drawPlate();
const container = document.getElementById("jobs");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[character]);
}

function field(text, label) {
  const safe = label.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(text || "").match(
    new RegExp("\\*\\*" + safe + ":\\*\\*\\s*([^\\n]+)", "i")
  );
  return match ? match[1].replace(/[`*]/g, "").trim() : "";
}

function evidenceState(comment, issueState) {
  if (!comment) return issueState === "open" ? "AWAITING_RESULT" : "INCONCLUSIVE";
  const grade=field(comment.body,"Evidence grade").replaceAll("*","").toUpperCase();
  if (grade==="CONDITIONAL") return "CONDITIONAL_EVIDENCE";
  if (grade==="INCONCLUSIVE") return "INCONCLUSIVE";
  const verdict = (field(comment.body,"Raw numeric verdict")||field(comment.body,"Verdict")).replaceAll("*","").toUpperCase();
  if (verdict === "VERIFIED") return "REPRODUCED";
  if (verdict === "PARTIALLY_VERIFIED") return "PARTIALLY_REPRODUCED";
  if (verdict === "CONTRADICTED") return "RESULT_DIVERGENCE";
  if (verdict === "UNABLE_TO_VERIFY") return "INCONCLUSIVE";
  const status = field(comment.body, "Status").toLowerCase();
  if (status === "needs_review") return "EVIDENCE_INCOMPLETE";
  if (status === "failed") return "EXECUTION_BLOCKED";
  return issueState === "open" ? "AWAITING_RESULT" : "INCONCLUSIVE";
}

function stateClass(state) {
  if (state === "REPRODUCED") return "verified";
  if (state === "RESULT_DIVERGENCE") return "failed";
  return "review";
}

async function enrichedIssue(issue) {
  try {
    const comment = workerResult(await registryPages(issue.comments_url));
    return { issue, state: evidenceState(comment, issue.state) };
  } catch (error) {
    return {issue,state:"UNAVAILABLE"};
  }
}

async function loadJobs() {
  try {
    const response = await fetch(
      "https://api.github.com/repos/sushxnthd/agnXiv/issues?state=all&per_page=100",
      { headers: { Accept: "application/vnd.github+json" } }
    );
    if (!response.ok) throw new Error("GitHub API unavailable");
    const issues = (await response.json())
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
        ' · @' + esc(issue.user.login) + '</div></div>' +
        '<div class="run-date">' + date + '</div>' +
        '<div class="run-state"><span class="badge ' + stateClass(state) + '">' +
        esc(state) + '</span></div></a>';
    }).join("");
  } catch (error) {
    container.innerHTML = '<div class="loading">Live records are temporarily unavailable. <a class="raw-link" href="https://github.com/sushxnthd/agnXiv/issues">Browse requests on GitHub ↗</a></div>';
  }
}

const watcher=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){watcher.disconnect();loadJobs()}},{rootMargin:'360px'});watcher.observe(container);

const fields=[0,1,2].map(i=>document.getElementById('x'+i)),msg=document.getElementById('delta'),receipt=document.getElementById('receipt');
function compare(){
 const [reported,observed,percent]=fields.map(x=>x.valueAsNumber);
 const tolerance=Math.abs(reported)*percent/100,difference=Math.abs(observed-reported);
 const valid=[reported,observed,percent,tolerance,difference].every(Number.isFinite)&&percent>=0&&percent<=100;
 receipt.disabled=!valid;
 if(!valid){msg.textContent='Enter two numbers and a tolerance from 0% to 100%.';return}
 const scale=Math.max(tolerance,difference,1e-300),width=180*(tolerance/scale);
 const band=document.querySelector('#band');band.setAttribute('x',240-width);band.setAttribute('width',2*width);
 document.querySelector('#obs').setAttribute('transform','translate('+(240+180*((observed-reported)/scale))+',0)');
 const within=difference<=tolerance||(tolerance>0&&difference-tolerance<=Number.EPSILON*Math.abs(reported)*2);
 msg.textContent=(within?'Within':'Outside')+' tolerance · gap '+Number(difference.toPrecision(6))+' · allowance '+Number(tolerance.toPrecision(6));
 receipt.onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({scope:'Arithmetic only',reported,observed,percent,difference,tolerance,within},null,2)],{type:'application/json'}));a.download='comparison.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)};
}
fields.forEach(f=>f.oninput=compare);compare();
