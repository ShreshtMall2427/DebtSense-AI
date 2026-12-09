"""Pydantic v2 request and response schemas for TechDebt Intelligence."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)
    mfa_code: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserOut"


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=10)


class InviteUserRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    employee_code: str = Field(min_length=2, max_length=50)
    department: str = "Engineering"
    role_name: str = Field(pattern="^(manager|junior_developer|senior_developer)$")


class AcceptInvitationRequest(BaseModel):
    token: str
    password: str = Field(min_length=10)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    email: str
    full_name: str
    employee_code: str
    department: str
    role_name: str
    is_active: bool
    mfa_enabled: bool
    last_login_at: Optional[datetime] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    fcm_token: Optional[str] = None


class RoleUpdateRequest(BaseModel):
    role_name: str = Field(pattern="^(manager|junior_developer|senior_developer)$")


# --- Projects ---
class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    repository_name: str = Field(min_length=2, max_length=160)
    description: str = ""
    programming_language: str = "Python"


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = None
    programming_language: Optional[str] = None
    status: Optional[str] = None


class ProjectAssignMemberRequest(BaseModel):
    user_id: str


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    repository_name: str
    description: str
    programming_language: str
    health_indicator: str
    technical_debt_score: float
    last_analysis_at: Optional[datetime] = None
    status: str
    created_at: datetime


# --- Repositories ---
class RepositoryCreateRequest(BaseModel):
    provider: str = Field(pattern="^(github|gitlab|bitbucket)$")
    repo_url: str = Field(min_length=8, max_length=512)
    default_branch: str = "main"
    is_private: bool = False
    access_token: Optional[str] = None  # Encrypted server-side, never returned


class RepositoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    provider: str
    repo_url: str
    default_branch: str
    is_private: bool
    last_analyzed_commit: Optional[str] = None
    commit_history_json: List[Dict[str, Any]]
    status: str
    created_at: datetime


# --- Analysis & Recommendations ---
class TriggerAnalysisRequest(BaseModel):
    branch: str = "main"
    local_repo_path: Optional[str] = None


class AnalysisRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    branch: str
    commit_sha: Optional[str] = None
    current_phase: str
    progress_percent: int
    total_functions: int
    high_complexity_functions: int
    code_smells: int
    duplicate_code_blocks: int
    dead_code_items: int
    maintainability_index: float
    cyclomatic_complexity_avg: float
    lines_of_code: int
    function_coverage: float
    test_coverage: float
    debt_priority_score: float
    evaluation_metrics_json: Dict[str, Any]
    ci_gate_passed: Optional[bool] = None
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None


class DebtItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    analysis_run_id: str
    file_path: str
    function_name: str
    debt_type: str
    severity: str
    priority_score: float
    cyclomatic_complexity: int
    maintainability_index: float
    lines_of_code: int
    git_churn_count: int
    test_coverage: float
    description: str
    code_snippet: str


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    debt_item_id: str
    title: str
    rationale: str
    expected_benefits: str
    potential_risks: str
    implementation_steps: List[str]
    original_code: str
    proposed_patch: str
    ci_gate_status: str
    isolated_branch: Optional[str] = None
    is_ai_generated: bool
    approval_status: str
    created_at: datetime


class ApprovalActionRequest(BaseModel):
    comments: str = ""


# --- Tasks ---
class TaskCreateRequest(BaseModel):
    project_id: str
    title: str = Field(min_length=3, max_length=240)
    description: str = ""
    priority: str = Field(default="MEDIUM", pattern="^(HIGH|MEDIUM|LOW)$")
    assigned_developer_id: str
    debt_item_id: Optional[str] = None
    recommendation_id: Optional[str] = None
    due_date: Optional[datetime] = None


class TaskStatusUpdateRequest(BaseModel):
    status: str = Field(
        pattern="^(Pending|Assigned|In Progress|Submitted for Review|Approved|Rejected|Completed)$"
    )
    progress_notes: Optional[str] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    debt_item_id: Optional[str] = None
    recommendation_id: Optional[str] = None
    title: str
    description: str
    priority: str
    due_date: Optional[datetime] = None
    status: str
    progress_notes: str
    created_at: datetime


# --- Submissions ---
class SubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    submitter_id: str
    category: str
    title: str
    description: str
    version_number: int
    review_status: str
    manager_comments: str
    created_at: datetime


# --- Notifications & Audit ---
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str] = None
    event_type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    created_by: Optional[str] = None
    project_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Dict[str, Any]
    ip_address: Optional[str] = None
    is_security_event: bool
    created_at: datetime
