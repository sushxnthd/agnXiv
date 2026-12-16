"""Exercise the shipped browser rules using Node without external services."""

import shutil
import subprocess
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parents[1] / "site"


@pytest.mark.skipif(not shutil.which("node"), reason="browser logic requires Node")
def test_verifier_pins_versions_and_recognizes_worker_records():
    script = r"""
const fs = require("node:fs"), assert = require("node:assert/strict");
const get = f => fs.readFileSync(f, "utf8");
const source = get("verify.js");
const validate = Function(source.slice(source.indexOf("function normalizeArxiv"), source.indexOf("function setCheck")) + ";return validArxiv")();
assert(validate("https://arxiv.org/abs/1403.6652v1"));
assert(!validate("1403.6652"));
assert(!validate("1403.6652v0"));
const common = get("common.js");
const workerResult = Function(common.slice(common.indexOf("function workerResult")) + ";return workerResult")();
const user = {login:"github-actions[bot]", type:"Bot"};
const valid = {user, body:"## AgnXiv result\n\n**Status:** completed"};
const newer = {...valid, body:"## AgnXiv result\r\n**Status:** needs_review"};
const invalid = [
    {...valid, user:{...user, type:"User"}},
    {...valid, user:{...user, login:"unrelated[bot]"}},
    {...valid, body:"Quoted report\n## AgnXiv result"},
    {...valid, body:"## AgnXiv result spoof"},
    {body:valid.body}, {}, {user},
];
assert.equal(workerResult([]), undefined);
assert.equal(workerResult(invalid), undefined);
assert.equal(workerResult([valid, ...invalid]), valid);
assert.equal(workerResult([valid, newer, ...invalid]), newer);
for (const name of ["result", "lookup", "app", "challenge"]) {
    const html = get((name === "app" ? "index" : name) + ".html");
    assert(html.includes('src="./common.js"'));
    assert(html.indexOf("common.js") < html.indexOf(name + ".js"));
    assert(get(name + ".js").includes("workerResult("));
}
"""
    subprocess.run(["node", "-e", script], cwd=SITE, check=True, timeout=15)
