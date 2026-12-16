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
  return match ? match[1].replace(/`/g, "").trim() : "";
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
    const response = await fetch(issue.comments_url + "?per_page=100");
    if(!response.ok) throw Error("Comments unavailable");
    const comments = await response.json();
    const comment = [...comments].reverse().find((item) =>
      item.user?.login === "github-actions[bot]" && item.user?.type === "Bot" && /^## AgnXiv result/m.test(item.body || "")
    );
    return { issue, state: evidenceState(comment, issue.state) };
  } catch (error) {
    return { issue, state: issue.state === "open" ? "AWAITING_RESULT" : "INCONCLUSIVE" };
  }
}

async function loadJobs() {
  try {
    const response = await fetch(
      "https://api.github.com/repos/sushxnthd/agnXiv/issues?state=all&per_page=30",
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
    container.innerHTML = '<div class="loading">Public runs are temporarily unavailable.</div>';
  }
}

loadJobs();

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
