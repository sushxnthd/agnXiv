from __future__ import annotations

import ast
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "scripts/verify_v020_final_machine_readiness.py"
AUDIT = ROOT / "scripts/audit_v020_final_machine_readiness.py"
INPUT = ROOT / "results/v020_final_machine_readiness/input.json"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FinalMachineReadinessTests(unittest.TestCase):
    def test_real_packet_is_machine_ready_but_not_authorized(self) -> None:
        primary = load(PRIMARY, "readiness_primary")
        result = primary.verify(json.loads(INPUT.read_text(encoding="utf-8")))
        self.assertTrue(result["machine_release_ready"])
        self.assertEqual(result["machine_blockers"], [])
        self.assertFalse(result["release_authorized"])
        self.assertEqual(
            result["publication_blockers"],
            ["independent_human_security_review_pending"],
        )

    def test_checkers_have_no_optimizable_asserts(self) -> None:
        for path in (PRIMARY, AUDIT):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            self.assertFalse(any(isinstance(node, ast.Assert) for node in ast.walk(tree)))

    def test_primary_rejects_unsafe_real_verdict(self) -> None:
        primary = load(PRIMARY, "readiness_primary_mutation")
        packet = json.loads(INPUT.read_text(encoding="utf-8"))
        packet["current_byte_audit"]["real_verdicts"][0] = "VERIFIED"
        with self.assertRaises(primary.ReadinessError):
            primary.verify(packet)

    def test_optimized_primary_matches_normal(self) -> None:
        command = [str(PRIMARY), str(INPUT), "--output"]
        normal = ROOT / "results/v020_final_machine_readiness/test-normal.json"
        optimized = ROOT / "results/v020_final_machine_readiness/test-optimized.json"
        subprocess.run([sys.executable, *command, str(normal)], check=True, capture_output=True)
        subprocess.run([sys.executable, "-O", *command, str(optimized)], check=True, capture_output=True)
        self.assertEqual(normal.read_bytes(), optimized.read_bytes())
        normal.unlink()
        optimized.unlink()


if __name__ == "__main__":
    unittest.main()
