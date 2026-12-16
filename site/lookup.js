const form = document.getElementById("lookup-form");
const input = document.getElementById("lookup-query");
const result = document.getElementById("lookup-result");

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[char]);
}

function normalizeArxiv(value){return normalizePaper(value)}
function issueNumberFromRecord(value){
 const match=value.trim().match(/^(?:(?:AX-GH-|#)?|https:\/\/github\.com\/sushxnthd\/agnXiv\/issues\/|https:\/\/sushxnthd\.github\.io\/agnXiv\/result\.html\?issue=)(\d+)\/?$/i);
 return match&&Number.isSafeInteger(+match[1])?+match[1]:null
}
function section(body, heading) {
  const safe = heading.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(body || "").match(
    new RegExp("^###\\s+" + safe + "\\s*$\\n+([^#]+?)(?=^###\\s+|$)", "im")
  );
  return match ? match[1].trim().replace(/^_No response_$/i, "") : "";
}

function field(text, label) {
  const safe = label.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(text || "").match(
    new RegExp("\\*\\*" + safe + ":\\*\\*\\s*(?:\\*\\*)?([^\\n*]+)", "i")
  );
  return match ? match[1].replace(/[`*]/g, "").trim() : "";
}

function badgeClass(state) {
  if (state === "REPRODUCED") return "verified";
  if (state === "RESULT_DIVERGENCE") return "failed";
  return "review";
}

async function loadIssueAttempt(issue) {
  const comment = workerResult(await registryPages(issue.comments_url));
  const state = gradeReport(comment,issue,await requestBinding(issue,comment));
  return {
    paper: section(issue.body,"arXiv ID"),number: issue.number,
    state,
    created: issue.created_at,
    repository: comment ? field(comment.body, "Repository") : section(issue.body, "Public GitHub repository"),
    gitRef: comment ? field(comment.body, "Git ref") : section(issue.body, "Git ref"),
    commit: comment ? field(comment.body, "Pinned commit") : "",
    automation: comment ? field(comment.body, "Automation") : "",
    expected: comment ? field(comment.body, "Expected") : "",
    observed: comment ? field(comment.body, "Observed") : ""
  };
}

function renderNoRecord(arxiv) {
  result.classList.remove("hidden");
  result.innerHTML =
    '<div class="lookup-empty"><div class="eyebrow">No matching request</div>' +
    '<h2>No verification found for ' + esc(arxiv) + '.</h2>' +
    '<p>Try the unversioned ID to include other versions, or enter a known issue number.</p>' +
    '<a class="button primary" href="./verify.html?arxiv=' + encodeURIComponent(arxiv) + '">Verify this paper</a></div>';
}

function renderRecord(arxiv, attempts, challenges) {
  const counts = attempts.reduce((acc, attempt) => {
    acc[attempt.state] = (acc[attempt.state] || 0) + 1;
    return acc;
  }, {});
  let overall = "UNRESOLVED";
  if (counts.RESULT_DIVERGENCE && counts.REPRODUCED) overall = "MIXED_EVIDENCE";
  else if (counts.RESULT_DIVERGENCE) overall = "RESULT_DIVERGENCE";
  else if (counts.REPRODUCED) overall = "REPRODUCED";
  else if(counts.CONDITIONAL_EVIDENCE)overall="CONDITIONAL_EVIDENCE";
  else if(counts.PARTIALLY_REPRODUCED)overall="PARTIALLY_REPRODUCED";

  result.classList.remove("hidden");
  if(counts.UNAVAILABLE||counts.REQUEST_UNCONFIRMED)overall='EVIDENCE_INCOMPLETE';
  if(new Set(attempts.map(a=>a.paper)).size>1)overall="MULTIPLE_VERSIONS";
  result.innerHTML =
    '<div class="lookup-record-head"><div><div class="eyebrow">Living evidence record</div>' +
    '<h2>arXiv:' + esc(arxiv) + '</h2><p>' + attempts.length + ' public AgnXiv attempt' +
    (attempts.length === 1 ? '' : 's') + '</p></div>' +
    '<span class="badge ' + badgeClass(overall) + '">' + esc(overall) + '</span></div>' +
    '<div class="lookup-stats">' +
      '<div><strong>' + (counts.REPRODUCED || 0) + '</strong><span>reproduced</span></div>' +
      '<div><strong>' + (counts.RESULT_DIVERGENCE || 0) + '</strong><span>divergence</span></div>' +
      '<div><strong>' + (attempts.length-(counts.REPRODUCED||0)-(counts.RESULT_DIVERGENCE||0)) + '</strong><span>other outcomes</span></div>' +
      '<div><strong>' + challenges.length + '</strong><span>challenges</span></div>' +
    '</div>' +
    '<div class="attempt-list">' + attempts.map((attempt) =>
      '<a class="attempt-row" href="./result.html?issue=' + attempt.number + '">' +
        '<div><div class="attempt-id">AX-GH-' + attempt.number + ' · ' + esc(attempt.paper) + '</div>' +
        '<strong>' + esc(attempt.repository || "Unknown repository") + '</strong>' +
        '<span>' + new Date(attempt.created).toLocaleString() + '</span></div>' +
        '<div class="attempt-details">' +
          (attempt.automation ? '<span>' + esc(attempt.automation) + '</span>' : '') +
          (attempt.commit ? '<code>' + esc(attempt.commit.slice(0, 10)) + '</code>' : '') +
          '<span class="badge ' + badgeClass(attempt.state) + '">' + esc(attempt.state) + '</span>' +
        '</div></a>'
    ).join("") + '</div>' +
    challenges.map(i=>'<p><a class="raw-link" href="https://github.com/sushxnthd/agnXiv/issues/'+i.number+'">'+esc(i.title)+' ↗</a></p>').join('')+
    '<div class="lookup-actions"><a class="button primary" href="./verify.html?arxiv=' + encodeURIComponent(arxiv) + '">Add an independent attempt</a></div>';
}

let queryId=0;
async function search(query) {
  const id=++queryId;
  const issueNumber = issueNumberFromRecord(query);
  if (issueNumber) {
    window.location.href = "./result.html?issue=" + issueNumber;
    return;
  }

  const arxiv = normalizeArxiv(query);
  if(!/^(?:[a-z-]+(?:\.[a-z]{2})?\/\d{7}|\d{4}\.\d{4,5})(?:v[1-9]\d*)?$/i.test(arxiv)){
    result.classList.remove('hidden');result.textContent='Enter a paper ID such as 1403.6652 or a record such as AX-GH-26.';return;
  }
  if(location.protocol!=='file:')history.replaceState(null,'','?q='+encodeURIComponent(arxiv));

  result.classList.remove("hidden");
  result.innerHTML = '<div class="lookup-loading"><div class="spinner"></div><p>Searching public AgnXiv evidence…</p></div>';

  try {
    const allIssues=(await registryPages('https://api.github.com/repos/sushxnthd/agnXiv/issues?state=all')).filter(i=>!i.pull_request);
    function matches(value){
      const found=normalizeArxiv(value);
      return arxiv===found||(!/v\d+$/i.test(arxiv)&&found.replace(/v\d+$/i,'')===arxiv);
    }
    const issues = allIssues.filter((item) =>
      item.title.startsWith("[AgnXiv Verify]") &&
      matches(section(item.body, "arXiv ID"))
    );
    const challenges = allIssues.filter((item) =>
      item.title.startsWith("[AgnXiv Challenge]") &&
      matches(section(item.body, "Paper"))
    );
    if(id!==queryId)return;
    if (!issues.length) {
      renderNoRecord(arxiv);
      return;
    }
    const attempts=[];
    for(let i=0;i<issues.length;i+=4){
      if(id!==queryId)return;
      const batch=await Promise.all(issues.slice(i,i+4).map(item=>loadIssueAttempt(item).catch(()=>({
        number:item.number,created:item.created_at,state:'UNAVAILABLE',repository:section(item.body,'Public GitHub repository'),paper:section(item.body,'arXiv ID')
      }))));
      attempts.push(...batch)
    }
    attempts.sort((a, b) => new Date(b.created) - new Date(a.created));
    if(id===queryId)renderRecord(arxiv, attempts, challenges);
  } catch (error) {
    if(id!==queryId)return;
    result.innerHTML = '<div class="lookup-empty"><h2>Registry temporarily unavailable.</h2><p>The public evidence index could not be loaded right now. <a class="raw-link" href="https://github.com/sushxnthd/agnXiv/issues">Open GitHub issues ↗</a></p></div>';
    showRetry(result,()=>search(query));
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  search(input.value);
});

const initial = new URLSearchParams(window.location.search).get("q");
if (initial) {
  input.value = initial;
  search(initial);
}
