"""Development-only seed data for RBAC roles, permissions, and sample local accounts."""

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rbac import Permission, RoleName
from app.core.security import hash_password
from app.models.entities import Organization, PermissionModel, Role, User, UserRole


def seed_rbac_and_dev_users(db: Session) -> None:
    """Seed canonical RBAC roles/permissions and clearly labeled development-only accounts."""
    # 1. Seed canonical roles
    role_descriptions = {
        RoleName.MANAGER.value: "Full administrative access across organization workspace",
        RoleName.SENIOR_DEVELOPER.value: "Read + upload access on assigned projects",
        RoleName.JUNIOR_DEVELOPER.value: "Read + upload access on assigned projects",
    }
    role_map = {}
    for name, desc in role_descriptions.items():
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        role_map[name] = role

    # 2. Seed canonical permissions
    for perm in Permission:
        existing = db.query(PermissionModel).filter(PermissionModel.code == perm.value).first()
        if not existing:
            db.add(PermissionModel(code=perm.value, description=f"Permission {perm.value}"))

    # 3. Development-only organization & users (only in development/test environments)
    settings = get_settings()
    if settings.APP_ENV not in {"development", "test"}:
        db.commit()
        return

    org = db.query(Organization).filter(Organization.slug == "acme-engineering-dev").first()
    if not org:
        org = Organization(
            name="Acme Engineering (Dev Seed)",
            slug="acme-engineering-dev",
            retention_days=365,
            settings_json={"seed_data": True, "require_mfa": False},
        )
        db.add(org)
        db.flush()

    dev_accounts = [
        ("manager@techdebt.example.com", "Elena Vance (Dev Seed)", "EMP-001", "Engineering Management", RoleName.MANAGER.value, "Manager@12345"),
        ("senior@techdebt.example.com", "Marcus Chen (Dev Seed)", "EMP-002", "Platform Engineering", RoleName.SENIOR_DEVELOPER.value, "Senior@12345"),
        ("junior@techdebt.example.com", "Aria Patel (Dev Seed)", "EMP-003", "Core Services", RoleName.JUNIOR_DEVELOPER.value, "Junior@12345"),
    ]
    for email, full_name, code, dept, role_name, raw_pw in dev_accounts:
        user = db.query(User).filter(User.organization_id == org.id, User.email == email).first()
        if not user:
            user = User(
                organization_id=org.id,
                email=email,
                password_hash=hash_password(raw_pw),
                full_name=full_name,
                employee_code=code,
                department=dept,
                role_name=role_name,
                is_active=True,
                status="active",
            )
            db.add(user)
            db.flush()
            db.add(
                UserRole(
                    organization_id=org.id,
                    user_id=user.id,
                    role_id=role_map[role_name].id,
                    created_by=user.id,
                )
            )
    db.commit()
