# TechDebt Intelligence – Enterprise Technical Debt & AI Refactoring Platform

Production-ready enterprise platform combining a **FastAPI + PostgreSQL** backend, a **6-phase Python Technical Debt & AI Refactoring Pipeline**, and a **React Native (TypeScript / Expo)** mobile application for Android and iOS.

## Architecture Overview

```
React Native Mobile App (Android / iOS, TypeScript, Expo)
        │  REST + JWT (SecureStore) + WebSockets
        ▼
FastAPI Backend & API Gateway (/api/v1)
  ├── Argon2id Auth + JWT Access/Refresh Rotation + Optional MFA
  ├── Strict Server-Side RBAC (Manager | Senior Developer | Junior Developer)
  ├── Organization Tenant Isolation + Immutable Audit Logging
  ├── Append-Only Versioned File Storage + PDF/Excel Export
  ▼
PostgreSQL (23 Normalized Tables) + Redis + 6-Phase Python AI Pipeline
  ├── Phase 1: Static Analysis (Radon, Ruff, Vulture, AST Clone Detector)
  ├── Phase 2: Repository Context (GitPython, Call Graph, Test References)
  ├── Phase 3: RAG Retrieval (Historical Debt Knowledge Base / ChromaDB)
  ├── Phase 4: Three-Agent System (Analysis, Priority, Refactor Agents)
  ├── Phase 5: Statistical Evaluation (Spearman, Kendall, P@K, NDCG@10, ROC-AUC)
  └── Phase 6: Refactoring & CI Gate (AST & Security Gate, Isolated Branches)
```

## Strict RBAC Matrix

| Capability | Manager | Senior Developer | Junior Developer |
| :--- | :---: | :---: | :---: |
| Create / Edit / Archive Projects | Yes | No (403) | No (403) |
| Invite & Manage Employees / Roles | Yes | No (403) | No (403) |
| View Assigned Projects & Debt Reports | Yes (All) | Yes (Assigned) | Yes (Assigned) |
| Trigger 6-Phase AI Analysis | Yes | No (403) | No (403) |
| Approve / Reject AI Recommendations | Yes | No (403) | No (403) |
| Create & Assign Tasks | Yes | No (403) | No (403) |
| Update Assigned Task Progress | Yes | Yes | Yes |
| Upload Versioned Submissions (Append-Only) | Yes | Yes | Yes |
| Org-Wide Analytics, PDF/Excel Export, Audit Logs | Yes | No (403) | No (403) |

## Quick Start

### 1. Backend & Pipeline (Local Development)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- OpenAPI / Swagger UI: `http://localhost:8000/api/v1/docs`
- Development-only seed accounts (created automatically when `APP_ENV=development`):
  - **Manager:** `manager@techdebt.example.com` / `Manager@12345`
  - **Senior Developer:** `senior@techdebt.example.com` / `Senior@12345`
  - **Junior Developer:** `junior@techdebt.example.com` / `Junior@12345`

### 2. Run Automated Tests

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Mobile Application (Expo / React Native)

```bash
cd mobile
npm install
npm run typecheck
npx expo start
```

### 4. Production Builds (Android APK/AAB & iOS TestFlight/App Store)

Using Expo Application Services (EAS):
```bash
npm install -g eas-cli
eas build --platform android --profile preview   # Internal APK
eas build --platform android --profile production # Google Play AAB
eas build --platform ios --profile production     # TestFlight / App Store
```

### 5. Docker Compose & Cloud Deployment

```bash
cp .env.example .env
docker compose up --build -d
```

For **AWS** (ECS/Fargate + RDS PostgreSQL + S3), **GCP** (Cloud Run + Cloud SQL + Cloud Storage), or **Azure** (Container Apps + Azure Database for PostgreSQL + Blob Storage), supply production secrets via your cloud secret manager (`SECRET_KEY`, `REFRESH_SECRET_KEY`, `ENCRYPTION_KEY`, `DATABASE_URL`) and run `alembic upgrade head` prior to container startup.
