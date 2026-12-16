import json
from hashlib import sha256

import pytest

from agnxiv.github_issue import request_digest, run_issue


def test_request_digest_preserves_content():
    body = "Line one\nβ ± 2\n"
    assert request_digest(body) == sha256(body.encode()).hexdigest()
    assert request_digest(body.replace("\n", "\r\n")) == request_digest(body)
    assert request_digest(body + " ") != request_digest(body)


@pytest.mark.parametrize(
    ("ref", "paper", "expected"),
    [
        ("main", "1403.6652v1", "40-character"),
        ("a" * 40, "1403.6652", "versioned"),
        ("a" * 40, "1403.6652v1", None),
    ],
)
def test_issue_receipt(tmp_path, monkeypatch, ref, paper, expected):
    calls = []

    def runner(**kwargs):
        calls.append(kwargs)
        return "needs_review", {"kind": "auto_plan", "plan": {"stages": []}}

    monkeypatch.setattr("agnxiv.github_issue.execute_job", runner)
    event = tmp_path / "event.json"
    body = (
        "### Mode\n\nAuto-verify from arXiv + repository\n\n"
        "### Public GitHub repository\n\nowner/project\n\n"
        f"### Git ref\n\n{ref}\n\n### arXiv ID\n\n{paper}\n"
    )
    event.write_text(json.dumps({"issue": {"number": 1, "body": body}}), encoding="utf-8")
    result = run_issue(event, tmp_path)
    assert result["request_sha256"] == request_digest(body)
    assert request_digest(body) in (tmp_path / "summary.md").read_text(encoding="utf-8")
    if expected:
        assert expected in result["error"]
        assert not calls
    else:
        assert result["status"] == "needs_review"
        assert calls[0]["arxiv_id"] == paper
