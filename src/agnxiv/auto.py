from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel, Field

from .claims import extract_claims_from_pdf, extract_quantitative_claims
from .environment import EnvironmentSpec, infer_python_environment
from .evidence import (
    EvidenceCandidate,
    build_repository_evidence_index,
    map_claim_to_index,
)
from .models import Claim, VerificationPolicy
from .planner import CommandCandidate, discover_commands
from .spec import ObservationLocator, RuntimeSpec, VerificationSpec


class AutomationStage(BaseModel):
    name: str
    complete: bool
    detail: str


class RankedClaim(BaseModel):
    claim: Claim
    score: float = Field(ge=0.0, le=1.0)
    evidence: list[EvidenceCandidate] = Field(default_factory=list)


class AutoPlan(BaseModel):
    schema_version: str = "agnxiv.auto/1"
    manuscript: str
    repository: str
    environment: EnvironmentSpec
    claims: list[RankedClaim]
    commands: list[CommandCandidate]
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    stages: list[AutomationStage]
    automation_score: float = Field(ge=0.0, le=1.0)
    safe_to_execute: bool
    draft_spec: VerificationSpec | None = None


_HISTORICAL_ENV_PATTERNS = (
    r"older version",
    r"specific version",
    r"version\s+[0-9]+(?:\.[0-9]+)+",
    r"exact(?:ly)? reproduce",
    r"reproduc(?:e|ibility).{0,80}(?:version|dependency|environment)",
)

_FILE_SUFFIXES = (
    ".mat",
    ".csv",
    ".tsv",
    ".json",
    ".jsonl",
    ".pkl",
    ".pickle",
    ".npy",
    ".npz",
    ".pt",
    ".pth",
    ".ckpt",
    ".h5",
    ".hdf5",
    ".embeddings",
    ".embedding",
    ".txt",
)

_OUTPUT_FLAGS = {
    "--output",
    "--out",
    "-o",
    "--output-path",
    "--output_path",
    "--output-file",
    "--output_file",
    "--outfile",
    "--save-path",
    "--save_path",
}

_INPUT_FLAGS = {
    "--input",
    "--emb",
    "--embedding",
    "--embeddings",
    "--network",
    "--data",
    "--dataset",
    "--labels",
    "--checkpoint",
    "--model",
    "--input-path",
    "--input_path",
    "--input-file",
    "--input_file",
}


def _read_manuscript(path: Path) -> list[Claim]:
    if path.suffix.lower() == ".pdf":
        return extract_claims_from_pdf(path)
    return extract_quantitative_claims(
        path.read_text(encoding="utf-8", errors="ignore"),
        manuscript=path.name,
    )


def _read_readme(root: Path) -> str:
    for name in ("README.md", "README.rst", "README.txt"):
        path = root / name
        if path.is_file() and not path.is_symlink():
            return path.read_text(encoding="utf-8", errors="ignore")
    return ""


