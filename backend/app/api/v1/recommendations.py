"""AI refactoring recommendations and Manager-only immutable approval workflow."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import Permission, RoleName, require_manager, require_permission
from app.models.entities import ApprovalRecord, ProjectMember, RefactoringRecommendation, User
from app.schemas.schemas import ApprovalActionRequest, RecommendationOut
from app.services.notification_service import create_notification

router = APIRouter(prefix="/recommendations", tags=["Recommendations & Approvals"])


@router.get("", response_model=List[RecommendationOut])
def list_recommendations(
    current_user: User = Depends(require_permission(Permission.RECOMMENDATION_READ)),
    db: Session = Depends(get_db),
):
    query = db.query(RefactoringRecommendation).filter(
        RefactoringRecommendation.organization_id == current_user.organization_id
    )
    if current_user.role_name != RoleName.MANAGER.value:
        assigned_ids = (
            db.query(ProjectMember.project_id)
            .filter(ProjectMember.user_id == current_user.id)
            .subquery()
        )
        query = query.filter(RefactoringRecommendation.project_id.in_(assigned_ids))
    return query.order_by(RefactoringRecommendation.created_at.desc()).all()


@router.get("/{recommendation_id}", response_model=RecommendationOut)
def get_recommendation(
    recommendation_id: str,
    current_user: User = Depends(require_permission(Permission.RECOMMENDATION_READ)),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(RefactoringRecommendation)
        .filter(
            RefactoringRecommendation.id == recommendation_id,
            RefactoringRecommendation.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
    get_authorized_project(rec.project_id, current_user, db)
    return rec


def _record_decision(
    db: Session,
    *,
    recommendation_id: str,
    manager: User,
    decision: str,
    comments: str,
) -> RefactoringRecommendation:
    rec = (
        db.query(RefactoringRecommendation)
        .filter(
            RefactoringRecommendation.id == recommendation_id,
            RefactoringRecommendation.organization_id == manager.organization_id,
        )
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")

    rec.approval_status = decision
    rec.status = decision
    approval = ApprovalRecord(
        organization_id=manager.organization_id,
        project_id=rec.project_id,
        recommendation_id=rec.id,
        reviewer_id=manager.id,
        decision=decision,
        comments=comments,
        created_by=manager.id,
        status="recorded",
    )
    db.add(approval)
    db.commit()
    db.refresh(rec)

    members = db.query(ProjectMember).filter(ProjectMember.project_id == rec.project_id).all()
    for m in members:
        create_notification(
            db,
            organization_id=manager.organization_id,
            recipient_id=m.user_id,
            project_id=rec.project_id,
            event_type=f"recommendation_{decision}",
            title=f"Recommendation {decision}: {rec.title}",
            message=comments or f"Manager marked recommendation as {decision}.",
            created_by=manager.id,
        )

    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action=f"recommendation.{decision}",
        resource_type="refactoring_recommendation",
        resource_id=rec.id,
        project_id=rec.project_id,
        details={"comments": comments},
    )
    return rec


@router.post("/{recommendation_id}/approve", response_model=RecommendationOut)
def approve_recommendation(
    recommendation_id: str,
    payload: ApprovalActionRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    return _record_decision(
        db,
        recommendation_id=recommendation_id,
        manager=manager,
        decision="approved",
        comments=payload.comments,
    )


@router.post("/{recommendation_id}/reject", response_model=RecommendationOut)
def reject_recommendation(
    recommendation_id: str,
    payload: ApprovalActionRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    return _record_decision(
        db,
        recommendation_id=recommendation_id,
        manager=manager,
        decision="rejected",
        comments=payload.comments,
    )


@router.post("/{recommendation_id}/request-info", response_model=RecommendationOut)
def request_more_info(
    recommendation_id: str,
    payload: ApprovalActionRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    return _record_decision(
        db,
        recommendation_id=recommendation_id,
        manager=manager,
        decision="info_requested",
        comments=payload.comments,
    )
