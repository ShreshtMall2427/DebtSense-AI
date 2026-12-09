"""Task management endpoints with strict Manager assignment vs Developer progress-update rules."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import Permission, RoleName, require_manager, require_permission
from app.models.entities import Task, TaskAssignment, User
from app.schemas.schemas import TaskCreateRequest, TaskOut, TaskStatusUpdateRequest
from app.services.notification_service import create_notification

router = APIRouter(prefix="/tasks", tags=["Tasks"])

DEVELOPER_ALLOWED_STATUSES = {"In Progress", "Submitted for Review"}


@router.get("", response_model=List[TaskOut])
def list_tasks(
    current_user: User = Depends(require_permission(Permission.TASK_READ)),
    db: Session = Depends(get_db),
):
    query = db.query(Task).filter(Task.organization_id == current_user.organization_id)
    if current_user.role_name != RoleName.MANAGER.value:
        assigned_task_ids = (
            db.query(TaskAssignment.task_id)
            .filter(TaskAssignment.assignee_id == current_user.id)
            .subquery()
        )
        query = query.filter(Task.id.in_(assigned_task_ids))
    return query.order_by(Task.created_at.desc()).all()


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreateRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: create and assign a refactoring task."""
    project = get_authorized_project(payload.project_id, manager, db)
    assignee = (
        db.query(User)
        .filter(User.id == payload.assigned_developer_id, User.organization_id == manager.organization_id)
        .first()
    )
    if not assignee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned developer not found")

    task = Task(
        organization_id=manager.organization_id,
        project_id=project.id,
        debt_item_id=payload.debt_item_id,
        recommendation_id=payload.recommendation_id,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        due_date=payload.due_date,
        created_by=manager.id,
        status="Assigned",
    )
    db.add(task)
    db.flush()

    db.add(
        TaskAssignment(
            organization_id=manager.organization_id,
            project_id=project.id,
            task_id=task.id,
            assignee_id=assignee.id,
            assigned_by=manager.id,
            created_by=manager.id,
            status="active",
        )
    )
    db.commit()
    db.refresh(task)

    create_notification(
        db,
        organization_id=manager.organization_id,
        recipient_id=assignee.id,
        project_id=project.id,
        event_type="task_assigned",
        title=f"New task assigned: {task.title}",
        message=f"Priority: {task.priority} on project {project.name}.",
        created_by=manager.id,
    )
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="task.created",
        resource_type="task",
        resource_id=task.id,
        project_id=project.id,
        details={"assignee_id": assignee.id},
    )
    return task


@router.patch("/{task_id}/status", response_model=TaskOut)
def update_task_status(
    task_id: str,
    payload: TaskStatusUpdateRequest,
    current_user: User = Depends(require_permission(Permission.TASK_UPDATE_PROGRESS)),
    db: Session = Depends(get_db),
):
    task = (
        db.query(Task)
        .filter(Task.id == task_id, Task.organization_id == current_user.organization_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if current_user.role_name != RoleName.MANAGER.value:
        assignment = (
            db.query(TaskAssignment)
            .filter(TaskAssignment.task_id == task.id, TaskAssignment.assignee_id == current_user.id)
            .first()
        )
        if not assignment:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Task is not assigned to you")
        if payload.status not in DEVELOPER_ALLOWED_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Developers can only set status to 'In Progress' or 'Submitted for Review'",
            )

    task.status = payload.status
    if payload.progress_notes is not None:
        task.progress_notes = payload.progress_notes
    db.commit()
    db.refresh(task)
    record_audit_event(
        db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="task.status_updated",
        resource_type="task",
        resource_id=task.id,
        project_id=task.project_id,
        details={"status": payload.status},
    )
    return task
