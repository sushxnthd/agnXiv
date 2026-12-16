// From the repository root, with Playwright and Chrome installed, run node tests/site-smoke.cjs.
// The HTTP fixtures use public record 26 and a synthetic conditional result. No issues are posted.
const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert');
const issue={"id":5908730718,"url":"https://github.com/sushxnthd/agnXiv/issues/26","title":"[AgnXiv Verify] DeepWalk zero-manifest test","issue_number":26,"body":"### Mode\n\nAuto-plan from arXiv + repository\n\n### Public GitHub repository\n\nphanein/deepwalk\n\n### Git ref\n\n6e6dff245e4692e9bea47e9017c1034e51afbf29\n\n### arXiv ID\n\n1403.6652\n\n### Verification manifest path\n\n_No response_\n\n### Acknowledgement\n\n- [x] I understand that a public repository manifest may execute code inside AgnXiv's isolated no-network verification sandbox.\n","state":"open","user":{"login":"sushxnthd","name":"sushxnthd","email":null,"avatar_url":"https://avatars.githubusercontent.com/u/108146522?v=4","id":108146522},"assignees":null,"labels":null,"milestone":null,"state_reason":null,"comments":1,"created_at":"2026-10-18T10:50:23Z","updated_at":"2026-10-18T10:50:50Z","closed_at":null,"display_url":"https://github.com/sushxnthd/agnXiv/issues/26","display_title":"[AgnXiv Verify] DeepWalk zero-manifest test","number":26,"html_url":"https://github.com/sushxnthd/agnXiv/issues/26","comments_url":"https://api.github.com/repos/sushxnthd/agnXiv/issues/26/comments"},bot={"url":"https://github.com/sushxnthd/agnXiv/issues/26#issuecomment-6248948589","body":"## AgnXiv result\n\n**Status:** `needs_review`\n**Repository:** `phanein/deepwalk`\n**Git ref:** `6e6dff245e4692e9bea47e9017c1034e51afbf29`\n**Pinned commit:** `6e6dff245e4692e9bea47e9017c1034e51afbf29`\n**Automation:** 88.9% (8/9 stages)\n\n### Why AgnXiv stopped\n- The repository documents historical dependency/version sensitivity; exact reproduction requires environment archaeology.\n\nAgnXiv abstained from automatic certification where evidence or execution semantics remained ambiguous.\n\n[View execution record](https://github.com/sushxnthd/agnXiv/actions/runs/39120834449)","user":{"login":"github-actions[bot]","name":"github-actions[bot]","email":null,"avatar_url":"https://avatars.githubusercontent.com/in/15368?v=4","id":41898282,"type":"Bot"},"id":6248948589,"pull_request_review_id":null,"in_reply_to_id":null,"created_at":"2026-10-18T10:50:49Z","updated_at":"2026-10-18T10:50:49Z","review":null,"side":null,"line":null,"start_line":null,"path":null,"body_html":"<h2 dir=\"auto\">AgnXiv result</h2>\n<p dir=\"auto\"><strong>Status:</strong> <code class=\"notranslate\">needs_review</code><br>\n<strong>Repository:</strong> <code class=\"notranslate\">phanein/deepwalk</code><br>\n<strong>Git ref:</strong> <code class=\"notranslate\">6e6dff245e4692e9bea47e9017c1034e51afbf29</code><br>\n<strong>Pinned commit:</strong> <code class=\"notranslate\">6e6dff245e4692e9bea47e9017c1034e51afbf29</code><br>\n<strong>Automation:</strong> 88.9% (8/9 stages)</p>\n<h3 dir=\"auto\">Why AgnXiv stopped</h3>\n<ul dir=\"auto\">\n<li>The repository documents historical dependency/version sensitivity; exact reproduction requires environment archaeology.</li>\n</ul>\n<p dir=\"auto\">AgnXiv abstained from automatic certification where evidence or execution semantics remained ambiguous.</p>\n<p dir=\"auto\"><a href=\"https://github.com/sushxnthd/agnXiv/actions/runs/39120834449\">View execution record</a></p>"};
const fake={body:'## AgnXiv result\n**Claim:** FORGED\n**Verdict:** VERIFIED',user:{login:'other',type:'User'}};
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-gpu']});
 try{
 const page=await b.newPage({viewport:{width:1440,height:900}}),errors=[];
 page.setDefaultTimeout(7500);
 page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
 await page.route('**/*',r=>{
 let u=new URL(r.request().url());
 if(u.hostname==='test.local'){
 let filename='site/'+(u.pathname.slice(1)||'index.html');
 if(!fs.existsSync(filename))throw Error(filename);
 return r.fulfill({path:filename})}
 if(u.hostname==='api.github.com'){
 if(u.pathname.includes('/commits/'))return r.fulfill({json:{sha:u.pathname.split('/').pop()}});
 if(u.pathname.endsWith('/28')||u.pathname.endsWith('/29'))return r.fulfill({json:{...issue,number:Number(u.pathname.split('/').pop()),body:issue.body+(u.pathname.endsWith('/29')?'changed':'')}});
 if(/\/(28|29)\/comments$/.test(u.pathname)){
 const hash=require('node:crypto').createHash('sha256').update(issue.body).digest('hex');
 return r.fulfill({json:[{...bot,body:'## AgnXiv result\n**Status:** succeeded\n**Request SHA-256:** '+hash+'\n**Raw numeric verdict:** **VERIFIED**\n**Evidence grade:** **STRONG**'}]})}
 const v2={...issue,number:27,body:issue.body.replace('1403.6652','1403.6652v2'),comments_url:issue.comments_url.replace('26','27')};
 return r.fulfill({json:u.pathname.endsWith('/commits')?[{sha:'a'.repeat(40)}]:u.pathname.endsWith('/issues')?[issue,v2]:u.pathname.endsWith('/27/comments')?[{...bot,body:'## AgnXiv result\n**Raw numeric verdict:** **VERIFIED**\n**Evidence grade:** **CONDITIONAL**'}]:u.pathname.endsWith('/comments')?[bot,fake]:u.pathname.endsWith('/27')?v2:issue})}
 return r.abort()
 });
 const go=async p=>{await page.goto('https://test.local/'+p);await page.waitForTimeout(90)};
 const click=s=>page.click(s),fill=(s,v)=>page.fill(s,v),txt=s=>page.innerText(s);
 for(const width of [1440,390,320]){
 await page.setViewportSize({width,height:900});
 for(const p of ['','verify.html','lookup.html?q=1403.6652','result.html?issue=26','challenge.html?issue=26','research.html','docs.html']){
 await go(p);
 const gap=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
 if(gap)errors.push([p,width,gap]);
 if(width<=390){
   const rect=await page.locator('.menu').boundingBox();
   assert(rect&&width-rect.x-rect.width>=15,'Keep the mobile menu inside the page gutter');
 }
 if(!p&&width!==320)await page.screenshot({path:width+'.png'});
 if(!p){
 assert((await txt('#delta')).includes('Outside'));
 await fill('#x1','0.51');assert((await txt('#delta')).includes('Within'));
 await page.locator('#jobs').scrollIntoViewIfNeeded();await page.waitForSelector('.run-row');
 assert((await txt('#jobs')).includes('CONDITIONAL_EVIDENCE'));
 }
 if(p.startsWith('result'))assert((await txt('body')).includes('EVIDENCE_INCOMPLETE'));
 if(p.startsWith('lookup'))assert.equal(await page.locator('.attempt-row').count(),2);
 if(p.startsWith('challenge'))assert(!(await txt('body')).includes('FORGED'));
 }
 }
 await go('result.html?issue=28');assert((await txt('body')).includes('REPRODUCED'));
 await go('result.html?issue=29');assert((await txt('body')).includes('REQUEST_UNCONFIRMED'));assert(!(await txt('body')).includes('REPRODUCED'));
 await go('challenge.html?issue=29');assert(await page.isDisabled('button[type=submit]'));
 await go('lookup.html?q='+encodeURIComponent('https://github.com/sushxnthd/agnXiv/issues/26'));await page.waitForSelector('.record-note');
 await go('?compare=1,1.01,1#validation');assert((await txt('#delta')).includes('Within'));
 await click('[data-sample="1"]');assert.equal(await page.inputValue('#x0'),'0.68');assert((await txt('#delta')).includes('Outside'));
 await fill('#x2','-1');assert(await page.isDisabled('#receipt'));await click('#reset-calc');
 await page.keyboard.press('/');await page.waitForSelector('dialog[open]');await page.keyboard.press('Escape');
 await go('verify.html');await click('#load-demo');await click('#check-source');await page.waitForFunction(()=>document.querySelector('#remote-status').textContent.includes('confirmed'));await click('#resolve');await page.waitForFunction(()=>document.querySelector('#git-ref').value==='a'.repeat(40));
 await click('[type=submit]');assert(decodeURIComponent(await page.getAttribute('#github-submit','href')).includes('1403.6652v1'));
 await page.keyboard.press('Escape');await click('[data-mode=manifest]');await fill('#spec-path','../file.json');await click('[type=submit]');assert(await txt('#warn'));
 await fill('#spec-path','agnxiv.json');await click('[type=submit]');await page.waitForSelector('#github-submit');
 await go('verify.html?case=battery');await click('[type=submit]');await page.waitForSelector('#github-submit');
 await go('lookup.html?q=1403.6652v2');assert.equal(await page.locator('.attempt-row').count(),1);
 await go('result.html?issue=27');
 assert((await txt('body')).includes('CONDITIONAL_EVIDENCE'));
 const download=page.waitForEvent('download');await click('button.ghost');
 assert.equal((await download).suggestedFilename(),'AX-GH-27.json');
 await go('challenge.html?issue=26');
 for(let [id,val] of Object.entries({repository:'org/repo',ref:'main',observed:'0.504',rationale:'Test'}))await fill('#challenge-'+id,val);
 await click('[type=submit]');await page.waitForSelector('#challenge-submit');await page.keyboard.press('Escape');
 await go('verify.html');
 await click('.menu');await page.waitForSelector('nav.open');
 await page.keyboard.press('Escape');
 await go('result.html?issue=999');assert((await txt('body')).includes('unavailable'));await go('lookup.html?q=invalid');assert((await txt('#lookup-result')).includes('Enter a paper ID'));
 await page.route('https://api.github.com/**',r=>r.fulfill({status:403,json:{}}));
 await go('lookup.html?q=1403.6652');assert((await txt('#lookup-result')).includes('unavailable'));
 assert.deepEqual(errors,[]);console.log('Passed');
 }finally{await b.close()}
})()
