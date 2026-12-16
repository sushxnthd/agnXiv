const form = document.getElementById("verify-form");
const modeInput = document.getElementById("mode");
const arxivInput = document.getElementById("arxiv");
const repoInput = document.getElementById("repository");
const refInput = document.getElementById("git-ref");
const specInput = document.getElementById("spec-path");
const modal = document.getElementById("submit-modal");
const githubSubmit = document.getElementById("github-submit");

function normalizeArxiv(value) {
  return value.trim().replace(/^arxiv:\s*/i,'').replace(/^https?:\/\/(?:www\.)?arxiv\.org\/(abs|pdf)\//i,'').split(/[?#]/)[0].replace(/\/$/,'').replace(/\.pdf$/i,'').replace(/V(\d+)$/,'v$1');
}
function normalizeRepo(value){return githubRoot(value)}
function setMode(mode) {
  modeInput.value = mode;
  document.querySelector('#paper-check + span').textContent=mode==='auto'?'Paper identity':'Manifest path';
  document.querySelectorAll(".mode-option").forEach((button) => {
    button.setAttribute("aria-pressed",String(button.dataset.mode===mode));
    button.classList.toggle("active", button.dataset.mode === mode);
  });
  document.querySelectorAll(".auto-field").forEach((node) => node.classList.toggle("hidden", mode !== "auto"));
  document.querySelectorAll(".manifest-field").forEach((node) => node.classList.toggle("hidden", mode !== "manifest"));
  arxivInput.required = mode === "auto";
  specInput.required = mode === "manifest";
  updatePreflight();
}

function validRepo(value) {
  return /^[a-z\d][a-z\d-]{0,38}\/(?!\.{1,2}$)[a-z\d_.-]{1,100}$/i.test(normalizeRepo(value));
}

function validArxiv(value) {
  return /^(?:[a-z-]+(?:\.[a-z]{2})?\/\d{7}|\d{4}\.\d{4,5})v[1-9]\d*$/i.test(normalizeArxiv(value));
}

function setCheck(id, statusId, ok, waiting, goodText, badText) {
  const icon = document.getElementById(id);
  const status = document.getElementById(statusId);
  icon.className = "check " + (waiting ? "neutral" : ok ? "good" : "bad");
  icon.textContent = waiting ? "○" : ok ? "●" : "×";
  status.textContent = waiting ? "Waiting" : ok ? goodText : badText;
}

function updatePreflight() {
  document.getElementById("warn").textContent="";
  const mode = modeInput.value;
  const repo = repoInput.value.trim();
  const sha=refInput.value.trim();
  setCheck("commit-check","commit-status",/^[0-9a-f]{40}$/i.test(sha),!sha,"Full SHA","Use 40 hex digits");
  document.getElementById('remote-status').textContent='';
  const arxiv = arxivInput.value.trim();
  setCheck("repo-check", "repo-status", validRepo(repo), !repo, "Valid format", "Check repository");
  if (mode === "auto") {
    setCheck("paper-check", "paper-status", validArxiv(arxiv), !arxiv, "Valid format", "Check arXiv ID");
  } else {
    setCheck("paper-check", "paper-status", /^[a-zA-Z0-9._/-]+\.json$/.test(specInput.value.trim())&&!specInput.value.trim().split('/').some(s=>['.','..',''].includes(s)), !specInput.value.trim(), "Manifest set", "Check JSON path");
  }
}

function requestBody() {
  const mode = modeInput.value;
  const repo = normalizeRepo(repoInput.value);
  const arxiv = normalizeArxiv(arxivInput.value);
  const ref = refInput.value.trim() || "main";
  const spec = specInput.value.trim();
  const modeLabel = mode === "auto"
    ? "Auto-verify from arXiv + repository"
    : "Verify an agnxiv.json manifest";
  return [
    "### Mode", "", modeLabel, "",
    "### Public GitHub repository", "", repo, "",
    "### Git ref", "", ref, "",
    "### arXiv ID", "", mode === "auto" ? arxiv : "_No response_", "",
    "### Verification manifest path", "", mode === "manifest" ? spec : "_No response_", "",
    "### Acknowledgement", "",
    "- [x] I understand that a public repository manifest may execute code inside AgnXiv's isolated no-network verification sandbox.", ""
  ].join("\n");
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"
  })[char]);
}

