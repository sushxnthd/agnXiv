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
for (const name of ["result.js", "lookup.js", "app.js"]) {
    const code = get(name);
    assert(code.includes('user?.login === "github-actions[bot]"'));
    assert(code.includes('user?.type === "Bot"'));
}
"""
    subprocess.run(["node", "-e", script], cwd=SITE, check=True, timeout=15)
