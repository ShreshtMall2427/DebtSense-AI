"""User profile and Manager-only employee management endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import require_manager
from app.models.entities import User
from app.schemas.schemas import ProfileUpdateRequest, RoleUpdateRequest, UserOut

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=List[UserOut])
def list_organization_users(
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: list all users in the organization."""
    return (
        db.query(User)
        .filter(User.organization_id == manager.organization_id)
        .order_by(User.created_at.desc())
        .all()
    )


@router.get("/me", response_model=UserOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Users can update permitted personal profile fields only (never role or status)."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.department is not None:
        current_user.department = payload.department
    if payload.fcm_token is not None:
        current_user.fcm_token = payload.fcm_token
    db.commit()
    db.refresh(current_user)
    return current_user


@router.patch("/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: RoleUpdateRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: change an employee's role within the organization."""
    target = (
        db.query(User)
        .filter(User.id == user_id, User.organization_id == manager.organization_id)
        .first()
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    old_role = target.role_name
    target.role_name = payload.role_name
    db.commit()
    db.refresh(target)
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="user.role_updated",
        resource_type="user",
        resource_id=target.id,
        details={"old_role": old_role, "new_role": payload.role_name},
        is_security_event=True,
    )
    return target


@router.patch("/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: str,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-only: deactivate an employee account."""
    if user_id == manager.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account")
    target = (
        db.query(User)
        .filter(User.id == user_id, User.organization_id == manager.organization_id)
        .first()
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    target.is_active = False
    target.status = "deactivated"
    db.commit()
    db.refresh(target)
    record_audit_event(
        db,
        organization_id=manager.organization_id,
        actor_id=manager.id,
        action="user.deactivated",
        resource_type="user",
        resource_id=target.id,
        is_security_event=True,
    )
    return target