function openPreparedRequest() {
  const mode = modeInput.value;
  const repo = normalizeRepo(repoInput.value);
  const arxiv = normalizeArxiv(arxivInput.value);
  const ref = refInput.value.trim() || "main";
  const spec = specInput.value.trim();

  const warning=document.getElementById('warn');
  if(!/^[a-f0-9]{40}$/i.test(ref)){refInput.focus();warning.textContent='Pin the source to a full 40-character Git commit.';return}
  if(mode==='auto'&&!validArxiv(arxiv)){arxivInput.focus();warning.textContent='Enter a versioned arXiv ID, such as 1403.6652v1.';return}
  if(mode==='manifest'&&(!/^[a-zA-Z0-9._/-]+\.json$/.test(spec)||spec.split('/').some(s=>['.','..',''].includes(s)))){specInput.focus();warning.textContent='Choose a relative JSON path inside the repository.';return}
  if (!validRepo(repo)) {
    repoInput.focus();
    updatePreflight();warning.textContent="Use a public GitHub owner/repository."; 
    return;
  }
  if (mode === "auto" && !validArxiv(arxiv)) {
    arxivInput.focus();
    updatePreflight();
    return;
  }
  if (mode === "manifest" && (!spec || spec.startsWith("/") || spec.split("/").includes(".."))) {
    specInput.focus();
    return;
  }

  const label = mode === "auto" ? (arxiv || "paper") : (spec || "manifest");
  const title = ("[AgnXiv Verify] " + repo + " · " + label).slice(0,230);
  const url = new URL("https://github.com/sushxnthd/agnXiv/issues/new");
  url.searchParams.set("title", title);
  url.searchParams.set("body", requestBody());
  githubSubmit.href = url.toString();

  const values = [
    ["Mode", mode === "auto" ? "AUTO_VERIFY" : "VERIFY_SPEC"],
    ["Repository", repo],
    ["Git ref", ref],
    [mode === "auto" ? "Paper" : "Manifest", mode === "auto" ? arxiv : spec]
  ];
  document.getElementById("request-summary").innerHTML = values.map((entry) =>
    "<div><span>" + entry[0] + "</span><b>" + escapeHtml(entry[1]) + "</b></div>"
  ).join("");

  modal.classList.remove("hidden");document.querySelector("main").inert=true;document.querySelector("header").inert=true;document.querySelector("footer").inert=true;document.getElementById("modal-cancel").focus();
}

document.querySelectorAll(".mode-option").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});
[arxivInput, repoInput, refInput, specInput].forEach((input) => input.addEventListener("input", updatePreflight));
form.addEventListener("submit", (event) => {
  event.preventDefault();
  openPreparedRequest();
});
document.getElementById("load-demo").addEventListener("click", () => {
  setMode("auto");
  arxivInput.value = "1403.6652v1";
  repoInput.value = "phanein/deepwalk";
  refInput.value = "6e6dff245e4692e9bea47e9017c1034e51afbf29";
  updatePreflight();
  window.scrollTo({ top: 0, behavior: "smooth" });
});
function dismiss(){modal.classList.add("hidden");document.querySelectorAll("main,header,footer").forEach(x=>x.inert=false);form.querySelector('[type=submit]').focus()}
for(const id of ["modal-close","modal-cancel"])document.getElementById(id).onclick=dismiss;
modal.addEventListener('click',e=>{if(e.target===modal)dismiss()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!modal.classList.contains('hidden'))dismiss()});
setMode("auto");
const initialArxiv = new URLSearchParams(window.location.search).get("arxiv");
if (initialArxiv) {
  arxivInput.value = normalizeArxiv(initialArxiv);
}
updatePreflight();

