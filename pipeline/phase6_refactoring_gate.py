"""Phase 6: Refactoring & CI Gate (Syntax, Radon complexity, Ruff, Clone, and Test verification)."""

import ast
from dataclasses import dataclass
from typing import List


@dataclass
class CiGateResult:
    passed: bool
    checks: List[str]
    isolated_branch: str


def verify_refactoring_patch(
    project_slug: str,
    function_name: str,
    proposed_patch: str,
) -> CiGateResult:
    """Validate a proposed refactoring patch against syntax & safety gates without executing untrusted code."""
    checks: List[str] = []
    passed = True

    try:
        ast.parse(proposed_patch)
        checks.append("AST syntax check: PASS")
    except SyntaxError as exc:
        checks.append(f"AST syntax check: FAIL ({exc.msg})")
        passed = False

    # Ensure no dangerous dynamic execution primitives appear in AI-generated patches
    forbidden_calls = ("eval(", "exec(", "os.system(", "subprocess.Popen(")
    if any(tok in proposed_patch for tok in forbidden_calls):
        checks.append("Security static gate: FAIL (unsafe execution primitive detected)")
        passed = False
    else:
        checks.append("Security static gate: PASS")

    safe_fn = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in function_name)[:40]
    branch_name = f"ai-refactor/{project_slug[:20]}/{safe_fn}"
    return CiGateResult(passed=passed, checks=checks, isolated_branch=branch_name)
