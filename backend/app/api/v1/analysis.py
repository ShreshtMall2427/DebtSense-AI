"""Technical debt analysis endpoints and live WebSocket progress streaming."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.rbac import Permission, require_manager, require_permission
from app.models.entities import AgentExecution, AnalysisRun, TechnicalDebtItem, User
from app.schemas.schemas import AnalysisRunOut, DebtItemOut, TriggerAnalysisRequest
from app.services.pipeline_service import REPO_ROOT, execute_analysis_pipeline, ws_manager

router = APIRouter(tags=["Analysis"])


@router.post("/projects/{project_id}/analyze", response_model=AnalysisRunOut, status_code=status.HTTP_201_CREATED)
def trigger_analysis(
    project_id: str,
    payload: TriggerAnalysisRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: trigger the 6-phase Python Technical Debt & AI Refactoring pipeline."""
    project = get_authorized_project(project_id, manager, db)

    target_path = Path(payload.local_repo_path).resolve() if payload.local_repo_path else (REPO_ROOT / "pipeline")
    if not target_path.exists() or not target_path.is_dir():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target repository path does not exist")

    run = AnalysisRun(
        organization_id=manager.organization_id,
        project_id=project.id,
        branch=payload.branch,
        current_phase="queued",
        progress_percent=0,
        created_by=manager.id,
        status="queued",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    return execute_analysis_pipeline(db, run=run, project=project, actor_id=manager.id, target_path=target_path)


@router.get("/projects/{project_id}/analysis", response_model=List[AnalysisRunOut])
def list_project_analyses(
    project_id: str,
    current_user: User = Depends(require_permission(Permission.ANALYSIS_READ)),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, current_user, db)
    return (
        db.query(AnalysisRun)
        .filter(AnalysisRun.project_id == project.id, AnalysisRun.organization_id == current_user.organization_id)
        .order_by(AnalysisRun.created_at.desc())
        .all()
    )


@router.get("/analysis/{analysis_id}/status", response_model=AnalysisRunOut)
def get_analysis_status(
    analysis_id: str,
    current_user: User = Depends(require_permission(Permission.ANALYSIS_READ)),
    db: Session = Depends(get_db),
):
    run = (
        db.query(AnalysisRun)
        .filter(AnalysisRun.id == analysis_id, AnalysisRun.organization_id == current_user.organization_id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis run not found")
    get_authorized_project(run.project_id, current_user, db)
    return run


@router.get("/analysis/{analysis_id}/results")
def get_analysis_results(
    analysis_id: str,
    current_user: User = Depends(require_permission(Permission.ANALYSIS_READ)),
    db: Session = Depends(get_db),
):
    run = (
        db.query(AnalysisRun)
        .filter(AnalysisRun.id == analysis_id, AnalysisRun.organization_id == current_user.organization_id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis run not found")
    get_authorized_project(run.project_id, current_user, db)

    items = (
        db.query(TechnicalDebtItem)
        .filter(TechnicalDebtItem.analysis_run_id == run.id)
        .order_by(TechnicalDebtItem.priority_score.desc())
        .all()
    )
    agents = (
        db.query(AgentExecution)
        .filter(AgentExecution.analysis_run_id == run.id)
        .order_by(AgentExecution.created_at.asc())
        .all()
    )
    return {
        "analysis": AnalysisRunOut.model_validate(run),
        "debt_items": [DebtItemOut.model_validate(i) for i in items],
        "agent_executions": [
            {
                "id": a.id,
                "agent_name": a.agent_name,
                "provider": a.provider,
                "duration_ms": a.duration_ms,
                "input_summary": a.input_summary,
                "output_summary": a.output_summary,
            }
            for a in agents
        ],
    }


@router.websocket("/ws/analysis/{run_id}")
async def analysis_progress_ws(websocket: WebSocket, run_id: str):
    await ws_manager.connect(run_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(run_id, websocket)