const resolved=document.getElementById('resolved');
const resolveButton=document.getElementById('resolve');
resolveButton.onclick=async()=>{
 const repo=normalizeRepo(repoInput.value),before=refInput.value;
 if(!validRepo(repo)){resolved.textContent='Enter a public GitHub repository first.';return}
 resolveButton.disabled=true;
 resolved.textContent='Looking up the default branch…';
 try{
  const response=await fetch('https://api.github.com/repos/'+repo+'/commits?per_page=1',{signal:AbortSignal.timeout(10000)});
  if(!response.ok)throw Error();
  const sha=(await response.json())[0]?.sha;
  if(!/^[0-9a-f]{40}$/.test(sha))throw Error();
  if(repo!==normalizeRepo(repoInput.value)||refInput.value!==before){resolved.textContent='';return}
  refInput.value=sha;
  resolved.textContent='Latest default branch commit. Confirm this revision matches the paper.';
  updatePreflight();
 }catch{resolved.textContent='Could not fetch this revision. Paste a public commit SHA manually.'}
 finally{resolveButton.disabled=false}
};
repoInput.addEventListener('input',()=>{if(resolved.textContent.startsWith('Latest default'))refInput.value='';resolved.textContent=''});
refInput.addEventListener('input',()=>resolved.textContent='');
document.getElementById('load-demo').addEventListener('click',()=>resolved.textContent='');
if(new URLSearchParams(location.search).get('case')==='battery'){
 arxivInput.value='2604.15702v2';
 repoInput.value='synthiumjp/metacognitive-monitoring-battery';
 refInput.value='2f83d0fa506e7af2b72ca191b65ce42e07c9e185';
 updatePreflight();
}

const checkSource=document.getElementById('check-source');
const remoteStatus=document.getElementById('remote-status');
checkSource.onclick=async()=>{
 const repo=normalizeRepo(repoInput.value),sha=refInput.value.trim().toLowerCase(),spec=specInput.value.trim(),mode=modeInput.value;
 const current=()=>repo===normalizeRepo(repoInput.value)&&sha===refInput.value.trim().toLowerCase()&&spec===specInput.value.trim()&&mode===modeInput.value;
 if(!validRepo(repo)||!/^[a-f0-9]{40}$/.test(sha)){remoteStatus.textContent='Enter the public repository and full commit SHA first.';return}
 if(mode==='manifest'&&(!/^[a-zA-Z0-9._/-]+\.json$/.test(spec)||spec.split('/').some(s=>['.','..',''].includes(s)))){remoteStatus.textContent='Enter a repository-relative JSON path.';return}
 checkSource.disabled=true;remoteStatus.textContent='Checking GitHub…';
 const get=async path=>{
   const response=await fetch('https://api.github.com/repos/'+repo+path,{signal:AbortSignal.timeout(12000)});
   if(!response.ok)throw Error(response.status===404?'The repository, commit or file is not publicly accessible.':'GitHub is unavailable or rate limited. Try again later.');
   return response.json();
 };
 try{
   const commit=await get('/commits/'+sha);
   if(commit.sha!==sha)throw Error('GitHub returned a different revision.');
   if(mode==='manifest'){
    const file=await get('/contents/'+spec+'?ref='+sha);
    if(file.type!=='file'||file.encoding!=='base64')throw Error('The manifest cannot be read as a regular file.');
    try{const json=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(file.content),ch=>ch.charCodeAt(0))));
      if(!json||typeof json!=='object'||Array.isArray(json))throw Error()}
    catch{throw Error('The manifest must contain a valid JSON object.')}
   }
   if(current())remoteStatus.textContent='Public revision confirmed · '+sha.slice(0,10)+(mode==='manifest'?' · JSON readable':'')+'. The worker checks execution requirements.';
 }catch(e){if(current())remoteStatus.textContent=e.name==='TimeoutError'?'The check timed out. Try again.':e.message}
 finally{checkSource.disabled=false}
};
repoInput.addEventListener('change',()=>{
 const url=repoInput.value.trim().match(/^https:\/\/github\.com\/([^/]+\/[^/]+)\/(?:commit|tree)\/([0-9a-f]{40})\/?$/i);
 if(url&&validRepo(url[1])){repoInput.value=url[1];refInput.value=url[2];updatePreflight()}
});
