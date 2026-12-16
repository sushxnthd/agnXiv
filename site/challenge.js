const params = new URLSearchParams(window.location.search);
const targetIssue = Number(params.get("issue"));
const form = document.getElementById("challenge-form");
const modal = document.getElementById("challenge-modal");
let target = null;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[char]);
}

function extract(text, label) {
  const safe = label.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(text || "").match(
    new RegExp("\\*\\*" + safe + ":\\*\\*\\s*([^\\n]+)", "i")
  );
  return match ? match[1].replace(/[`*]/g, "").trim() : "";
}

function section(text, heading) {
  const safe = heading.replace(/[-/\\^$*+?.()|[\]{}]/g, "\\$&");
  const match = String(text || "").match(
    new RegExp("^###\\s+" + safe + "\\s*$\\n+([^#]+?)(?=^###\\s+|$)", "im")
  );
  return match ? match[1].trim().replace(/^_No response_$/i, "") : "";
}

async function loadTarget() {
  const box = document.getElementById("challenge-target");
  if (!Number.isInteger(targetIssue) || targetIssue <= 0) {
    box.innerHTML = '<strong>No target attempt selected.</strong><span>Open a verification record and choose Challenge this attempt.</span>';
    form.querySelector('button[type="submit"]').disabled = true;
    return;
  }

  try {
    const issueUrl = "https://api.github.com/repos/sushxnthd/agnXiv/issues/" + targetIssue;
    const [response,comments]=await Promise.all([fetch(issueUrl,{signal:AbortSignal.timeout(12000)}),registryPages(issueUrl+'/comments')]);
    const issue=await response.json();
    if(!response.ok||issue.number!==targetIssue||issue.pull_request||!issue.title?.startsWith('[AgnXiv Verify]'))throw Error('Invalid request');
    const resultComment=workerResult(comments);
    if(['Mismatch','Unavailable'].includes(await requestBinding(issue,resultComment)))throw Error('Request changed');
    form.querySelector('button[type="submit"]').disabled=false;
    const raw = resultComment ? resultComment.body : "";
    target = {
      issue: targetIssue,
      attemptId: "AX-GH-" + targetIssue,
      paper: section(issue.body, "arXiv ID"),
      claim: extract(raw, "Claim"),
      repository: extract(raw, "Repository") || section(issue.body, "Public GitHub repository"),
      expected: extract(raw, "Expected")
    };
    box.innerHTML =
      '<div><div class="eyebrow">Target attempt</div><strong>' + esc(target.attemptId) + '</strong>' +
      '<p>' + esc(target.paper ? "arXiv:" + target.paper : target.repository) + '</p>' +
      (target.claim ? '<p class="challenge-claim">' + esc(target.claim) + '</p>' : '') + '</div>' +
      '<a href="./result.html?issue=' + targetIssue + '">Open record →</a>';
  } catch (error) {
    box.innerHTML = '<strong>Target attempt unavailable.</strong><span>The public record could not be confirmed.</span>';
    showRetry(box,loadTarget);
    form.querySelector('button[type="submit"]').disabled = true;
  }
}

function normalizeRepo(value){return githubRoot(value)}
function validRepo(value){return publicRepo(value)}
function buildBody() {
  const repository = normalizeRepo(document.getElementById("challenge-repository").value);
  const ref = document.getElementById("challenge-ref").value.trim();
  const observed = document.getElementById("challenge-observed").value.trim();
  const evidenceUrl = document.getElementById("challenge-evidence-url").value.trim();
  const rationale = document.getElementById("challenge-rationale").value.trim();

  return [
    "### Target AgnXiv attempt", "", target.attemptId, "",
    "### Paper", "", target.paper || "_No response_", "",
    "### Target claim", "", target.claim || "_See target attempt_", "",
    "### Target reported result", "", target.expected || "_See target attempt_", "",
    "### Challenger evidence repository", "", repository, "",
    "### Challenger Git ref", "", ref, "",
    "### Challenger observed result", "", observed, "",
    "### Evidence URL", "", evidenceUrl || "_No response_", "",
    "### What diverged?", "", rationale, "",
    "### Acknowledgement", "",
    "- [x] This challenge reports an evidence-specific divergence and does not allege misconduct or universal falsity.", ""
  ].join("\n");
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!target){document.getElementById('challenge-warning').textContent='Wait for the original attempt to load.';return}
  const repository = normalizeRepo(document.getElementById("challenge-repository").value);
  const ref = document.getElementById("challenge-ref").value.trim();
  const observed = document.getElementById("challenge-observed").value.trim();
  const rationale = document.getElementById("challenge-rationale").value.trim();
  if(!validRepo(repository)||!/^(?!-)[A-Za-z0-9._/-]{1,200}$/.test(ref)||/\.\.|\/\/|\/$|\.lock$|\.$/.test(ref)||!observed||!rationale||/^###\s/m.test(rationale)){
    document.getElementById('challenge-warning').textContent='Check the owner/repository, revision, observed value and explanation.';return;
  }
  document.getElementById('challenge-warning').textContent='';

  const url = new URL("https://github.com/sushxnthd/agnXiv/issues/new");
  url.searchParams.set("title", "[AgnXiv Challenge] " + target.attemptId);
  url.searchParams.set("body", buildBody());
  if(url.href.length>7600){document.getElementById('challenge-warning').textContent='Shorten the description or link to a public log so the request fits in a GitHub URL.';return}
  document.getElementById("challenge-submit").href = url.toString();

  document.getElementById("challenge-summary").innerHTML =
    '<div><span>Target</span><b>' + esc(target.attemptId) + '</b></div>' +
    '<div><span>Paper</span><b>' + esc(target.paper || "See target") + '</b></div>' +
    '<div><span>Evidence</span><b>' + esc(repository + "@" + ref) + '</b></div>' +
    '<div><span>Observed</span><b>' + esc(observed) + '</b></div>';
  modal.classList.remove("hidden");
  document.querySelectorAll('header,main,footer').forEach(el=>el.inert=true);
  document.getElementById('challenge-cancel').focus();
});

["challenge-modal-close","challenge-cancel"].forEach((id) => {
  document.getElementById(id).addEventListener("click", () => closeChallenge());
});
modal.addEventListener("click", (event) => {
  if (event.target === modal) closeChallenge();
});

loadTarget();

function closeChallenge(){
 modal.classList.add('hidden');
 document.querySelectorAll('header,main,footer').forEach(el=>el.inert=false);
 form.querySelector('[type=submit]').focus();
}
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!modal.classList.contains('hidden'))closeChallenge()});
