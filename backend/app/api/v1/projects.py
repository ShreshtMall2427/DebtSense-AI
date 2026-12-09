"""Project management endpoints with strict server-side RBAC and tenant isolation."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_current_user
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import Permission, RoleName, require_manager, require_permission
from app.models.entities import Project, ProjectMember, User
from app.schemas.schemas import (
    ProjectAssignMemberRequest,
    ProjectCreateRequest,
    ProjectOut,
    ProjectUpdateRequest,
    UserOut,
)
from app.services.notification_service import create_notification

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectOut])
def list_projects(
    current_user: User = Depends(require_permission(Permission.PROJECT_READ)),
    db: Session = Depends(get_db),
):
    """Managers see all org projects; Junior/Senior developers see only assigned projects."""
    query = db.query(Project).filter(
        Project.organization_id == current_user.organization_id,
        Project.is_archived == False,  # noqa: E712
    )
    if current_user.role_name != RoleName.MANAGER.value:
        assigned_ids = (
            db.query(ProjectMember.project_id)
            .filter(
                ProjectMember.user_id == current_user.id,
                ProjectMember.organization_id == current_user.organization_id,
            )
            .subquery()
        )
        query = query.filter(Project.id.in_(assigned_ids))
    return query.order_by(Project.created_at.desc()).all()


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: str,
    current_user: User = Depends(require_permission(Permission.PROJECT_READ)),
    db: Session = Depends(get_db),
):
    return get_authorized_project(project_id, current_user, db)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    project = Project(
        organization_id=manager.organization_id,
        name=payload.name,
        repository_name=payload.repository_name,
        description=payload.description,
        programming_language=payload.programming_language,
        created_by=manager.id,
        status="active",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="project.created",
        resource_type="project",
        resource_id=project.id,
        project_id=project.id,
    )
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, manager, db)
    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    if payload.programming_language is not None:
        project.programming_language = payload.programming_language
    if payload.status is not None:
        project.status = payload.status
    db.commit()
    db.refresh(project)
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="project.updated",
        resource_type="project",
        resource_id=project.id,
        project_id=project.id,
    )
    return project


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
def archive_project(
    project_id: str,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, manager, db)
    project.is_archived = True
    project.status = "archived"
    db.commit()
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="project.archived",
        resource_type="project",
        resource_id=project.id,
        project_id=project.id,
    )
    return {"detail": "Project archived"}


@router.post("/{project_id}/members", status_code=status.HTTP_201_CREATED)
def assign_project_member(
    project_id: str,
    payload: ProjectAssignMemberRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, manager, db)
    target_user = (
        db.query(User)
        .filter(User.id == payload.user_id, User.organization_id == manager.organization_id)
        .first()
    )
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found in organization")

    existing = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == target_user.id)
        .first()
    )
    if not existing:
        db.add(
            ProjectMember(
                organization_id=manager.organization_id,
                project_id=project.id,
                user_id=target_user.id,
                access_level="full" if target_user.role_name == RoleName.MANAGER.value else "read_upload",
                created_by=manager.id,
            )
        )
        db.commit()
        create_notification(
            db,
            organization_id=manager.organization_id,
            recipient_id=target_user.id,
            project_id=project.id,
            event_type="project_assigned",
            title=f"Assigned to project: {project.name}",
            message=f"You have been assigned to {project.name} ({project.repository_name}).",
            created_by=manager.id,
        )
        record_audit_event(
            db,
            organization_id=manager.organization_id,
            actor_id=manager.id,
            action="project.member_assigned",
            resource_type="project_member",
            resource_id=target_user.id,
            project_id=project.id,
        )
    return {"detail": "Member assigned", "project_id": project.id, "user_id": target_user.id}


@router.get("/{project_id}/members", response_model=List[UserOut])
def list_project_members(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, current_user, db)
    member_ids = (
        db.query(ProjectMember.user_id)
        .filter(ProjectMember.project_id == project.id)
        .subquery()
    )
    return db.query(User).filter(User.id.in_(member_ids)).all()
