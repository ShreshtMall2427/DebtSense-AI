"""Service integrating the FastAPI backend with the 6-phase Python AI pipeline."""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.logging import record_audit_event
from app.models.entities import (
    AgentExecution,
    AnalysisRun,
    Project,
    ProjectMember,
    RagRetrievalRecord,
    RefactoringRecommendation,
    TechnicalDebtItem,
)
from app.services.notification_service import create_notification

# Ensure repository root is importable so `pipeline` package resolves cleanly
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.orchestrator import PipelineOrchestrator  # noqa: E402
from pipeline.phase6_refactoring_gate import verify_refactoring_patch  # noqa: E402


class AnalysisWebSocketManager:
    """Tracks live WebSocket subscribers per analysis_run_id."""

    def __init__(self) -> None:
        self._connections: Dict[str, List[Any]] = {}

    async def connect(self, run_id: str, websocket: Any) -> None:
        await websocket.accept()
        self._connections.setdefault(run_id, []).append(websocket)

    def disconnect(self, run_id: str, websocket: Any) -> None:
        conns = self._connections.get(run_id, [])
        if websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, run_id: str, payload: Dict[str, Any]) -> None:
        for ws in list(self._connections.get(run_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(run_id, ws)


ws_manager = AnalysisWebSocketManager()


def execute_analysis_pipeline(
    db: Session,
    *,
    run: AnalysisRun,
    project: Project,
    actor_id: str,
    target_path: Path,
) -> AnalysisRun:
    """Run the 6-phase Python pipeline synchronously and persist real results."""
    orchestrator = PipelineOrchestrator()

    def _on_progress(phase: str, pct: int) -> None:
        run.current_phase = phase
        run.progress_percent = pct
        run.status = "running" if pct < 100 else "completed"
        db.commit()
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                ws_manager.broadcast(
                    run.id,
                    {"run_id": run.id, "phase": phase, "progress_percent": pct, "status": run.status},
                )
            )
        except RuntimeError:
            pass

    output = orchestrator.execute(target_path, project.repository_name, progress_cb=_on_progress)

    # Persist summary metrics on AnalysisRun
    sr = output.static_result
    rc = output.repo_context
    run.total_functions = sr.total_functions
    run.high_complexity_functions = sr.high_complexity_functions
    run.code_smells = sr.code_smells
    run.duplicate_code_blocks = sr.duplicate_code_blocks
    run.dead_code_items = sr.dead_code_items
    run.maintainability_index = sr.maintainability_index
    run.cyclomatic_complexity_avg = sr.cyclomatic_complexity_avg
    run.lines_of_code = sr.lines_of_code
    run.function_coverage = rc.function_coverage
    run.test_coverage = rc.test_coverage
    run.debt_priority_score = output.overall_debt_score
    run.commit_sha = rc.last_commit_sha or run.commit_sha
    run.evaluation_metrics_json = output.evaluation_metrics
    run.ci_gate_passed = output.ci_gate_passed
    run.current_phase = "completed"
    run.progress_percent = 100
    run.status = "completed"
    run.completed_at = datetime.now(timezone.utc)

    # Persist Agent Executions
    for rec in output.agent_executions:
        db.add(
            AgentExecution(
                organization_id=project.organization_id,
                project_id=project.id,
                analysis_run_id=run.id,
                agent_name=rec.agent_name,
                provider=rec.provider,
                input_summary=rec.input_summary,
                output_summary=rec.output_summary,
                duration_ms=rec.duration_ms,
                created_by=actor_id,
                status="completed",
            )
        )

    # Persist Debt Items, RAG records, and Refactoring Recommendations
    high_priority_count = 0
    for finding in output.findings:
        if finding.severity == "HIGH":
            high_priority_count += 1

        debt_item = TechnicalDebtItem(
            organization_id=project.organization_id,
            project_id=project.id,
            analysis_run_id=run.id,
            file_path=finding.file_path,
            function_name=finding.function_name,
            debt_type=finding.debt_type,
            severity=finding.severity,
            priority_score=finding.priority_score,
            cyclomatic_complexity=finding.cyclomatic_complexity,
            maintainability_index=finding.maintainability_index,
            lines_of_code=finding.lines_of_code,
            git_churn_count=finding.git_churn_count,
            test_coverage=finding.test_coverage,
            description=finding.description,
            code_snippet=finding.code_snippet,
            created_by=actor_id,
            status="open",
        )
        db.add(debt_item)
        db.flush()

        for rm in finding.rag_matches:
            db.add(
                RagRetrievalRecord(
                    organization_id=project.organization_id,
                    project_id=project.id,
                    debt_item_id=debt_item.id,
                    query_text=f"{finding.debt_type} {finding.function_name}",
                    retrieved_examples=[
                        {
                            "example_id": rm.example_id,
                            "pattern_name": rm.pattern_name,
                            "strategy": rm.refactoring_strategy,
                        }
                    ],
                    similarity_score=rm.similarity_score,
                    created_by=actor_id,
                    status="recorded",
                )
            )

        gate = verify_refactoring_patch(project.repository_name, finding.function_name, finding.proposed_patch)
        db.add(
            RefactoringRecommendation(
                organization_id=project.organization_id,
                project_id=project.id,
                debt_item_id=debt_item.id,
                title=finding.recommendation_title,
                rationale=finding.rationale,
                expected_benefits=finding.expected_benefits,
                potential_risks=finding.potential_risks,
                implementation_steps=finding.implementation_steps,
                original_code=finding.code_snippet,
                proposed_patch=finding.proposed_patch,
                ci_gate_status="passed" if gate.passed else "failed",
                isolated_branch=gate.isolated_branch,
                is_ai_generated=True,
                approval_status="pending",
                created_by=actor_id,
                status="pending",
            )
        )

    # Update project health
    project.technical_debt_score = output.overall_debt_score
    project.last_analysis_at = datetime.now(timezone.utc)
    project.health_indicator = (
        "critical" if output.overall_debt_score >= 70 else ("warning" if output.overall_debt_score >= 40 else "healthy")
    )
    db.commit()
    db.refresh(run)

    # Notify project members & actor
    members = db.query(ProjectMember).filter(ProjectMember.project_id == project.id).all()
    recipients = {m.user_id for m in members} | {actor_id}
    for uid in recipients:
        create_notification(
            db,
            organization_id=project.organization_id,
            recipient_id=uid,
            project_id=project.id,
            event_type="analysis_completed",
            title=f"Analysis completed: {project.name}",
            message=f"Found {len(output.findings)} debt items ({high_priority_count} HIGH priority).",
            created_by=actor_id,
        )

    record_audit_event(
        db,
        organization_id=project.organization_id,
        actor_id=actor_id,
        action="analysis.completed",
        resource_type="analysis_run",
        resource_id=run.id,
        project_id=project.id,
        details={"findings": len(output.findings), "debt_score": output.overall_debt_score},
    )
    return run
