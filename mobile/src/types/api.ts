export type UserRole = 'manager' | 'junior_developer' | 'senior_developer';

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  employee_code: string;
  department: string;
  role_name: UserRole;
  is_active: boolean;
  mfa_enabled: boolean;
  last_login_at?: string | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Project {
  id: string;
  organization_id: string;
  name: string;
  repository_name: string;
  description: string;
  programming_language: string;
  health_indicator: 'healthy' | 'warning' | 'critical' | string;
  technical_debt_score: number;
  last_analysis_at?: string | null;
  status: string;
  created_at: string;
}

export interface Repository {
  id: string;
  project_id: string;
  provider: 'github' | 'gitlab' | 'bitbucket';
  repo_url: string;
  default_branch: string;
  is_private: boolean;
  last_analyzed_commit?: string | null;
  commit_history_json: Array<Record<string, string>>;
  status: string;
  created_at: string;
}

export interface AnalysisRun {
  id: string;
  project_id: string;
  branch: string;
  commit_sha?: string | null;
  current_phase: string;
  progress_percent: number;
  total_functions: number;
  high_complexity_functions: number;
  code_smells: number;
  duplicate_code_blocks: number;
  dead_code_items: number;
  maintainability_index: number;
  cyclomatic_complexity_avg: number;
  lines_of_code: number;
  function_coverage: number;
  test_coverage: number;
  debt_priority_score: number;
  evaluation_metrics_json: Record<string, unknown>;
  ci_gate_passed?: boolean | null;
  status: string;
  created_at: string;
  completed_at?: string | null;
}

export interface DebtItem {
  id: string;
  project_id: string;
  analysis_run_id: string;
  file_path: string;
  function_name: string;
  debt_type: string;
  severity: 'HIGH' | 'MEDIUM' | 'LOW';
  priority_score: number;
  cyclomatic_complexity: number;
  maintainability_index: number;
  lines_of_code: number;
  git_churn_count: number;
  test_coverage: number;
  description: string;
  code_snippet: string;
}

export interface Recommendation {
  id: string;
  project_id: string;
  debt_item_id: string;
  title: string;
  rationale: string;
  expected_benefits: string;
  potential_risks: string;
  implementation_steps: string[];
  original_code: string;
  proposed_patch: string;
  ci_gate_status: string;
  isolated_branch?: string | null;
  is_ai_generated: boolean;
  approval_status: 'pending' | 'approved' | 'rejected' | 'info_requested';
  created_at: string;
}

export interface TaskItem {
  id: string;
  project_id: string;
  debt_item_id?: string | null;
  recommendation_id?: string | null;
  title: string;
  description: string;
  priority: 'HIGH' | 'MEDIUM' | 'LOW';
  due_date?: string | null;
  status: string;
  progress_notes: string;
  created_at: string;
}

export interface SubmissionItem {
  id: string;
  project_id: string;
  submitter_id: string;
  category: string;
  title: string;
  description: string;
  version_number: number;
  review_status: string;
  manager_comments: string;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  project_id?: string | null;
  event_type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface OrgAnalytics {
  total_projects: number;
  active_projects: number;
  total_debt_items: number;
  high_priority_debt: number;
  medium_priority_debt: number;
  low_priority_debt: number;
  pending_approvals: number;
  approved_recommendations: number;
  active_tasks: number;
  completed_tasks: number;
  project_health: Array<{
    project_id: string;
    name: string;
    health: string;
    debt_score: number;
  }>;
  debt_trends: Array<{
    run_id: string;
    date: string;
    debt_score: number;
    maintainability_index: number;
  }>;
}
