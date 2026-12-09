"""Append-only versioned file upload and submission endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import Permission, RoleName, require_permission
from app.models.entities import FileVersion, ProjectMember, Submission, UploadedFile, User
from app.schemas.schemas import SubmissionOut
from app.services.notification_service import create_notification
from app.services.storage_service import validate_and_store_upload

router = APIRouter(tags=["Submissions & Uploads"])


@router.post("/projects/{project_id}/submissions", response_model=SubmissionOut, status_code=status.HTTP_201_CREATED)
async def create_submission(
    project_id: str,
    category: str = Form(...),
    title: str = Form(...),
    description: str = Form(""),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_permission(Permission.SUBMISSION_UPLOAD)),
    db: Session = Depends(get_db),
):
    """Create a new versioned submission record. Never overwrites existing project files."""
    project = get_authorized_project(project_id, current_user, db)

    max_ver = (
        db.query(func.max(Submission.version_number))
        .filter(
            Submission.project_id == project.id,
            Submission.title == title,
            Submission.organization_id == current_user.organization_id,
        )
        .scalar()
    )
    next_version = (max_ver or 0) + 1

    sub = Submission(
        organization_id=current_user.organization_id,
        project_id=project.id,
        submitter_id=current_user.id,
        category=category,
        title=title,
        description=description,
        version_number=next_version,
        review_status="pending",
        created_by=current_user.id,
        status="submitted",
    )
    db.add(sub)
    db.flush()

    if file is not None:
        safe_name, content_type, size_bytes, sha256_hex, storage_key = await validate_and_store_upload(
            file, current_user.organization_id, project.id, next_version
        )
        uf = UploadedFile(
            organization_id=current_user.organization_id,
            project_id=project.id,
            submission_id=sub.id,
            original_filename=safe_name,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256_checksum=sha256_hex,
            scan_status="clean",
            created_by=current_user.id,
            status="stored",
        )
        db.add(uf)
        db.flush()

        db.add(
            FileVersion(
                organization_id=current_user.organization_id,
                project_id=project.id,
                uploaded_file_id=uf.id,
                version_number=next_version,
                storage_key=storage_key,
                created_by=current_user.id,
                status="active",
            )
        )

    db.commit()
    db.refresh(sub)

    managers = (
        db.query(User)
        .filter(User.organization_id == current_user.organization_id, User.role_name == RoleName.MANAGER.value)
        .all()
    )
    for mgr in managers:
        create_notification(
            db,
            organization_id=current_user.organization_id,
            recipient_id=mgr.id,
            project_id=project.id,
            event_type="submission_received",
            title=f"New submission v{next_version}: {title}",
            message=f"{current_user.full_name} uploaded '{title}' ({category}) to {project.name}.",
            created_by=current_user.id,
        )

    record_audit_event(
        db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="submission.created",
        resource_type="submission",
        resource_id=sub.id,
        project_id=project.id,
        details={"version": next_version, "category": category},
    )
    return sub


@router.get("/submissions", response_model=List[SubmissionOut])
def list_submissions(
    current_user: User = Depends(require_permission(Permission.SUBMISSION_READ)),
    db: Session = Depends(get_db),
):
    query = db.query(Submission).filter(Submission.organization_id == current_user.organization_id)
    if current_user.role_name != RoleName.MANAGER.value:
        assigned_ids = (
            db.query(ProjectMember.project_id)
            .filter(ProjectMember.user_id == current_user.id)
            .subquery()
        )
        query = query.filter(
            Submission.submitter_id == current_user.id,
            Submission.project_id.in_(assigned_ids),
        )
    return query.order_by(Submission.created_at.desc()).all()


@router.get("/submissions/{submission_id}", response_model=SubmissionOut)
def get_submission(
    submission_id: str,
    current_user: User = Depends(require_permission(Permission.SUBMISSION_READ)),
    db: Session = Depends(get_db),
):
    sub = (
        db.query(Submission)
        .filter(
            Submission.id == submission_id,
            Submission.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    get_authorized_project(sub.project_id, current_user, db)
    if current_user.role_name != RoleName.MANAGER.value and sub.submitter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view other developers' submissions")
    return sub
