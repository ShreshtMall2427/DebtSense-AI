"""Authentication, token rotation, password reset, MFA, and manager-controlled invitations."""

import hashlib
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.orm import Session

from app.api.deps import bearer_scheme, get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.logging import record_audit_event
from app.core.rbac import RoleName, require_manager
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    generate_reset_token,
    hash_password,
    verify_mfa_code,
    verify_password,
)
from app.models.entities import LoginHistory, RevokedToken, User, UserInvitation
from app.schemas.schemas import (
    AcceptInvitationRequest,
    ForgotPasswordRequest,
    InviteUserRequest,
    LoginRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent", "")[:255]
    user = db.query(User).filter(User.email == payload.email.lower()).first()

    if not user:
        db.add(LoginHistory(email=payload.email.lower(), success=False, failure_reason="unknown_user", ip_address=ip, user_agent=ua))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until.replace(tzinfo=timezone.utc) > now:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Account temporarily locked due to failed logins")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
        db.add(LoginHistory(organization_id=user.organization_id, user_id=user.id, email=user.email, success=False, failure_reason="bad_password", ip_address=ip, user_agent=ua))
        db.commit()
        record_audit_event(db, organization_id=user.organization_id, actor_id=user.id, action="auth.login_failed", resource_type="user", resource_id=user.id, ip_address=ip, is_security_event=True)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if user.mfa_enabled:
        if not payload.mfa_code or not user.mfa_secret or not verify_mfa_code(user.mfa_secret, payload.mfa_code):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Valid MFA code required")

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    db.add(LoginHistory(organization_id=user.organization_id, user_id=user.id, email=user.email, success=True, ip_address=ip, user_agent=ua))
    db.commit()

    access_tok, _, _ = create_access_token(user.id, user.organization_id, user.role_name)
    refresh_tok, _, _ = create_refresh_token(user.id, user.organization_id, user.role_name)
    record_audit_event(db, organization_id=user.organization_id, actor_id=user.id, action="auth.login_success", resource_type="user", resource_id=user.id, ip_address=ip)

    return TokenResponse(
        access_token=access_tok,
        refresh_token=refresh_tok,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = decode_access_token(credentials.credentials)
    jti = payload["jti"]
    exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    if not db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
        db.add(RevokedToken(jti=jti, user_id=current_user.id, expires_at=exp))
        db.commit()
    record_audit_event(db, organization_id=current_user.organization_id, actor_id=current_user.id, action="auth.logout", resource_type="user", resource_id=current_user.id)
    return {"detail": "Logged out successfully"}


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_refresh_token(payload.refresh_token)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    jti = claims.get("jti")
    user_id = claims.get("sub")
    if not jti or not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed refresh token")

    if db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token already rotated/revoked")

    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    exp = datetime.fromtimestamp(claims["exp"], tz=timezone.utc)
    db.add(RevokedToken(jti=jti, user_id=user.id, expires_at=exp))
    db.commit()

    access_tok, _, _ = create_access_token(user.id, user.organization_id, user.role_name)
    new_refresh_tok, _, _ = create_refresh_token(user.id, user.organization_id, user.role_name)
    return TokenResponse(
        access_token=access_tok,
        refresh_token=new_refresh_tok,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user:
        raw_token = generate_reset_token()
        user.reset_token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()
        record_audit_event(db, organization_id=user.organization_id, actor_id=user.id, action="auth.password_reset_requested", resource_type="user", resource_id=user.id, is_security_event=True)
    # Always return generic message to prevent email enumeration
    return {"detail": "If an account exists for this email, password reset instructions have been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    user = db.query(User).filter(User.reset_token_hash == token_hash).first()
    if not user or not user.reset_token_expires_at or user.reset_token_expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.commit()
    record_audit_event(db, organization_id=user.organization_id, actor_id=user.id, action="auth.password_reset_completed", resource_type="user", resource_id=user.id, is_security_event=True)
    return {"detail": "Password has been reset successfully"}


@router.post("/invitations", status_code=status.HTTP_201_CREATED)
def invite_employee(
    payload: InviteUserRequest,
    manager: User = Depends(require_manager()),
    db: Session = Depends(get_db),
):
    """Manager-controlled employee invitation. Users cannot self-assign privileged roles."""
    existing = db.query(User).filter(User.organization_id == manager.organization_id, User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists in organization")

    raw_token = generate_reset_token()
    inv = UserInvitation(
        organization_id=manager.organization_id,
        email=payload.email.lower(),
        role_name=payload.role_name,
        department=payload.department,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=3),
        created_by=manager.id,
        status="pending",
    )
    db.add(inv)
    db.commit()
    record_audit_event(db, organization_id=manager.organization_id, actor_id=manager.id, action="user.invited", resource_type="user_invitation", resource_id=inv.id, details={"email": payload.email.lower(), "role": payload.role_name})
    return {"invitation_id": inv.id, "email": inv.email, "role_name": inv.role_name, "invitation_token": raw_token}


@router.post("/invitations/accept", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def accept_invitation(payload: AcceptInvitationRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    inv = db.query(UserInvitation).filter(UserInvitation.token_hash == token_hash, UserInvitation.accepted_at.is_(None)).first()
    if not inv or inv.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired invitation")

    user = User(
        organization_id=inv.organization_id,
        email=inv.email,
        password_hash=hash_password(payload.password),
        full_name=inv.email.split("@")[0],
        employee_code=f"EMP-{inv.id[:6].upper()}",
        department=inv.department,
        role_name=inv.role_name,
        is_active=True,
        created_by=inv.created_by,
        status="active",
    )
    inv.accepted_at = now
    inv.status = "accepted"
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/login-history")
def get_login_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(LoginHistory).filter(LoginHistory.organization_id == current_user.organization_id)
    if current_user.role_name != RoleName.MANAGER.value:
        query = query.filter(LoginHistory.user_id == current_user.id)
    rows: List[LoginHistory] = query.order_by(LoginHistory.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "email": r.email,
            "success": r.success,
            "failure_reason": r.failure_reason,
            "ip_address": r.ip_address,
            "created_at": r.created_at,
        }
        for r in rows
    ]