def score_claim_centrality(
    claim: Claim,
    *,
    evidence_score: float | None = None,
    document_position: float | None = None,
) -> float:
    """Score whether a quantitative claim is scientifically central.

    This is a discovery score only. It may choose which claim to investigate,
    but it never contributes evidence to the final verification verdict.
    """
    score = 0.10

    if claim.reported_value is not None:
        score += 0.15
    if claim.metric:
        score += 0.25
    if claim.unit == "fraction":
        score += 0.15
    elif claim.unit:
        score += 0.05
    if claim.reported_uncertainty is not None:
        score += 0.05

    if document_position is not None:
        position = min(max(document_position, 0.0), 1.0)
        # Scientific abstracts/results tend to state headline findings near the
        # beginning or conclusion. This is a discovery prior only; it never
        # contributes to a verifier verdict.
        if position <= 0.15:
            score += 0.12
        elif position <= 0.30:
            score += 0.05
        elif position >= 0.80:
            score += 0.10
        elif position >= 0.65:
            score += 0.04
        else:
            score -= 0.02

    page = claim.source.page
    if page is not None:
        score += 0.05
        if page == 1:
            score += 0.18
        elif page == 2:
            score += 0.07

    lower = claim.text.lower()
    contribution_signals = (
        "achiev",
        "outperform",
        "improv",
        "reduc",
        "increase",
        "decrease",
        "significant",
        "result",
        "score",
        "accelerat",
        "saving",
        "save",
        "fewer",
    )
    if any(token in lower for token in contribution_signals):
        score += 0.10

    # Abstract/introduction result statements are a better prior for scientific
    # centrality than later incidental measurements. This bonus is deliberately
    # lexical and page-bounded; it cannot award a verifier verdict.
    if page in {1, 2} and any(
        phrase in lower
        for phrase in (
            "compared with",
            "compared to",
            "can reduce",
            "while saving",
            "accelerat",
            "outperform",
            "experiments demonstrate",
            "experiments show",
            "results show",
            "results demonstrate",
            "we demonstrate",
            "we show",
            "we find",
            "we observe",
        )
    ):
        score += 0.12

    if evidence_score is not None:
        score += min(0.20, 0.08 + evidence_score * 0.12)

    numeric_tokens = re.findall(
        r"(?<![A-Za-z0-9_.])[-+]?\\d+(?:,\\d{3})*(?:\\.\\d+)?"
        r"(?:[eE][-+]?\\d+)?%?",
        claim.text,
    )
    word_tokens = re.findall(r"[A-Za-z]{2,}", claim.text)

    if len(numeric_tokens) >= 6 and len(numeric_tokens) >= max(4, len(word_tokens) // 2):
        score -= 0.22
    elif len(numeric_tokens) >= 4:
        score -= 0.08

    if any(
        phrase in lower
        for phrase in (
            "for reference",
            "included for reference",
            "common practice",
            "we follow",
            "baseline result",
        )
    ):
        score -= 0.14

    if any(
        phrase in lower
        for phrase in (
            "learning rate",
            "batch size",
            "batch-size",
            "epochs",
            "epoch",
            "random seed",
            "hidden size",
            "hidden dimension",
            "embedding dimension",
            "number of layers",
            "we set",
            "we use a",
            "we use an",
            "we train for",
        )
    ):
        score -= 0.16

    if any(
        phrase in lower
        for phrase in (
            "our model",
            "our method",
            "our approach",
            "our proposed",
            "we achieve",
            "we obtain",
            "we outperform",
            "proposed method",
        )
    ):
        score += 0.12

    if "state-of-the-art" in lower or "sota" in lower:
        score += 0.06

    if len(claim.text) > 420:
        score -= 0.06

    return min(max(score, 0.0), 1.0)


def _rank_claim(
    claim: Claim,
    evidence: list[EvidenceCandidate],
    *,
    document_position: float | None = None,
) -> float:
    evidence_score = evidence[0].score if evidence else None
    return score_claim_centrality(
        claim,
        evidence_score=evidence_score,
        document_position=document_position,
    )


def rank_claim_indices_with_statement_diversity(
    claims: list[Claim],
    scores: list[float],
) -> list[int]:
    """Rank claim statements first, then additional numbers from each statement.

    A scientific sentence can contain several quantitative values. Treating
    every value as a separate centrality candidate lets one sentence occupy
    several top ranks and suppress unrelated headline findings. The verifier
    still retains every numeric claim; this function only diversifies discovery
    order by normalized statement text.
    """
    if len(claims) != len(scores):
        raise ValueError("claims and scores must have the same length")

    ordered = sorted(
        range(len(claims)),
        key=lambda index: (-scores[index], index),
    )
    seen: set[tuple[int | None, str]] = set()
    representatives: list[int] = []
    deferred: list[int] = []

    for index in ordered:
        claim = claims[index]
        key = (
            claim.source.page,
            " ".join(claim.text.lower().split()),
        )
        if key in seen:
            deferred.append(index)
        else:
            seen.add(key)
            representatives.append(index)

    return representatives + deferred


def _historical_environment_warnings(readme: str) -> list[str]:
    warnings: list[str] = []
    lower = readme.lower()

    for pattern in _HISTORICAL_ENV_PATTERNS:
        match = re.search(pattern, lower, flags=re.DOTALL)
        if not match:
            continue

        start = max(0, match.start() - 120)
        end = min(len(readme), match.end() + 180)
        excerpt = " ".join(readme[start:end].split())
        if excerpt and excerpt not in warnings:
            warnings.append(excerpt)

    return warnings[:4]


def _option_paths(
    command: CommandCandidate,
    flags: set[str],
) -> set[str]:
    """Extract explicit CLI file inputs/outputs, including --flag=path syntax.

    Only recognized flags and relative file-like values count as dataflow.
    Do not infer a dependency from arbitrary positional arguments, or from
    absolute/traversing paths outside the evidence workspace.
    """
    values: set[str] = set()
    tokens = command.command

    for index, token in enumerate(tokens):
        flag, separator, inline_value = token.partition("=")
        if flag not in flags:
            continue
        if separator:
            value = inline_value
        elif index + 1 < len(tokens):
            value = tokens[index + 1]
        else:
            continue

        value = value.strip("'").strip('"')
        if not value.lower().endswith(_FILE_SUFFIXES):
            continue

        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            continue
        normalized = path.as_posix().removeprefix("./")
        if normalized:
            values.add(normalized)

    return values

def _command_role(candidate: CommandCandidate) -> str:
    joined = " ".join(candidate.command).lower()
    script = Path(candidate.command[1]).name.lower() if len(candidate.command) > 1 else joined
    if any(token in script for token in ("reproduce", "reproduction", "evaluate", "eval", "score", "scoring", "test", "benchmark")):
        return "evaluation"
    if any(token in script for token in ("train", "training", "fit", "tune")):
        return "training"
    if any(token in script for token in ("process", "preprocess", "prepare", "convert", "split")):
        return "preparation"
    return "other"


def _workflow_commands(
    commands: list[CommandCandidate],
    repository: Path,
) -> tuple[list[CommandCandidate], list[str], bool, list[str]]:
    """Select a documented workflow and conservatively order explicit dataflow.

    Multiple producers for one required artifact are *not* silently resolved
    by command-list order. They remain an execution blocker.
    """
    high_confidence = [candidate for candidate in commands if candidate.score >= 0.84]
    if not high_confidence:
        return [], [], False, []

    produced_by: dict[str, set[int]] = {}
    inputs_by_index: dict[int, set[str]] = {}

    for index, candidate in enumerate(high_confidence):
        for output in _option_paths(candidate, _OUTPUT_FLAGS):
            produced_by.setdefault(output, set()).add(index)
        inputs_by_index[index] = _option_paths(candidate, _INPUT_FLAGS)

    dependencies: dict[int, set[int]] = {
        index: set() for index in range(len(high_confidence))
    }
    missing_by_index: dict[int, set[str]] = {
        index: set() for index in range(len(high_confidence))
    }
    ambiguous_by_index: dict[int, set[str]] = {
        index: set() for index in range(len(high_confidence))
    }

    for index, inputs in inputs_by_index.items():
        for value in inputs:
            producers = produced_by.get(value, set()) - {index}
            if len(producers) == 1:
                dependencies[index].update(producers)
            elif len(producers) > 1:
                ambiguous_by_index[index].add(value)
                dependencies[index].update(producers)
            elif not (repository / value).is_file():
                missing_by_index[index].add(value)

    evaluation_indices = [
        index
        for index, candidate in enumerate(high_confidence)
        if _command_role(candidate) == "evaluation"
    ]

    if len(evaluation_indices) == 1:
        needed = set(evaluation_indices)
        frontier = list(evaluation_indices)
        while frontier:
            child = frontier.pop()
            for parent in dependencies[child]:
                if parent not in needed:
                    needed.add(parent)
                    frontier.append(parent)
        selected_indices = needed
        target_is_unambiguous = True
    elif len(evaluation_indices) > 1:
        # Do not choose among distinct paper metrics, datasets, or seeds
        # using the paper's reported answer.
        selected_indices = set(evaluation_indices)
        target_is_unambiguous = False
    else:
        selected_indices = set(range(len(high_confidence)))
        target_is_unambiguous = len(selected_indices) == 1

    ordered_indices = sorted(selected_indices)
    selected = [high_confidence[index] for index in ordered_indices]
    remap = {old: new for new, old in enumerate(ordered_indices)}
    selected_dependencies: dict[int, set[int]] = {}
    for old_index in ordered_indices:
        selected_dependencies[remap[old_index]] = {
            remap[parent]
            for parent in dependencies[old_index]
            if parent in selected_indices
        }

    missing = sorted({
        value
        for old_index in selected_indices
        for value in missing_by_index[old_index]
    })
    ambiguous = sorted({
        value
        for old_index in selected_indices
        for value in ambiguous_by_index[old_index]
    })

    ordered: list[CommandCandidate] = []
    remaining = set(range(len(selected)))

    while remaining:
        ready = [
            index
            for index in sorted(remaining)
            if not (selected_dependencies[index] & remaining)
        ]
        if not ready:
            return selected, missing, False, ambiguous

        for index in ready:
            ordered.append(selected[index])
            remaining.remove(index)

    has_explicit_dependency = any(selected_dependencies.values())
    order_confident = (
        target_is_unambiguous
        and not ambiguous
        and (len(selected) == 1 or has_explicit_dependency)
    )
    return ordered, missing, order_confident, ambiguous

def _default_policy(claim: Claim) -> VerificationPolicy:
    if claim.unit == "fraction":
        return VerificationPolicy(kind="absolute", tolerance=0.01)
    return VerificationPolicy(kind="relative", tolerance=0.01)


def build_auto_plan(
    manuscript: str | Path,
    repository: str | Path,
) -> AutoPlan:
    """Build a conservative zero-manifest verification plan."""
    manuscript_path = Path(manuscript).resolve()
    repo = Path(repository).resolve()

    if not manuscript_path.is_file():
        raise ValueError(f"manuscript path is not a file: {manuscript_path}")
    if not repo.is_dir():
        raise ValueError(f"repository path is not a directory: {repo}")

    raw_claims = _read_manuscript(manuscript_path)
    commands = discover_commands(repo)
    readme = _read_readme(repo)
    workflow, missing_inputs, workflow_order_confident, ambiguous_inputs = (
        _workflow_commands(commands, repo)
    )
    environment = infer_python_environment(
        repo,
        scope_paths=[
            candidate.source
            for candidate in workflow
            if candidate.source
        ],
    )

    evidence_index = build_repository_evidence_index(repo)
    ranked: list[RankedClaim] = []
    bounded_claims = raw_claims[:120]
    denominator = max(1, len(bounded_claims) - 1)
    for index, claim in enumerate(bounded_claims):
        evidence = map_claim_to_index(claim, evidence_index, limit=5)
        ranked.append(
            RankedClaim(
                claim=claim,
                score=_rank_claim(
                    claim,
                    evidence,
                    document_position=index / denominator,
                ),
                evidence=evidence,
            )
        )
    order = rank_claim_indices_with_statement_diversity(
        [item.claim for item in ranked],
        [item.score for item in ranked],
    )
    ranked = [ranked[index] for index in order]

    blockers: list[str] = []
    warnings = _historical_environment_warnings(readme)
    if evidence_index.truncated:
        warnings.append(
            "Repository evidence indexing reached its safety budget; lower-priority "
            "files were not scanned."
        )

    if not raw_claims:
        blockers.append(
            "No material quantitative claims were extracted from the manuscript."
        )
    if not commands:
        blockers.append(
            "No reproducibility/evaluation command could be discovered."
        )
    if environment.confidence < 0.55:
        blockers.append(
            "The software environment could not be inferred with adequate confidence."
        )
    elif environment.dependency_source == "import_scan":
        blockers.append(
            "Dependencies were inferred from source imports, but package versions "
            "and historical fidelity remain unresolved."
        )

    if environment.scope_resolution == "ambiguous":
        blockers.append(
            "Multiple workflow-scoped dependency manifests were discovered; "
            "the runtime cannot be selected safely."
        )
    elif (
        environment.preferred_dependency_file
        and not environment.preferred_dependency_file.lower().endswith(".txt")
    ):
        blockers.append(
            "The selected workflow uses a dependency manifest that the hosted "
            "Python builder does not support safely."
        )

    if warnings:
        blockers.append(
            "The repository documents historical dependency/version sensitivity; "
            "exact reproduction requires environment archaeology."
        )

    if missing_inputs:
        blockers.append(
            "Documented command references missing local inputs: "
            + ", ".join(missing_inputs)
        )
    if ambiguous_inputs:
        blockers.append(
            "Multiple documented commands produce the same required artifact: "
            + ", ".join(ambiguous_inputs)
        )

    if len(workflow) > 1 and not workflow_order_confident:
        blockers.append(
            "Multiple high-confidence research commands were discovered, but "
            "their execution order could not be inferred safely."
        )
    elif len(workflow) > 1:
        warnings.append(
            f"A {len(workflow)}-stage research workflow was ordered by file dataflow."
        )

    top_claim = ranked[0] if ranked else None

    draft_spec: VerificationSpec | None = None
    observation_safe = False

    if top_claim is not None and workflow:
        observation = ObservationLocator(kind="semantic_stdout")
        runtime = (
            RuntimeSpec(
                image=environment.base_image,
                command=workflow[0].command,
            )
            if len(workflow) == 1
            else RuntimeSpec(
                image=environment.base_image,
                commands=[candidate.command for candidate in workflow],
            )
        )

        draft_spec = VerificationSpec(
            repository=".",
            claim=top_claim.claim,
            policy=_default_policy(top_claim.claim),
            runtime=runtime,
            manuscript=manuscript_path.name,
            observation=observation,
        )
        warnings.append(
            "A draft manifest was generated with semantic stdout parsing; "
            "an explicit JSON/regex locator should be established before "
            "unattended certification."
        )

    stages = [
        AutomationStage(
            name="paper_ingest",
            complete=manuscript_path.is_file(),
            detail="manuscript available locally",
        ),
        AutomationStage(
            name="claim_compilation",
            complete=bool(raw_claims),
            detail=f"{len(raw_claims)} candidate quantitative claims extracted",
        ),
        AutomationStage(
            name="repository_mapping",
            complete=bool(ranked and ranked[0].evidence),
            detail=(
                f"top claim has {len(ranked[0].evidence)} evidence candidates"
                if ranked
                else "no ranked claims"
            ),
        ),
        AutomationStage(
            name="environment_inference",
            complete=environment.confidence >= 0.55,
            detail=(
                f"environment confidence {environment.confidence:.2f}; "
                f"source={environment.dependency_source}; "
                f"precision={environment.dependency_precision}; "
                f"historical={environment.historical_fidelity}"
            ),
        ),
        AutomationStage(
            name="command_discovery",
            complete=bool(commands),
            detail=f"{len(commands)} candidate research commands discovered",
        ),
        AutomationStage(
            name="workflow_ordering",
            complete=bool(workflow) and workflow_order_confident,
            detail=(
                f"{len(workflow)} command stage(s) ordered"
                if workflow
                else "no workflow available"
            ),
        ),
        AutomationStage(
            name="artifact_resolution",
            complete=not missing_inputs,
            detail=(
                "documented external inputs resolved or generated by prior stages"
                if not missing_inputs
                else f"{len(missing_inputs)} missing input(s)"
            ),
        ),
        AutomationStage(
            name="observation_locator",
            complete=observation_safe,
            detail="explicit output locator not yet proven automatically",
        ),
        AutomationStage(
            name="verification_spec",
            complete=draft_spec is not None,
            detail="draft spec generated" if draft_spec else "draft spec unavailable",
        ),
    ]
    automation_score = sum(stage.complete for stage in stages) / len(stages)

    safe_to_execute = (
        draft_spec is not None
        and observation_safe
        and not blockers
    )

    return AutoPlan(
        manuscript=str(manuscript_path),
        repository=str(repo),
        environment=environment,
        claims=ranked[:20],
        commands=commands,
        blockers=list(dict.fromkeys(blockers)),
        warnings=list(dict.fromkeys(warnings)),
        stages=stages,
        automation_score=automation_score,
        safe_to_execute=safe_to_execute,
        draft_spec=draft_spec,
    )
