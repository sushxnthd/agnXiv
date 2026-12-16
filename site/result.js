const root = document.getElementById("result-root");
const params = new URLSearchParams(window.location.search);
const issueNumber = Number(params.get("issue"));

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[char]);
}

function extract(text, label) {
  const safe = label.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const pattern = new RegExp("\\*\\*" + safe + ":\\*\\*\\s*([^\\n]+)", "i");
  const match = String(text || "").match(pattern);
  return match ? match[1].replace(/[`*]/g, "").trim() : null;
}

function section(text, heading) {
  const safe = heading.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(text || "").match(
    new RegExp("^###\\s+" + safe + "\\s*$\\n+([^#]+?)(?=^###\\s+|$)", "im")
  );
  return match ? match[1].trim().replace(/^_No response_$/i, "") : "";
}

function blockers(text) {
  const marker = "### Why AgnXiv stopped";
  const start = text.indexOf(marker);
  if (start < 0) return [];
  return text.slice(start + marker.length)
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.startsWith("- "))
    .map((line) => line.slice(2));
}

function additionalClaims(text) {
  const marker = "### Additional zero-manifest claims";
  const index = text.indexOf(marker);
  if (index < 0) return [];
  return text.slice(index + marker.length)
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.startsWith("- "))
    .map((line) => line.slice(2));
}

function badgeClass(status) {
  const upper = String(status || "").toUpperCase();
  if (upper === "REPRODUCED") return "verified";
  if (upper === "RESULT_DIVERGENCE") return "failed";
  return "review";
}

async function load() {
  if (!Number.isSafeInteger(issueNumber) || issueNumber <= 0) {
    renderError("No verification record selected.", "Open a run from the registry or start a new verification.");
    return;
  }
  try {
    const issueUrl = "https://api.github.com/repos/sushxnthd/agnXiv/issues/" + issueNumber;
    const [response,comments]=await Promise.all([fetch(issueUrl,{signal:AbortSignal.timeout(12000)}),registryPages(issueUrl+'/comments')]);
    const issue=await response.json();
    if(!response.ok||issue.number!==issueNumber||issue.pull_request||!issue.title?.startsWith('[AgnXiv Verify]'))throw Error('Invalid request');
    const official=workerResult(comments);
    const binding=await requestBinding(issue,official);
    const conflict=['Mismatch','Unavailable'].includes(binding);
    render(issue,conflict?null:official,gradeReport(official,issue,binding));
    const summary=document.createElement('section');
    summary.className='record-note';
    const description={
      Matched:'The current request matches the worker’s SHA-256 fingerprint.',
      Mismatch:'This request changed after execution. The worker report belongs to different inputs. Review the issue history before rerunning.',
      Unavailable:'This browser could not check the original request. The verdict is withheld.',
      Legacy:'This older report predates request fingerprints. Check the original thread before relying on its inputs.',
      Pending:issue.state==='open'?'Waiting for a worker report. Refresh to check this request.':'This issue closed without a worker report.'
    };
    summary.innerHTML='<div><strong>Request check · '+binding+'</strong><p>'+description[binding]+'</p></div>';
    const tools=document.createElement('div');tools.className='tool-buttons';
    const copy=document.createElement('button');copy.type='button';copy.className='text-button';copy.textContent='Copy record link';
    copy.onclick=()=>copyText(copy,location.href);
    const reload=document.createElement('button');reload.className='text-button';reload.textContent='Refresh ↻';reload.onclick=()=>{reload.disabled=true;reload.textContent='Checking…';load()};
    tools.append(copy,reload);summary.append(tools);root.querySelector('.result-header').after(summary);
    if(conflict)root.querySelector('a[href*="challenge.html"]')?.remove();
    if(binding==='Matched'){
      const hash=document.createElement('div');hash.innerHTML='<dt>Request SHA-256</dt><dd>'+esc(workerField(official.body,'Request SHA-256'))+'</dd>';root.querySelector('.fact-list').append(hash)
    }
    if(official){
      const link=document.createElement('a');
      link.className='button ghost';
      link.href=official.html_url||issue.html_url;
      link.textContent='Worker report ↗';
      root.querySelector('.result-actions').append(link);
    }
    const action=document.createElement('button');
    action.className='button ghost';action.textContent='Export record ↓';
    action.onclick=()=>{
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([JSON.stringify({requestCheck:binding,issueNumber,source:issue.html_url,request:issue.body,workerComment:official?.html_url||null,report:official?.body||null},null,2)],{type:'application/json'}));
      a.download='AX-GH-'+issue.number+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
    };
    root.querySelector('.result-actions').append(action);
  } catch (error) {
    renderError("Verification record unavailable.", "The public AgnXiv record could not be loaded right now.");
    showRetry(root,load);
  }
}

function render(issue, comment, state) {
  const raw = comment ? comment.body : "";
  
  const repository = extract(raw, "Repository") || section(issue.body, "Public GitHub repository") || "Unknown repository";
  const gitRef = extract(raw, "Git ref") || section(issue.body, "Git ref") || "Unknown";
  const paperId = section(issue.body, "arXiv ID");
  const commit = extract(raw, "Pinned commit");
  const automation = extract(raw, "Automation");
  const verdict = extract(raw, "Raw numeric verdict") || extract(raw, "Verdict");
  const evidenceGrade = extract(raw, "Evidence grade");
  const claim = extract(raw, "Claim");
  const expected = extract(raw, "Expected");
  const observed = extract(raw, "Observed");
  const stopped = blockers(raw);
  const failure=extract(raw,'Error');
  if(failure)stopped.push(failure);
  const otherClaims = additionalClaims(raw);
  const title = issue.title.replace("[AgnXiv Verify]", "").trim() || "Verification request";

  const stateClass = badgeClass(state);

  let primary = "";
  if (automation && !verdict) {
    const match = automation.match(/[0-9.]+%/);
    const percent = match ? Math.min(100,parseFloat(match[0])||0)+"%" : "0%";
    primary =
      '<section class="result-panel">' +
      '<div class="eyebrow">Evidence state</div>' +
      '<div class="big-metric compact-metric">' + esc(state) + '</div>' +
      '<p class="subtle">Automation coverage: ' + esc(automation) + '</p>' +
      '<div class="progress"><span style="width:' + esc(percent) + '"></span></div>' +
      '</section>';
  } else if (verdict) {
    primary =
      '<section class="result-panel">' +
      '<div class="eyebrow">Evidence state</div>' +
      '<div class="big-metric compact-metric">' + esc(state) + '</div>' +
      (claim ? '<p>' + esc(claim) + '</p>' : '') +
      '<p class="verifier-note">Underlying numeric verdict: <code>' + esc(verdict) + '</code>' +
      (evidenceGrade ? ' · evidence grade: <code>' + esc(evidenceGrade) + '</code>' : '') + '</p>' +
      '</section>';
  } else {
    primary =
      '<section class="result-panel">' +
      '<div class="eyebrow">Execution</div>' +
      '<h2>' + esc(state.replaceAll('_',' ')) + '</h2>' +
      '<p class="subtle">No numeric verdict is available. Inspect the public issue for worker updates.</p>' +
      '</section>';
  }

  const additionalHtml = otherClaims.length
    ? '<section class="result-panel" style="margin-top:28px"><h2>Additional checked claims</h2>' +
      '<ul class="blocker-list">' + otherClaims.map((item) => '<li>' + esc(item) + '</li>').join('') +
      '</ul></section>'
    : '';

  const blockersHtml = stopped.length
    ? '<section class="result-panel" style="margin-top:28px"><h2>Why AgnXiv stopped</h2>' +
      '<ul class="blocker-list">' + stopped.map((item) => '<li>' + esc(item) + '</li>').join('') +
      '</ul></section>'
    : '';

  const paperFact = paperId
    ? '<div><dt>Paper</dt><dd>arXiv:' + esc(paperId) + '</dd></div>'
    : '';
  const paperAction = paperId
    ? '<a class="button ghost" href="./lookup.html?q=' + encodeURIComponent(paperId) + '">View paper evidence</a>'
    : '';
  const challengeAction =
    '<a class="button ghost" href="./challenge.html?issue=' + issue.number + '">Challenge this attempt</a>';

  root.innerHTML =
    '<section class="result-header">' +
      '<div><div class="eyebrow">AgnXiv attempt · AX-GH-' + issue.number + '</div>' +
      '<h1>' + esc(title) + '</h1>' +
      '<p>Submitted ' + new Date(issue.created_at).toLocaleString() + '</p></div>' +
      '<span class="badge ' + stateClass + '">' + esc(state) + '</span>' +
    '</section>' +
    '<div class="result-grid"><div>' + primary + additionalHtml + blockersHtml + '</div>' +
      '<aside class="result-panel"><h2>Provenance</h2><dl class="fact-list">' +
        paperFact +
        '<div><dt>Repository</dt><dd>' + esc(repository) + '</dd></div>' +
        '<div><dt>Submitted ref</dt><dd>' + esc(gitRef) + '</dd></div>' +
        '<div><dt>Pinned commit</dt><dd>' + esc(commit || "Unavailable") + '</dd></div>' +
        (expected ? '<div><dt>Expected</dt><dd>' + esc(expected) + '</dd></div>' : '') +
        (observed ? '<div><dt>Observed</dt><dd>' + esc(observed) + '</dd></div>' : '') +
        '<div><dt>Attempt ID</dt><dd>AX-GH-' + issue.number + '</dd></div>' +
      '</dl><a class="raw-link" href="' + issue.html_url + '">Inspect execution provenance →</a></aside>' +
    '</div>' +
    '<div class="result-actions">' + paperAction + challengeAction +
      '<a class="button primary" href="./verify.html' + (paperId ? '?arxiv=' + encodeURIComponent(paperId) : '') + '">Add an independent attempt</a></div>';
}

function renderError(title, message) {
  root.innerHTML =
    '<div class="error-state"><div class="eyebrow">AgnXiv</div>' +
    '<h1>' + esc(title) + '</h1><p>' + esc(message) + '</p>' +
    '<a class="button primary" href="./lookup.html">Search evidence</a></div>';
}

load();
