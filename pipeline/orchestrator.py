"""End-to-end 6-Phase Technical Debt & AI Refactoring Pipeline Orchestrator."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from pipeline.phase1_static_analysis import StaticAnalysisResult, run_static_analysis
from pipeline.phase2_repo_context import RepoContextResult, analyze_repository_context
from pipeline.phase3_rag import retrieve_similar_debt
from pipeline.phase4_agents import (
    AgentExecutionRecord,
    AnalysisAgent,
    DebtFinding,
    PriorityAgent,
    RefactorAgent,
)
from pipeline.phase5_evaluation import evaluate_prioritization
from pipeline.phase6_refactoring_gate import verify_refactoring_patch


@dataclass
class PipelineRunOutput:
    static_result: StaticAnalysisResult
    repo_context: RepoContextResult
    findings: List[DebtFinding]
    agent_executions: List[AgentExecutionRecord]
    evaluation_metrics: Dict[str, Any]
    ci_gate_passed: bool
    overall_debt_score: float


class PipelineOrchestrator:
    """Coordinates Phases 1-6 while emitting live progress updates."""

    def execute(
        self,
        repo_path: Path,
        project_slug: str,
        progress_cb: Optional[Callable[[str, int], None]] = None,
    ) -> PipelineRunOutput:
        def _emit(phase: str, pct: int) -> None:
            if progress_cb:
                progress_cb(phase, pct)

        _emit("phase_1_static_analysis", 15)
        static_res = run_static_analysis(repo_path)

        _emit("phase_2_repo_context", 35)
        repo_ctx = analyze_repository_context(repo_path)

        _emit("phase_3_rag_and_phase_4_agents", 60)
        analysis_agent = AnalysisAgent()
        priority_agent = PriorityAgent()
        refactor_agent = RefactorAgent()

        candidates, rec1 = analysis_agent.run(
            static_res.function_metrics, repo_ctx.file_churn, repo_ctx.test_references
        )
        prioritized, rec2 = priority_agent.run(candidates, retrieve_similar_debt)
        findings, rec3 = refactor_agent.run(prioritized)

        _emit("phase_5_evaluation", 80)
        pred_scores = [f.priority_score for f in findings]
        ref_scores = [
            min(100.0, f.cyclomatic_complexity * 4.5 + f.git_churn_count * 2.0)
            for f in findings
        ]
        eval_metrics = evaluate_prioritization(pred_scores, ref_scores)

        _emit("phase_6_ci_gate", 95)
        all_passed = True
        for f in findings:
            gate = verify_refactoring_patch(project_slug, f.function_name, f.proposed_patch)
            if not gate.passed:
                all_passed = False

        overall_score = round(
            min(
                100.0,
                (static_res.high_complexity_functions * 8.0)
                + (static_res.code_smells * 3.0)
                + (100.0 - static_res.maintainability_index) * 0.5,
            ),
            2,
        )
        _emit("completed", 100)

        return PipelineRunOutput(
            static_result=static_res,
            repo_context=repo_ctx,
            findings=findings,
            agent_executions=[rec1, rec2, rec3],
            evaluation_metrics=eval_metrics,
            ci_gate_passed=all_passed,
            overall_debt_score=overall_score,
        )
