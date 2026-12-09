"""Phase 2: Repository Context (GitPython history, call graph, test references, coverage)."""

import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass
class RepoContextResult:
    file_churn: Dict[str, int] = field(default_factory=dict)
    commit_history: List[Dict[str, str]] = field(default_factory=list)
    last_commit_sha: str = ""
    call_graph: Dict[str, List[str]] = field(default_factory=dict)
    test_references: Dict[str, List[str]] = field(default_factory=dict)
    function_coverage: float = 0.0
    test_coverage: float = 0.0


def analyze_repository_context(repo_path: Path) -> RepoContextResult:
    """Extract Git history, function call graph, and test reference coverage."""
    result = RepoContextResult()

    # 1. GitPython history & churn
    try:
        from git import Repo  # type: ignore

        if (repo_path / ".git").exists():
            repo = Repo(str(repo_path))
            commits = list(repo.iter_commits(max_count=30))
            if commits:
                result.last_commit_sha = commits[0].hexsha[:12]
            for c in commits:
                result.commit_history.append(
                    {
                        "sha": c.hexsha[:12],
                        "author": str(c.author.name),
                        "message": c.message.strip().splitlines()[0][:120],
                        "date": c.committed_datetime.isoformat(),
                    }
                )
                for fpath in c.stats.files.keys():
                    norm = fpath.replace("\\", "/")
                    result.file_churn[norm] = result.file_churn.get(norm, 0) + 1
    except Exception:
        pass

    # 2. Call graph & test references via AST
    all_funcs: set[str] = set()
    tested_funcs: set[str] = set()

    for py_file in repo_path.rglob("*.py"):
        if any(part in {".git", ".venv", "venv", "__pycache__", "node_modules"} for part in py_file.parts):
            continue
        try:
            src = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(src)
        except SyntaxError:
            continue

        rel = str(py_file.relative_to(repo_path)).replace("\\", "/")
        is_test_file = py_file.name.startswith("test_") or "/tests/" in f"/{rel}"

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not is_test_file:
                    all_funcs.add(node.name)
                calls: List[str] = []
                for inner in ast.walk(node):
                    if isinstance(inner, ast.Call):
                        if isinstance(inner.func, ast.Name):
                            calls.append(inner.func.id)
                            if is_test_file:
                                tested_funcs.add(inner.func.id)
                                result.test_references.setdefault(inner.func.id, []).append(rel)
                        elif isinstance(inner.func, ast.Attribute):
                            calls.append(inner.func.attr)
                            if is_test_file:
                                tested_funcs.add(inner.func.attr)
                                result.test_references.setdefault(inner.func.attr, []).append(rel)
                result.call_graph[f"{rel}:{node.name}"] = list(set(calls))

    if all_funcs:
        covered = len(all_funcs.intersection(tested_funcs))
        result.function_coverage = round((covered / len(all_funcs)) * 100.0, 2)
        result.test_coverage = result.function_coverage

    return result
