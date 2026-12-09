"""Repository integration endpoints (GitHub, GitLab, Bitbucket) with encrypted token storage."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import Permission, require_permission
from app.core.security import encrypt_secret
from app.models.entities import Repository, RepositoryConnection, User
from app.schemas.schemas import RepositoryCreateRequest, RepositoryOut

router = APIRouter(prefix="/projects/{project_id}/repositories", tags=["Repositories"])


@router.get("", response_model=List[RepositoryOut])
def list_repositories(
    project_id: str,
    current_user: User = Depends(require_permission(Permission.REPO_READ)),
    db: Session = Depends(get_db),
):
    project = get_authorized_project(project_id, current_user, db)
    return (
        db.query(Repository)
        .filter(Repository.project_id == project.id, Repository.organization_id == current_user.organization_id)
        .order_by(Repository.created_at.desc())
        .all()
    )


@router.post("", response_model=RepositoryOut, status_code=status.HTTP_201_CREATED)
def connect_repository(
    project_id: str,
    payload: RepositoryCreateRequest,
    current_user: User = Depends(require_permission(Permission.REPO_SUBMIT)),
    db: Session = Depends(get_db),
):
    """Connect a GitHub, GitLab, or Bitbucket repository. Credentials are encrypted and never returned."""
    project = get_authorized_project(project_id, current_user, db)
    repo = Repository(
        organization_id=current_user.organization_id,
        project_id=project.id,
        provider=payload.provider,
        repo_url=payload.repo_url,
        default_branch=payload.default_branch,
        is_private=payload.is_private,
        created_by=current_user.id,
        status="connected",
    )
    db.add(repo)
    db.flush()

    if payload.access_token:
        conn = RepositoryConnection(
            organization_id=current_user.organization_id,
            project_id=project.id,
            repository_id=repo.id,
            auth_type="token",
            encrypted_token=encrypt_secret(payload.access_token),
            created_by=current_user.id,
            status="active",
        )
        db.add(conn)

    db.commit()
    db.refresh(repo)
    record_audit_event(
        db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="repository.connected",
        resource_type="repository",
        resource_id=repo.id,
        project_id=project.id,
        details={"provider": payload.provider, "is_private": payload.is_private},
    )
    return repo
