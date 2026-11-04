# CodeGuardian AI — Intelligent Code Review & Optimization Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.2-61DAFB.svg?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5.4-646CFF.svg?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC.svg?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Monaco Editor](https://img.shields.io/badge/Monaco_Editor-VS_Code-007ACC.svg?style=flat&logo=visual-studio-code&logoColor=white)](https://microsoft.github.io/monaco-editor/)
[![Google Gemini](https://img.shields.io/badge/Google_Gemini-1.5_Flash-4285F4.svg?style=flat&logo=google&logoColor=white)](https://aistudio.google.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Motor_Async-47A248.svg?style=flat&logo=mongodb&logoColor=white)](https://www.mongodb.com)
[![ReportLab](https://img.shields.io/badge/PDF_Engine-ReportLab-D32F2F.svg?style=flat)](https://www.reportlab.com)
[![Tests](https://img.shields.io/badge/Tests-20_Passing-brightgreen.svg?style=flat)](file:///backend/tests)

> **Final-Year Computer Science & Engineering Capstone Project**  
> An enterprise-grade, AI-driven code review platform combining **deterministic rule-based AST static analyzers** (Ruff, ESLint, Checkstyle, Clang-Tidy) with **generative semantic reasoning** (Google Gemini API) to detect logic bugs, identify security vulnerabilities (OWASP/CWE), calculate an explainable 0–100 quality scorecard, and generate refactored code with downloadable PDF audit reports.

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
GEMINI_MODEL="gemini-1.5-flash"

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
```

> **Note:** If `GEMINI_API_KEY` is left blank, CodeGuardian AI automatically uses its built-in local synthesis engine so the app remains fully functional for offline demos!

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
**Test Results:** **20 passed in 100% test pass rate.**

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
| `GET` | `/api/v1/analytics/dashboard` | User | Aggregated KPI stats, score distribution & language charts |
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
│   │   ├── config.py                 # Pydantic BaseSettings
│   │   ├── core/                     # Database, Security, Rate Limiter
│   │   ├── models/                   # MongoDB Pydantic Document Models
│   │   ├── schemas/                  # Request & Response DTOs
│   │   ├── services/                 # Business logic
│   │   │   ├── ai_service.py         # Google Gemini integration
│   │   │   ├── review_service.py     # Pipeline orchestrator
│   │   │   ├── scoring_service.py    # 0-100 explainable scoring
│   │   │   ├── pdf_service.py        # ReportLab PDF generator
│   │   │   └── static_analysis/      # Multi-language linters (Ruff, Node, AST)
│   │   └── routers/                  # REST controllers (auth, reviews, analytics)
│   ├── main.py                       # ASGI Entrypoint
│   ├── requirements.txt              # Dependencies
│   └── tests/                        # 20 Automated Pytest Cases
│
├── frontend/
│   ├── src/
│   │   ├── api/                      # Axios client & endpoints
│   │   ├── components/
│   │   │   ├── common/               # ScoreGauge, StatCard, Badge
│   │   │   ├── editor/               # Monaco Editor, Diff Viewer, Toolbar
│   │   │   ├── layout/               # Sidebar, Topbar, AppLayout
│   │   │   └── review/               # FindingCard, filters
│   │   ├── context/                  # AuthContext
│   │   ├── pages/                    # Dashboard, NewReview, ReviewDetail, History, Profile, Auth
│   │   └── utils/                    # Starter code benchmark templates
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
│
├── pytest.ini
└── README.md
```

---

## 8. License
Developed as a Computer Science Engineering Project. Licensed under the MIT License.
