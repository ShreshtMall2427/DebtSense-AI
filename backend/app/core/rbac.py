"""Strict server-side Role-Based Access Control (RBAC) and tenant isolation."""

from enum import Enum
from typing import Dict, Set

from fastapi import Depends, HTTPException, status


class RoleName(str, Enum):
    """Primary enterprise user roles."""

    MANAGER = "manager"
    JUNIOR_DEVELOPER = "junior_developer"
    SENIOR_DEVELOPER = "senior_developer"


class Permission(str, Enum):
    """Granular server-side permissions."""

    # Projects
    PROJECT_READ = "project:read"
    PROJECT_CREATE = "project:create"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"
    PROJECT_ASSIGN = "project:assign"

    # Repositories
    REPO_READ = "repo:read"
    REPO_MANAGE = "repo:manage"
    REPO_SUBMIT = "repo:submit"

    # Analysis & AI
    ANALYSIS_READ = "analysis:read"
    ANALYSIS_TRIGGER = "analysis:trigger"

    # Recommendations & Approvals
    RECOMMENDATION_READ = "recommendation:read"
    RECOMMENDATION_APPROVE = "recommendation:approve"
    RECOMMENDATION_REJECT = "recommendation:reject"

    # Tasks
    TASK_READ = "task:read"
    TASK_CREATE = "task:create"
    TASK_ASSIGN = "task:assign"
    TASK_UPDATE_PROGRESS = "task:update_progress"

    # Uploads / Submissions (append-only versioned)
    SUBMISSION_READ = "submission:read"
    SUBMISSION_UPLOAD = "submission:upload"

    # Users & Admin
    USER_MANAGE = "user:manage"
    ANALYTICS_ORG = "analytics:org"
    ANALYTICS_PROJECT = "analytics:project"
    EXPORT_REPORT = "export:report"
    AUDIT_READ = "audit:read"
    SETTINGS_ORG = "settings:org"


# Strict permission matrix:
# Junior Developers and Senior Developers (Employees) have READ + UPLOAD permissions only.
# They NEVER receive UPDATE, DELETE, APPROVE, REJECT, ASSIGN, or ADMIN permissions on existing records.
ROLE_PERMISSIONS: Dict[RoleName, Set[Permission]] = {
    RoleName.MANAGER: set(Permission),
    RoleName.JUNIOR_DEVELOPER: {
        Permission.PROJECT_READ,
        Permission.REPO_READ,
        Permission.REPO_SUBMIT,
        Permission.ANALYSIS_READ,
        Permission.RECOMMENDATION_READ,
        Permission.TASK_READ,
        Permission.TASK_UPDATE_PROGRESS,
        Permission.SUBMISSION_READ,
        Permission.SUBMISSION_UPLOAD,
        Permission.ANALYTICS_PROJECT,
    },
    RoleName.SENIOR_DEVELOPER: {
        Permission.PROJECT_READ,
        Permission.REPO_READ,
        Permission.REPO_SUBMIT,
        Permission.ANALYSIS_READ,
        Permission.RECOMMENDATION_READ,
        Permission.TASK_READ,
        Permission.TASK_UPDATE_PROGRESS,
        Permission.SUBMISSION_READ,
        Permission.SUBMISSION_UPLOAD,
        Permission.ANALYTICS_PROJECT,
    },
}


def has_permission(role: str, permission: Permission) -> bool:
    """Check whether a role possesses a specific permission."""
    try:
        role_enum = RoleName(role)
    except ValueError:
        return False
    return permission in ROLE_PERMISSIONS.get(role_enum, set())


def require_permission(permission: Permission):
    """FastAPI dependency factory enforcing a permission on the authenticated user."""
    from app.api.deps import get_current_user  # local import avoids circular dependency

    def _checker(current_user=Depends(get_current_user)):
        if not has_permission(current_user.role_name, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: missing permission '{permission.value}'",
            )
        return current_user

    return _checker


def require_manager():
    """FastAPI dependency enforcing Manager role."""
    from app.api.deps import get_current_user

    def _checker(current_user=Depends(get_current_user)):
        if current_user.role_name != RoleName.MANAGER.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Manager role required",
            )
        return current_user

    return _checker
