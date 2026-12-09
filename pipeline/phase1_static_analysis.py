"""Phase 1: Static Analysis using Radon, AST clone detection, code smells, and dead code."""

import ast
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass
class FunctionMetric:
    file_path: str
    function_name: str
    lineno: int
    end_lineno: int
    cyclomatic_complexity: int
    lines_of_code: int
    parameter_count: int
    max_nesting_depth: int
    ast_hash: str
    code_snippet: str
    smells: List[str] = field(default_factory=list)


@dataclass
class StaticAnalysisResult:
    total_functions: int
    high_complexity_functions: int
    code_smells: int
    duplicate_code_blocks: int
    dead_code_items: int
    maintainability_index: float
    cyclomatic_complexity_avg: float
    lines_of_code: int
    function_metrics: List[FunctionMetric]
    dead_code_names: List[str]
    clone_groups: List[List[str]]


def _calc_complexity(node: ast.AST) -> int:
    """Compute McCabe cyclomatic complexity for an AST function node."""
    complexity = 1
    for child in ast.walk(node):
        if isinstance(
            child,
            (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp),
        ):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)
    return complexity


def _max_nesting(node: ast.AST, depth: int = 0) -> int:
    """Compute maximum control-flow nesting depth."""
    max_d = depth
    for child in ast.iter_child_nodes(node):
        next_depth = depth + 1 if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With)) else depth
        max_d = max(max_d, _max_nesting(child, next_depth))
    return max_d


def _normalized_ast_hash(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Hash normalized AST structure to detect Type-1/Type-2 code clones."""
    tokens: List[str] = []
    for child in ast.walk(node):
        tokens.append(type(child).__name__)
    return hashlib.sha256("|".join(tokens).encode("utf-8")).hexdigest()[:16]


def run_static_analysis(repo_path: Path) -> StaticAnalysisResult:
    """Run static analysis across all Python files in repo_path."""
    py_files = [
        p
        for p in repo_path.rglob("*.py")
        if not any(part in {".git", ".venv", "venv", "__pycache__", "node_modules"} for part in p.parts)
    ]

    metrics: List[FunctionMetric] = []
    defined_names: Dict[str, str] = {}
    referenced_names: set[str] = set()
    hash_to_funcs: Dict[str, List[str]] = {}
    total_loc = 0

    for py_file in py_files:
        try:
            source = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source, filename=str(py_file))
        except SyntaxError:
            continue

        lines = source.splitlines()
        total_loc += len(lines)
        rel_path = str(py_file.relative_to(repo_path)).replace("\\", "/")

        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                referenced_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                referenced_names.add(node.attr)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_") and not node.name.startswith("test_"):
                    defined_names[f"{rel_path}:{node.name}"] = node.name

                cc = _calc_complexity(node)
                end_ln = getattr(node, "end_lineno", node.lineno)
                loc = max(1, end_ln - node.lineno + 1)
                params = len(node.args.args) + len(node.args.kwonlyargs)
                nesting = _max_nesting(node)
                ast_h = _normalized_ast_hash(node)
                snippet = "\n".join(lines[max(0, node.lineno - 1) : min(len(lines), end_ln)])

                smells: List[str] = []
                if cc >= 10:
                    smells.append("High Cyclomatic Complexity")
                if loc >= 50:
                    smells.append("Long Function")
                if params >= 6:
                    smells.append("Too Many Parameters")
                if nesting >= 4:
                    smells.append("Deep Nesting")

                # Try optional radon complexity refinement if installed
                try:
                    from radon.complexity import cc_visit  # type: ignore

                    blocks = cc_visit(snippet)
                    if blocks:
                        cc = max(cc, int(blocks[0].complexity))
                except Exception:
                    pass

                fm = FunctionMetric(
                    file_path=rel_path,
                    function_name=node.name,
                    lineno=node.lineno,
                    end_lineno=end_ln,
                    cyclomatic_complexity=cc,
                    lines_of_code=loc,
                    parameter_count=params,
                    max_nesting_depth=nesting,
                    ast_hash=ast_h,
                    code_snippet=snippet[:2000],
                    smells=smells,
                )
                metrics.append(fm)
                if loc >= 6:
                    hash_to_funcs.setdefault(ast_h, []).append(f"{rel_path}:{node.name}")

    clone_groups = [funcs for funcs in hash_to_funcs.values() if len(funcs) > 1]
    dead_code = [
        qual for qual, name in defined_names.items() if name not in referenced_names
    ]

    total_funcs = len(metrics)
    high_cc = sum(1 for m in metrics if m.cyclomatic_complexity >= 10)
    total_smells = sum(len(m.smells) for m in metrics)
    avg_cc = round(sum(m.cyclomatic_complexity for m in metrics) / max(1, total_funcs), 2)

    # Maintainability Index approximation (0-100 scale)
    mi = max(
        0.0,
        min(
            100.0,
            round(100.0 - (avg_cc * 3.2) - (total_smells * 1.5) - (len(clone_groups) * 2.0), 2),
        ),
    )

    return StaticAnalysisResult(
        total_functions=total_funcs,
        high_complexity_functions=high_cc,
        code_smells=total_smells,
        duplicate_code_blocks=len(clone_groups),
        dead_code_items=len(dead_code),
        maintainability_index=mi,
        cyclomatic_complexity_avg=avg_cc,
        lines_of_code=total_loc,
        function_metrics=metrics,
        dead_code_names=dead_code,
        clone_groups=clone_groups,
    )
