"""Analytics & Reporting endpoints (Org-wide Manager-only + Project-level + PDF/Excel export)."""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.rbac import Permission, require_manager, require_permission
from app.models.entities import (
    AnalysisRun,
    Project,
    RefactoringRecommendation,
    Task,
    TechnicalDebtItem,
    User,
)
from app.services.export_service import generate_excel_report, generate_pdf_report

router = APIRouter(prefix="/analytics", tags=["Analytics & Reports"])


@router.get("/organization")
def get_organization_analytics(
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: organization-wide technical debt, tasks, approvals, and project health."""
    org_id = manager.organization_id
    projects = db.query(Project).filter(Project.organization_id == org_id, Project.is_archived == False).all()  # noqa: E712
    debt_items = db.query(TechnicalDebtItem).filter(TechnicalDebtItem.organization_id == org_id).all()
    recs = db.query(RefactoringRecommendation).filter(RefactoringRecommendation.organization_id == org_id).all()
    tasks = db.query(Task).filter(Task.organization_id == org_id).all()
    runs = (
        db.query(AnalysisRun)
        .filter(AnalysisRun.organization_id == org_id)
        .order_by(AnalysisRun.created_at.asc())
        .limit(20)
        .all()
    )

    return {
        "total_projects": len(projects),
        "active_projects": sum(1 for p in projects if p.status == "active"),
        "total_debt_items": len(debt_items),
        "high_priority_debt": sum(1 for d in debt_items if d.severity == "HIGH"),
        "medium_priority_debt": sum(1 for d in debt_items if d.severity == "MEDIUM"),
        "low_priority_debt": sum(1 for d in debt_items if d.severity == "LOW"),
        "pending_approvals": sum(1 for r in recs if r.approval_status == "pending"),
        "approved_recommendations": sum(1 for r in recs if r.approval_status == "approved"),
        "active_tasks": sum(1 for t in tasks if t.status not in {"Completed", "Rejected"}),
        "completed_tasks": sum(1 for t in tasks if t.status == "Completed"),
        "project_health": [
            {
                "project_id": p.id,
                "name": p.name,
                "health": p.health_indicator,
                "debt_score": p.technical_debt_score,
            }
            for p in projects
        ],
        "debt_trends": [
            {
                "run_id": r.id,
                "date": r.created_at.isoformat(),
                "debt_score": r.debt_priority_score,
                "maintainability_index": r.maintainability_index,
            }
            for r in runs
        ],
    }


@router.get("/projects/{project_id}")
def get_project_analytics(
    project_id: str,
    current_user: User = Depends(require_permission(Permission.ANALYTICS_PROJECT)),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, current_user, db)
    debt_items = db.query(TechnicalDebtItem).filter(TechnicalDebtItem.project_id == project.id).all()
    runs = (
        db.query(AnalysisRun)
        .filter(AnalysisRun.project_id == project.id)
        .order_by(AnalysisRun.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "project_id": project.id,
        "project_name": project.name,
        "health_indicator": project.health_indicator,
        "technical_debt_score": project.technical_debt_score,
        "total_debt_items": len(debt_items),
        "severity_breakdown": {
            "HIGH": sum(1 for d in debt_items if d.severity == "HIGH"),
            "MEDIUM": sum(1 for d in debt_items if d.severity == "MEDIUM"),
            "LOW": sum(1 for d in debt_items if d.severity == "LOW"),
        },
        "recent_runs": [
            {
                "run_id": r.id,
                "created_at": r.created_at.isoformat(),
                "debt_priority_score": r.debt_priority_score,
                "maintainability_index": r.maintainability_index,
                "test_coverage": r.test_coverage,
            }
            for r in runs
        ],
    }


@router.get("/export")
def export_analytics_report(
    format: str = Query("pdf", pattern="^(pdf|xlsx)$"),
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: export organization technical debt report in PDF or Excel format."""
    org_id = manager.organization_id
    projects = db.query(Project).filter(Project.organization_id == org_id, Project.is_archived == False).all()  # noqa: E712
    debt_items = (
        db.query(TechnicalDebtItem)
        .filter(TechnicalDebtItem.organization_id == org_id)
        .order_by(TechnicalDebtItem.priority_score.desc())
        .all()
    )
    summary = {
        "Total Projects": len(projects),
        "Total Technical Debt Items": len(debt_items),
        "High Severity": sum(1 for d in debt_items if d.severity == "HIGH"),
        "Medium Severity": sum(1 for d in debt_items if d.severity == "MEDIUM"),
        "Low Severity": sum(1 for d in debt_items if d.severity == "LOW"),
    }
    item_dicts = [
        {
            "severity": d.severity,
            "priority_score": d.priority_score,
            "file_path": d.file_path,
            "function_name": d.function_name,
            "debt_type": d.debt_type,
            "cyclomatic_complexity": d.cyclomatic_complexity,
            "lines_of_code": d.lines_of_code,
        }
        for d in debt_items
    ]
    if format == "pdf":
        data = generate_pdf_report("TechDebt Intelligence - Organization Report", summary, item_dicts)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=techdebt_report.pdf"},
        )
    data = generate_excel_report("TechDebt Intelligence - Organization Report", summary, item_dicts)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=techdebt_report.xlsx"},
    )
