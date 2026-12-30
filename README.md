# CodeGuardian AI — Intelligent Code Review & Optimization Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.2-61DAFB.svg?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF.svg?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC.svg?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Monaco Editor](https://img.shields.io/badge/Monaco_Editor-VS_Code-007ACC.svg?style=flat&logo=visual-studio-code&logoColor=white)](https://microsoft.github.io/monaco-editor/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-1.5_Flash-4285F4.svg?style=flat&logo=google&logoColor=white)](https://aistudio.google.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Motor_Async-47A248.svg?style=flat&logo=mongodb&logoColor=white)](https://www.mongodb.com)
[![ReportLab](https://img.shields.io/badge/PDF_Engine-ReportLab-D32F2F.svg?style=flat)](https://www.reportlab.com)
[![Tests](https://img.shields.io/badge/Tests-29_Passing-brightgreen.svg?style=flat)](file:///backend/tests)
[![Live App](https://img.shields.io/badge/Live_App-Vercel-000000.svg?style=flat&logo=vercel&logoColor=white)](https://code-guardian-ai-kappa.vercel.app)

> An enterprise-grade, AI-driven code review & repository auditing platform combining **deterministic AST/compiler static analyzers** (Ruff, Pylint, Bandit, ESLint + React/Hooks, `javac`, `gcc`/`g++`, plus optional PMD, SpotBugs, Cppcheck, and Clang-Tidy adapters), **cyclomatic complexity & duplicate code metrics**, **GitHub repository analysis & commit comparison**, and **Google Gemini AI reasoning** to detect logic bugs, security vulnerabilities (OWASP/CWE), calculate explainable 0–100 quality scorecards, generate actionable AI remediation prompts, and export PDF audit reports.

### Live Deployment
- **Frontend Web App (Vercel):** [https://code-guardian-ai-kappa.vercel.app](https://code-guardian-ai-kappa.vercel.app)
- **Backend API (Render):** [https://codeguardianai-345s.onrender.com](https://codeguardianai-345s.onrender.com)
- **Swagger API Docs:** [https://codeguardianai-345s.onrender.com/docs](https://codeguardianai-345s.onrender.com/docs)
- **API Health Probe:** [https://codeguardianai-345s.onrender.com/api/v1/health](https://codeguardianai-345s.onrender.com/api/v1/health)

### Supported Project Types (Auto-Detected & Selectable)
1. **Java** (`javac -Xlint:all`, PMD/SpotBugs adapters, Java security & bug rules)
2. **Python** (`ast`, Ruff, Pylint, Bandit)
3. **JavaScript** (`node -c`, ESLint, JS security/quality rules)
4. **React.js** (ESLint `react` & `react-hooks`, JSX XSS, render-loop, & key/state checks)
5. **Node.js** (Command injection, path traversal, blocking sync I/O, Express middleware rules)
6. **C** (`gcc -fsyntax-only -Wall -Wextra`, Cppcheck/Clang-Tidy adapters, buffer/format/heap checks)
7. **C++** (`g++ -std=c++17 -fsyntax-only -Wall -Wextra`, Cppcheck/Clang-Tidy adapters, RAII checks)
8. **MERN Stack** (Cross-stack MongoDB/Mongoose + Express.js + React.js + Node.js analyzer)

### Key Platform Capabilities
- **AI Improvement Prompt Generator:** Automatically generates a structured, copy-ready remediation prompt at the top of every GitHub repository audit from its pillar scores, complexity/duplication metrics, prioritized recommendations, and top file-wise findings.
- **Unified Developer Dashboard & Tabbed History:** The Dashboard aggregates both code snippet reviews and GitHub repository scans (KPIs, quality distribution, tech-stack breakdown, and recent scans), paired with a tabbed **Review History** (`/history`) combining snippet audits and GitHub scan history (`?tab=github`).
- **Downloadable PDF Audit Reports:** Vector ReportLab PDF exports for both snippet reviews (`/api/v1/reviews/{id}/pdf`) and full GitHub repository analyses (`/api/v1/github/analyses/{id}/pdf`).
- **Responsive & Safe UX:** Mobile/tablet drawer navigation, adaptive Monaco code/diff editors, user-friendly error formatting, and Sign Out confirmation modal.

---

## 1. System Architecture & High-Level Design

CodeGuardian AI employs a **Hybrid Multi-Stage Review Pipeline**. Instead of naively sending raw code to a Large Language Model (which can hallucinate syntax errors and miss style rules), the system processes code through deterministic linters first, then supplies those findings to Gemini as structured context.

```mermaid
flowchart TD
    subgraph FrontendClient["Frontend Client (React 18 + Vite + Tailwind)"]
        UI[Monaco Code Editor & Developer Dashboard]
        AuthC[Auth Context & JWT Interceptor]
        DiffV[Monaco Side-by-Side Diff Editor]
    end

    subgraph APIGateway["FastAPI Backend Gateway"]
        FastAPI[FastAPI Application]
        JWTAuth[JWT & RBAC Security Layer]
        RateLimit[SlowAPI Rate Limiter]
        Val[Pydantic V2 Input Sanitizer]
    end

    subgraph ReviewPipeline["Hybrid Review Engine"]
        StaticEngine[Static Analyzer Runner]
        Ruff["Python: Ruff 0.17 / AST"]
        NodeSyntax["JavaScript: Node.js AST"]
        JavaSyntax["Java: Structural Delimiters"]
        CppSyntax["C/C++: Memory Safety Rules"]
        
        Gemini[Google Gemini 1.5 Flash API]
        Scorer[Explainable Quality Scorer]
        PDFService[ReportLab PDF Engine]
    end

    subgraph StorageLayer["Data & Cloud Layer"]
        MongoDB[(MongoDB / Motor Async)]
    end

    UI -->|REST + Bearer Token| FastAPI
    FastAPI --> JWTAuth
    JWTAuth --> RateLimit
    RateLimit --> Val
    Val --> StaticEngine

    StaticEngine --> Ruff
    StaticEngine --> NodeSyntax
    StaticEngine --> JavaSyntax
    StaticEngine --> CppSyntax

    StaticEngine -->|Confirmed Deterministic Diagnostics| Gemini
    Gemini -->|Structured JSON Response| Scorer
    StaticEngine --> Scorer

    Scorer -->|Persist Review & Findings| MongoDB
    Scorer -->|Stream Binary PDF Report| PDFService
    PDFService --> UI
    Scorer -->|Aggregated Review Result| UI
```

---

## 2. Technology Stack

| Domain | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 18, Vite | High-performance Single Page Application (SPA) |
| **Styling** | Tailwind CSS | Modern VS Code-inspired dark developer theme |
| **Code Editor** | Monaco Editor (`@monaco-editor/react`) | VS Code editing experience with syntax highlighting & side-by-side diffs |
| **Visualizations** | Recharts, Lucide Icons | Responsive SVG charts for quality score distribution and language metrics |
| **Backend** | Python 3.11, FastAPI | High-concurrency ASGI REST API framework |
| **Validation** | Pydantic V2, Pydantic-Settings | Rust-powered schema validation and type-safe environment configurations |
| **AI Reasoning** | Google GenAI SDK (`gemini-1.5-flash`) | Structured JSON generation for algorithmic analysis & refactoring |
| **Database** | MongoDB with Motor | Non-blocking asynchronous document store |
| **Authentication** | Bcrypt (12 rounds), PyJWT | Cryptographic password hashing and 24-hour stateless access tokens |
| **Static Analysis** | Ruff, Node.js AST, Compiler Parsers | Microsecond deterministic linting with 100% zero hallucinations |
| **PDF Reporting** | ReportLab 5.1 | Dynamic vector PDF audit reports streamed directly to browser |

---

## 3. Explainable Code Quality Scoring Model

Rather than a black-box AI number, CodeGuardian AI calculates an objective score $Q \in [0, 100]$ across **5 software pillars**:

$$Q = \sum_{p \in \text{Pillars}} \left( w_p \times S_p \right)$$

### Pillar Weightings:
- **Correctness (25%):** Penalized by syntax errors, runtime exceptions, and logic bugs.
- **Security (25%):** Penalized by hardcoded credentials, buffer overflows, and injection flaws.
- **Performance (20%):** Penalized by quadratic nested loops ($O(N^2)$) and resource leaks.
- **Maintainability (15%):** Penalized by dead code, unhandled exceptions, and raw pointers.
- **Readability (15%):** Penalized by legacy syntax (`var`), missing types, and style violations.

### Severity Deductions:
- `CRITICAL`: $-20$ points
- `MAJOR`: $-10$ points
- `MINOR`: $-4$ points
- `INFO`: $-1$ point

> **Transparency Note:** Confirmed static analyzer findings carry $1.0\times$ penalty weight, while inferential AI findings carry $0.85\times$ weight.

---

## 4. Quick Start & Setup Guide

### Prerequisites
- **Python 3.11+** installed
- **Node.js v18+** and **npm** installed
- **MongoDB** (Local `mongod` or free cloud [MongoDB Atlas](https://www.mongodb.com/atlas))

---

### Step 1: Clone Repository
```powershell
git clone https://github.com/shripad-adam/CodeGuardianAI.git
cd CodeGuardianAI
```

---

### Step 2: Configure Backend Environment
Create `backend/.env` (or copy from `backend/.env.example`):
```powershell
cp backend/.env.example backend/.env
```
Ensure your configuration has:
```env
APP_NAME="CodeGuardian AI"
APP_ENV="development"
DEBUG=True
PORT=8000
HOST="0.0.0.0"

# CORS
ALLOWED_ORIGINS="http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

# Database (Local MongoDB or MongoDB Atlas URI)
MONGODB_URI="mongodb://localhost:27017"
MONGODB_DB_NAME="codeguardian_ai"

# Security & JWT
JWT_SECRET_KEY="codeguardian_super_secret_jwt_key_for_dev_viva_2026_cse"
JWT_ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# AI Configuration (Optional: get key from https://aistudio.google.com/)
GEMINI_API_KEY=""
GEMINI_MODEL="gemini-3.5-flash-lite"

# GitHub Repository Integration (Personal Access Token encrypted at rest)
GITHUB_TOKEN_ENCRYPTION_KEY=""

# Repository Guardrails
MAX_REPO_FILES=120
MAX_REPO_FILE_SIZE_BYTES=250000
MAX_REPO_TOTAL_BYTES=12000000

# Optional External Static Tool Paths
PMD_PATH=""
SPOTBUGS_PATH=""
CPPCHECK_PATH=""
CLANG_TIDY_PATH=""
ESLINT_PATH=""

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
```

> **Note:** Also run `npm install --prefix backend/tools/eslint` if setting up ESLint on a fresh clone, and `pip install -r backend/requirements.txt` for Ruff, Pylint, Bandit, and Cryptography.

---

### Step 3: Run the FastAPI Backend Server
```powershell
# From the project root:
.\backend\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```
- **API URL:** `http://127.0.0.1:8000`
- **Swagger Documentation:** [`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs)
- **Health Check Probe:** [`http://127.0.0.1:8000/api/v1/health`](http://127.0.0.1:8000/api/v1/health)

---

### Step 4: Run the React Frontend Application
Open a second terminal window:
```powershell
cd frontend
npm install
npm run dev
```
- **Frontend App URL:** [`http://localhost:5173`](http://localhost:5173)

---

### Step 5: Run Automated Tests
```powershell
.\backend\venv\Scripts\pytest -v backend\tests
```
**Test Results:** **29 passed (100% test pass rate).**

---

## 5. REST API Endpoint Catalog

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register new developer account with bcrypt hash |
| `POST` | `/api/v1/auth/login` | Public | Authenticate user and issue JWT access token |
| `GET` | `/api/v1/auth/me` | User | Get authenticated user profile |
| `PUT` | `/api/v1/users/profile` | User | Update user full name and preferred audit language |
| `POST` | `/api/v1/users/change-password` | User | Secure password change verification |
| `POST` | `/api/v1/reviews` | User | **Core Pipeline:** Run static + AI review & score |
| `GET` | `/api/v1/reviews` | User | Paginated review history with language filtering |
| `GET` | `/api/v1/reviews/{id}` | User | Full review findings report & score breakdown |
| `GET` | `/api/v1/reviews/{id}/optimized`| User | Get original vs refactored code diff |
| `GET` | `/api/v1/reviews/{id}/pdf` | User | Stream downloadable ReportLab PDF audit report |
| `DELETE`| `/api/v1/reviews/{id}` | User | Delete review and cascade delete child records |
| `DELETE`| `/api/v1/reviews` | User | Delete all reviews for current user |
| `GET` | `/api/v1/analytics/dashboard` | User | Aggregated KPI stats, score distribution & language charts |
| `GET` | `/api/v1/github/status` | User | Check GitHub PAT connection status |
| `POST` | `/api/v1/github/auth/pat` | User | Verify & securely store encrypted GitHub PAT |
| `DELETE` | `/api/v1/github/disconnect` | User | Disconnect GitHub and purge stored token |
| `GET` | `/api/v1/github/repos` | User | List user's accessible GitHub repositories |
| `GET` | `/api/v1/github/repos/{owner}/{repo}/branches` | User | List repository branches & commit SHAs |
| `GET` | `/api/v1/github/repos/{owner}/{repo}/details` | User | Inspect languages, structure, frameworks & detected project type |
| `POST` | `/api/v1/github/analyze` | User | Multi-file repository scan (static, metrics, AI & scoring) |
| `GET` | `/api/v1/github/analyses` | User | Paginated repository scan history |
| `GET` | `/api/v1/github/analyses/{id}` | User | Detailed file-wise & repository-level scan report |
| `GET` | `/api/v1/github/analyses/{id}/pdf` | User | Stream downloadable ReportLab PDF repository audit report |
| `DELETE` | `/api/v1/github/analyses/{id}` | User | Delete a saved repository scan report |
| `GET` | `/api/v1/github/compare` | User | Compare two commit analyses (score deltas & issue diffs) |
| `GET` | `/api/v1/health` | Public | Healthcheck probing MongoDB connectivity |

---

## 6. Viva & Academic Examination Defense Topics

To help you ace your final-year Computer Science engineering project defense:

1. **Why FastAPI instead of Django or Flask?**
   - FastAPI is built natively on Python's asynchronous event loop (`asyncio`/`uvicorn`). Code review pipelines perform concurrent I/O (running child linter subprocesses while communicating with Google Gemini over HTTP). An async framework prevents thread exhaustion.
   - Pydantic V2 is implemented in Rust, providing up to $15\times$ faster serialization and automated OpenAPI documentation.

2. **Why Motor instead of standard PyMongo?**
   - Standard PyMongo is synchronous and blocking. Under concurrent user traffic, blocking MongoDB calls freeze FastAPI's async event loop. Motor is an asynchronous driver that utilizes `async/await` non-blocking calls.

3. **Why MongoDB instead of a Relational Database (SQL)?**
   - Code reviews, AST outputs, and AI-generated findings are semi-structured documents with dynamic nesting (e.g. variable numbers of suggestions, line ranges, and complexity notes). MongoDB's BSON document model allows storing these structures without complex multi-table joins.

4. **Why use both Static Analyzers and Large Language Models?**
   - LLMs are probabilistic, prone to hallucinations, and can miss deterministic syntax or style guide rules.
   - Deterministic linters (Ruff, Node AST, Checkstyle) guarantee exact line-level accuracy with zero hallucinations in microseconds.
   - Combining both creates a hybrid architecture: linters catch syntax and deterministic bugs, while the LLM reasons about algorithmic complexity, security context, and refactoring.

---

## 7. Project Structure

```
CodeGuardianAI/
├── backend/
│   ├── app/
│   │   ├── config.py                 # Pydantic BaseSettings & guardrails
│   │   ├── core/                     # Database, Security, Dependencies, Exceptions, Rate Limiter
│   │   ├── models/                   # MongoDB Document Models (user, review, finding, optimized_code, github_analysis)
│   │   ├── schemas/                  # Request & Response DTOs (auth, user, review, finding, analytics, github)
│   │   ├── services/                 # Business logic
│   │   │   ├── ai_service.py         # Google Gemini integration
│   │   │   ├── github_service.py     # Encrypted PAT auth & GitHub REST client
│   │   │   ├── repo_scan_service.py  # Safe multi-file repository scan & commit comparison
│   │   │   ├── review_service.py     # Code snippet pipeline orchestrator
│   │   │   ├── scoring_service.py    # 0-100 explainable 5-pillar scoring
│   │   │   ├── pdf_service.py        # ReportLab PDF generator (snippet & repo audits)
│   │   │   └── static_analysis/      # 8 project-type analyzers, project_detector, metrics_analyzer
│   │   └── routers/                  # REST controllers (auth, users, reviews, analytics, github)
│   ├── tools/eslint/                 # Local ESLint & React/Hooks runner config
│   ├── main.py                       # ASGI Entrypoint
│   ├── requirements.txt              # Dependencies
│   └── tests/                        # 29 Automated Pytest Cases
│
├── frontend/
│   ├── src/
│   │   ├── api/                      # Axios client & endpoints (auth, users, reviews, analytics, github)
│   │   ├── components/
│   │   │   ├── common/               # ScoreGauge, StatCard, Badge
│   │   │   ├── editor/               # Monaco Editor, Diff Viewer, Toolbar
│   │   │   ├── layout/               # Sidebar (with Sign Out confirmation), Topbar, AppLayout
│   │   │   └── review/               # FindingCard, MetricsAndRecommendations
│   │   ├── context/                  # AuthContext
│   │   ├── pages/                    # Dashboard, NewReview, ReviewDetail, GitHubRepos,
│   │   │                             # RepoAnalysisDetail, RepoCompare, History, Profile, Login, Register
│   │   └── utils/                    # starterCode, errorMessages, repoPromptBuilder
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vercel.json                   # SPA fallback rewrites for Vercel hosting
│   └── vite.config.js
│
├── pytest.ini
└── README.md
```

---

## 8. License
Developed as a Computer Science Engineering Project. Licensed under the MIT License.
