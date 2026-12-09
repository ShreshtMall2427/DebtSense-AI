"""Phase 4: Three-Agent Architecture (Analysis Agent, Priority Agent, Refactor Agent)."""

import time
from dataclasses import dataclass
from typing import Any, Dict, List

from pipeline.phase1_static_analysis import FunctionMetric
from pipeline.phase3_rag import RagMatch


@dataclass
class AgentExecutionRecord:
    agent_name: str
    provider: str
    duration_ms: int
    input_summary: Dict[str, Any]
    output_summary: Dict[str, Any]


@dataclass
class DebtFinding:
    file_path: str
    function_name: str
    debt_type: str
    severity: str
    priority_score: float
    cyclomatic_complexity: int
    maintainability_index: float
    lines_of_code: int
    git_churn_count: int
    test_coverage: float
    description: str
    code_snippet: str
    rag_matches: List[RagMatch]
    recommendation_title: str
    rationale: str
    expected_benefits: str
    potential_risks: str
    implementation_steps: List[str]
    proposed_patch: str


class AnalysisAgent:
    """Agent 1: Analyzes static metrics + repository context to identify technical debt indicators."""

    def run(self, metrics: List[FunctionMetric], file_churn: Dict[str, int], test_refs: Dict[str, List[str]]) -> tuple[List[Dict[str, Any]], AgentExecutionRecord]:
        t0 = time.perf_counter()
        findings: List[Dict[str, Any]] = []
        for m in metrics:
            churn = file_churn.get(m.file_path, 0)
            has_tests = m.function_name in test_refs
            if m.cyclomatic_complexity >= 5 or m.smells or (churn >= 3 and not has_tests):
                debt_type = "complexity" if m.cyclomatic_complexity >= 10 else ("smell" if m.smells else "hotspot")
                findings.append(
                    {
                        "metric": m,
                        "churn": churn,
                        "has_tests": has_tests,
                        "debt_type": debt_type,
                        "risk_indicators": m.smells + ([] if has_tests else ["Untested Function"]),
                    }
                )
        duration = int((time.perf_counter() - t0) * 1000)
        rec = AgentExecutionRecord(
            agent_name="analysis_agent",
            provider="static_context_grounded",
            duration_ms=duration,
            input_summary={"functions_inspected": len(metrics)},
            output_summary={"debt_candidates": len(findings)},
        )
        return findings, rec


class PriorityAgent:
    """Agent 2: Evaluates severity using RAG examples and assigns 0-100 priority scores."""

    def run(self, candidates: List[Dict[str, Any]], rag_fn) -> tuple[List[Dict[str, Any]], AgentExecutionRecord]:
        t0 = time.perf_counter()
        prioritized: List[Dict[str, Any]] = []
        for cand in candidates:
            m: FunctionMetric = cand["metric"]
            churn: int = cand["churn"]
            has_tests: bool = cand["has_tests"]

            query = f"{cand['debt_type']} {' '.join(cand['risk_indicators'])} complexity {m.cyclomatic_complexity}"
            rag_matches: List[RagMatch] = rag_fn(query, top_k=2)

            score = min(
                100.0,
                round(
                    (m.cyclomatic_complexity * 3.8)
                    + (len(m.smells) * 9.0)
                    + (churn * 2.5)
                    + (0.0 if has_tests else 12.0)
                    + (m.lines_of_code * 0.25),
                    2,
                ),
            )
            severity = "HIGH" if score >= 65 else ("MEDIUM" if score >= 35 else "LOW")
            cand["priority_score"] = score
            cand["severity"] = severity
            cand["rag_matches"] = rag_matches
            prioritized.append(cand)

        prioritized.sort(key=lambda x: x["priority_score"], reverse=True)
        duration = int((time.perf_counter() - t0) * 1000)
        rec = AgentExecutionRecord(
            agent_name="priority_agent",
            provider="rag_grounded",
            duration_ms=duration,
            input_summary={"candidates": len(candidates)},
            output_summary={
                "high": sum(1 for c in prioritized if c["severity"] == "HIGH"),
                "medium": sum(1 for c in prioritized if c["severity"] == "MEDIUM"),
                "low": sum(1 for c in prioritized if c["severity"] == "LOW"),
            },
        )
        return prioritized, rec


class RefactorAgent:
    """Agent 3: Generates behavior-preserving refactoring recommendations and proposed patches."""

    def run(self, prioritized: List[Dict[str, Any]]) -> tuple[List[DebtFinding], AgentExecutionRecord]:
        t0 = time.perf_counter()
        results: List[DebtFinding] = []
        for item in prioritized:
            m: FunctionMetric = item["metric"]
            rag_matches: List[RagMatch] = item["rag_matches"]
            top_strategy = rag_matches[0].refactoring_strategy if rag_matches else "Extract cohesive helper functions."

            mi_fn = max(0.0, round(100.0 - (m.cyclomatic_complexity * 4.0) - (m.lines_of_code * 0.3), 2))
            steps = [
                f"Add unit tests covering `{m.function_name}` inputs and edge cases before refactoring.",
                top_strategy,
                "Reduce nesting with early-return guard clauses.",
                "Re-run Radon complexity and pytest suite to verify behavior preservation.",
            ]
            proposed_patch = (
                f"# Suggested refactoring outline for {m.file_path}::{m.function_name}\n"
                f"# Target: reduce cyclomatic complexity from {m.cyclomatic_complexity} -> <= 6\n"
                f"def _{m.function_name}_validate_inputs(*args, **kwargs):\n"
                f"    \"\"\"Extracted validation guard clauses.\"\"\"\n"
                f"    pass\n"
            )

            results.append(
                DebtFinding(
                    file_path=m.file_path,
                    function_name=m.function_name,
                    debt_type=item["debt_type"],
                    severity=item["severity"],
                    priority_score=item["priority_score"],
                    cyclomatic_complexity=m.cyclomatic_complexity,
                    maintainability_index=mi_fn,
                    lines_of_code=m.lines_of_code,
                    git_churn_count=item["churn"],
                    test_coverage=100.0 if item["has_tests"] else 0.0,
                    description=f"Function `{m.function_name}` in `{m.file_path}` has complexity {m.cyclomatic_complexity}, {m.lines_of_code} LOC, indicators: {', '.join(item['risk_indicators']) or 'elevated complexity'}.",
                    code_snippet=m.code_snippet,
                    rag_matches=rag_matches,
                    recommendation_title=f"Refactor `{m.function_name}` ({item['severity']} priority)",
                    rationale=f"AI Priority Agent scored this {item['priority_score']}/100 based on CC={m.cyclomatic_complexity}, churn={item['churn']}, and RAG pattern {rag_matches[0].example_id if rag_matches else 'N/A'}.",
                    expected_benefits="Lower cyclomatic complexity, improved testability, and reduced defect risk.",
                    potential_risks="Behavioral regression if edge-case side effects are not covered by tests first.",
                    implementation_steps=steps,
                    proposed_patch=proposed_patch,
                )
            )
        duration = int((time.perf_counter() - t0) * 1000)
        rec = AgentExecutionRecord(
            agent_name="refactor_agent",
            provider="ast_grounded",
            duration_ms=duration,
            input_summary={"prioritized_items": len(prioritized)},
            output_summary={"recommendations_generated": len(results)},
        )
        return results, rec
