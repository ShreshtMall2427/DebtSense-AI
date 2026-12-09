"""Normalized PostgreSQL ORM models for TechDebt Intelligence (23 core tables + auth security)."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditMixin:
    """Common enterprise columns for tenant isolation and auditing."""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    created_by: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=True
    )
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False, index=True)


# 1. organizations
class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    retention_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    settings_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 2. users
class User(AuditMixin, Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("organization_id", "email", name="uq_org_user_email"),)

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    employee_code: Mapped[str] = mapped_column(String(50), nullable=False)
    department: Mapped[str] = mapped_column(String(100), default="Engineering", nullable=False)
    role_name: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fcm_token: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    reset_token_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reset_token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# 3. roles
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 4. permissions
class PermissionModel(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


# 5. user_roles
class UserRole(AuditMixin, Base):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)


# 6. projects
class Project(AuditMixin, Base):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    repository_name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    programming_language: Mapped[str] = mapped_column(String(60), default="Python", nullable=False)
    health_indicator: Mapped[str] = mapped_column(String(30), default="healthy", nullable=False)
    technical_debt_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_analysis_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


# 7. project_members
class ProjectMember(AuditMixin, Base):
    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_project_member"),)

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    access_level: Mapped[str] = mapped_column(String(40), default="read_upload", nullable=False)


# 8. repositories
class Repository(AuditMixin, Base):
    __tablename__ = "repositories"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)  # github, gitlab, bitbucket
    repo_url: Mapped[str] = mapped_column(String(512), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(100), default="main", nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_analyzed_commit: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    commit_history_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)


# 9. repository_connections (encrypted credentials never returned to client)
class RepositoryConnection(AuditMixin, Base):
    __tablename__ = "repository_connections"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    repository_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False
    )
    auth_type: Mapped[str] = mapped_column(String(30), default="token", nullable=False)
    encrypted_token: Mapped[str] = mapped_column(Text, nullable=False)


# 10. analysis_runs
class AnalysisRun(AuditMixin, Base):
    __tablename__ = "analysis_runs"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    repository_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("repositories.id", ondelete="SET NULL"), nullable=True
    )
    branch: Mapped[str] = mapped_column(String(100), default="main", nullable=False)
    commit_sha: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    current_phase: Mapped[str] = mapped_column(String(60), default="queued", nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_functions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_complexity_functions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    code_smells: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_code_blocks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dead_code_items: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    maintainability_index: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    cyclomatic_complexity_avg: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    lines_of_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    function_coverage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    test_coverage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    debt_priority_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evaluation_metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ci_gate_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# 11. technical_debt_items
class TechnicalDebtItem(AuditMixin, Base):
    __tablename__ = "technical_debt_items"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    function_name: Mapped[str] = mapped_column(String(200), nullable=False)
    debt_type: Mapped[str] = mapped_column(String(60), nullable=False)  # complexity, smell, clone, dead_code
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # HIGH, MEDIUM, LOW
    priority_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cyclomatic_complexity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    maintainability_index: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    lines_of_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    git_churn_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    test_coverage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    code_snippet: Mapped[str] = mapped_column(Text, default="", nullable=False)


# 12. agent_executions
class AgentExecution(AuditMixin, Base):
    __tablename__ = "agent_executions"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(60), nullable=False)  # analysis_agent, priority_agent, refactor_agent
    provider: Mapped[str] = mapped_column(String(40), default="deterministic", nullable=False)
    input_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


# 13. rag_retrieval_records
class RagRetrievalRecord(AuditMixin, Base):
    __tablename__ = "rag_retrieval_records"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    debt_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("technical_debt_items.id", ondelete="CASCADE"), nullable=False
    )
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    retrieved_examples: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


# 14. refactoring_recommendations
class RefactoringRecommendation(AuditMixin, Base):
    __tablename__ = "refactoring_recommendations"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    debt_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("technical_debt_items.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    expected_benefits: Mapped[str] = mapped_column(Text, nullable=False)
    potential_risks: Mapped[str] = mapped_column(Text, nullable=False)
    implementation_steps: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    original_code: Mapped[str] = mapped_column(Text, default="", nullable=False)
    proposed_patch: Mapped[str] = mapped_column(Text, default="", nullable=False)
    ci_gate_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    isolated_branch: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)


# 15. approval_records (immutable manager decisions)
class ApprovalRecord(AuditMixin, Base):
    __tablename__ = "approval_records"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recommendation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("refactoring_recommendations.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(30), nullable=False)  # approved, rejected, info_requested
    comments: Mapped[str] = mapped_column(Text, default="", nullable=False)


# 16. tasks
class Task(AuditMixin, Base):
    __tablename__ = "tasks"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    debt_item_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("technical_debt_items.id", ondelete="SET NULL"), nullable=True
    )
    recommendation_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("refactoring_recommendations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    progress_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


# 17. task_assignments
class TaskAssignment(AuditMixin, Base):
    __tablename__ = "task_assignments"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assignee_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )


# 18. submissions (append-only versioned submissions)
class Submission(AuditMixin, Base):
    __tablename__ = "submissions"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    review_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    manager_comments: Mapped[str] = mapped_column(Text, default="", nullable=False)


# 19. uploaded_files
class UploadedFile(AuditMixin, Base):
    __tablename__ = "uploaded_files"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    scan_status: Mapped[str] = mapped_column(String(30), default="clean", nullable=False)


# 20. file_versions
class FileVersion(AuditMixin, Base):
    __tablename__ = "file_versions"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_file_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)


# 21. notifications
class Notification(AuditMixin, Base):
    __tablename__ = "notifications"

    project_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    recipient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# 22. audit_logs (immutable)
class AuditLog(AuditMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_org_created", "organization_id", "created_at"),)

    project_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_security_event: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)


# 23. expert_reviews
class ExpertReview(AuditMixin, Base):
    __tablename__ = "expert_reviews"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    analysis_run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False
    )
    debt_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("technical_debt_items.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5 expert severity rating
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


# Supporting Auth Security Tables
class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LoginHistory(Base):
    __tablename__ = "login_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    organization_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class UserInvitation(AuditMixin, Base):
    __tablename__ = "user_invitations"

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role_name: Mapped[str] = mapped_column(String(40), nullable=False)
    department: Mapped[str] = mapped_column(String(100), default="Engineering", nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
