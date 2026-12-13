from __future__ import annotations

import importlib.util
from pathlib import Path


def _load_validation_module():
    path = (
        Path(__file__).parents[1]
        / "research"
        / "scripts"
        / "run_historical_environment_validation.py"
    )
    spec = importlib.util.spec_from_file_location("historical_environment_validation", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_historical_images_are_immutable_and_complete(tmp_path: Path) -> None:
    validation = _load_validation_module()

    images = validation._historical_python_images(tmp_path)

    assert len(images) == len(validation._SUPPORTED_PYTHON_MINORS)
    assert len(set(images)) == len(images)
    assert all(image.startswith("python@sha256:") for image in images)
    assert all(len(image.removeprefix("python@sha256:")) == 64 for image in images)


def test_readme_python_preference_reorders_frozen_images(tmp_path: Path) -> None:
    validation = _load_validation_module()
    (tmp_path / "README.md").write_text("Requires Python 3.10.\n", encoding="utf-8")

    images = validation._historical_python_images(tmp_path)

    assert images[0] == f"python@{validation._PYTHON_IMAGE_DIGESTS['3.10']}"
    assert set(images) == {
        f"python@{digest}" for digest in validation._PYTHON_IMAGE_DIGESTS.values()
    }


def test_historical_build_budget_is_not_the_obsolete_flaky_cap() -> None:
    validation = _load_validation_module()

    assert validation._BUILD_TIMEOUT_SECONDS == 600
