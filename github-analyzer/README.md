# GitHub Repository Analyzer

A robust REST API service built with FastAPI and PostgreSQL for analyzing GitHub repositories. The service acts as a bridge between a local database and GitHub's API, demonstrating complex data flows, strict validation, and comprehensive testing.

## 📋 Table of Contents

- [Problem Understanding & Assumptions](#-problem-understanding--assumptions)
- [Design Decisions](#-design-decisions)
- [Solution Approach](#-solution-approach)
- [Error Handling Strategy](#-error-handling-strategy)
- [How to Run the Project](#-how-to-run-the-project)
- [API Documentation](#-api-documentation)
- [Testing](#-testing)

---

## 🎯 Problem Understanding & Assumptions

### Interpretation of Core Requirements

This project implements a **GitHub Repository Analyzer** - a service that:

1. **Fetches** repository data from GitHub's REST API (external integration)
2. **Stores** repository information in a PostgreSQL database (state management)
3. **Provides** CRUD operations via a RESTful API (4 endpoints)
4. **Validates** all requests and responses using Pydantic models (strict validation)

### Use Case

**Scenario:** A developer or team wants to track and analyze GitHub repositories they're interested in. The service allows them to:
- Add repositories for analysis by providing a GitHub URL
- View stored repository statistics (stars, forks, issues, language, etc.)
- Refresh repository data to get the latest statistics
- Remove repositories from tracking

### Assumptions

1. **Data Format:**
   - GitHub URLs follow the standard format: `https://github.com/{owner}/{repo}`
   - Repository names can contain alphanumeric characters, hyphens, underscores, and dots
   - All datetime values are stored in UTC timezone

2. **External API Reliability:**
   - GitHub API may be temporarily unavailable (handled with proper error responses)
   - Rate limits apply: 60 requests/hour without token, 5000 with token
   - Network timeouts are set to 30 seconds by default

3. **User Authentication:**
   - No user authentication is implemented (out of scope for this assessment)
   - The service is designed to be accessed by authenticated internal services

4. **Business Logic:**
   - If a repository already exists in the database, the existing record is returned (no duplicates)
   - Deleting a repository removes it permanently from the database
   - Only public GitHub repositories can be analyzed (private repos require authentication)

5. **Data Consistency:**
   - Repository data is fetched from GitHub at creation time
   - Data is not automatically refreshed; users must explicitly call PUT to refresh
   - GitHub's repository ID is used as a unique identifier to prevent duplicates

---

## 🏗 Design Decisions

### Database Schema

```
┌─────────────────────────────────────────────────────────────┐
│                        repositories                          │
├─────────────────────────────────────────────────────────────┤
│ id              │ INTEGER    │ PRIMARY KEY, AUTO INCREMENT  │
│ github_id       │ INTEGER    │ UNIQUE, NOT NULL (Index)     │
│ owner           │ VARCHAR    │ NOT NULL (Index)             │
│ name            │ VARCHAR    │ NOT NULL (Index)             │
│ full_name       │ VARCHAR    │ UNIQUE, NOT NULL             │
│ description     │ TEXT       │ NULLABLE                     │
│ url             │ VARCHAR    │ NOT NULL                     │
│ homepage        │ VARCHAR    │ NULLABLE                     │
│ language        │ VARCHAR    │ NULLABLE (Index)             │
│ stars           │ INTEGER    │ DEFAULT 0                    │
│ forks           │ INTEGER    │ DEFAULT 0                    │
│ watchers        │ INTEGER    │ DEFAULT 0                    │
│ open_issues     │ INTEGER    │ DEFAULT 0                    │
│ size            │ INTEGER    │ DEFAULT 0 (KB)               │
│ is_fork         │ BOOLEAN    │ DEFAULT FALSE                │
│ is_archived     │ BOOLEAN    │ DEFAULT FALSE (Index)        │
│ is_private      │ BOOLEAN    │ DEFAULT FALSE                │
│ github_created_at│ TIMESTAMP │ NULLABLE                     │
│ github_updated_at│ TIMESTAMP │ NULLABLE                     │
│ github_pushed_at │ TIMESTAMP │ NULLABLE                     │
│ created_at      │ TIMESTAMP  │ DEFAULT NOW()                │
│ updated_at      │ TIMESTAMP  │ ON UPDATE                    │
└─────────────────────────────────────────────────────────────┘

Indexes:
- idx_owner_name: Composite index on (owner, name) for lookups
- idx_language_stars: Composite index for filtered sorting
- idx_created_at: Index on created_at for chronological queries
```

**Indexing Choices:**
- `github_id`: Unique index for fast duplicate detection
- `owner`, `name`: Individual indexes for filtering
- `language`: Index for language-based filtering
- Composite indexes for common query patterns

### Project Structure

```
github-analyzer/
├── app/                        # Application package
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── database.py             # Database connection and session
│   ├── exceptions.py           # Custom exceptions and handlers
│   ├── models/                 # SQLAlchemy models
│   │   ├── __init__.py
│   │   └── repository.py       # Repository database model
│   ├── schemas/                # Pydantic schemas
│   │   ├── __init__.py
│   │   └── repository.py       # Request/Response schemas
│   ├── services/               # Business logic layer
│   │   ├── __init__.py
│   │   ├── github_service.py   # GitHub API integration
│   │   └── repository_service.py # Repository CRUD operations
│   └── api/                    # API layer
│       ├── __init__.py
│       ├── dependencies.py     # FastAPI dependencies
│       └── v1/                 # API version 1
│           ├── __init__.py
│           └── repositories.py # Repository endpoints
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_services.py        # Unit tests
│   └── test_api.py             # Integration tests
├── .env.example                # Environment variables template
├── .gitignore
├── requirements.txt
├── pytest.ini
├── docker-compose.yml
├── Dockerfile
└── README.md
```

**Architecture Pattern: Layered Architecture**

1. **API Layer** (`app/api/`): Handles HTTP requests, routing, and response formatting
2. **Service Layer** (`app/services/`): Contains business logic and orchestrates operations
3. **Data Layer** (`app/models/`): Defines database models and relationships
4. **Schema Layer** (`app/schemas/`): Validates input/output data

### Validation Logic

Beyond basic type checking, the service implements:

1. **URL Validation:**
   - Regex pattern matching for valid GitHub URLs
   - Supports both `http` and `https`
   - Supports optional `www.` prefix
   - Strips whitespace and trailing slashes

2. **Pagination Validation:**
   - `page` must be >= 1
   - `page_size` must be between 1 and 100

3. **Business Validation:**
   - Duplicate repository detection using `full_name`
   - Repository existence validation before update/delete

### External API Design

**GitHub API Integration:**

```python
# Rate Limiting
- Without token: 60 requests/hour
- With token: 5,000 requests/hour

# Timeout Configuration
- Default: 30 seconds
- Configurable via GITHUB_API_TIMEOUT

# Error Handling
- 404: Repository not found → InvalidRepositoryURLError
- 403: Rate limit exceeded → GitHubAPIError
- Timeout: → GitHubAPIError
- Connection error: → GitHubAPIError
```

**Headers:**
```python
{
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "GitHub-Repository-Analyzer/1.0",
    "Authorization": "token {GITHUB_API_TOKEN}"  # Optional
}
```

---

## 🔄 Solution Approach

### Data Flow

```
┌─────────┐    ┌─────────┐    ┌─────────────┐    ┌──────────┐    ┌────────────┐
│  Client │───▶│   API   │───▶│   Service   │───▶│  GitHub  │───▶│  Response  │
│         │    │  Layer  │    │    Layer    │    │   API    │    │            │
└─────────┘    └─────────┘    └─────────────┘    └──────────┘    └────────────┘
                    │               │                                   │
                    │               ▼                                   │
                    │         ┌──────────┐                             │
                    │         │ Database │                             │
                    │         └──────────┘                             │
                    │               │                                   │
                    ▼               ▼                                   ▼
              ┌─────────────────────────────────────────────────────────────┐
              │                    Response to Client                       │
              └─────────────────────────────────────────────────────────────┘
```

### Step-by-Step Walkthrough

**POST /api/v1/repositories (Create/Analyze)**
1. Client sends GitHub URL in request body
2. Pydantic validates URL format (regex pattern)
3. Service extracts owner and repo name from URL
4. Service checks if repository already exists in database
5. If exists, return existing record (idempotent)
6. If not, fetch data from GitHub API
7. Transform GitHub response to internal format
8. Create database record
9. Return repository data with 201 status

**GET /api/v1/repositories (List)**
1. Client sends optional pagination and filter params
2. Validate pagination parameters
3. Build SQL query with filters
4. Execute count query for total
5. Execute paginated query with sorting
6. Return list with pagination metadata

**GET /api/v1/repositories/{id} (Read)**
1. Extract repository ID from path
2. Query database for repository
3. If not found, raise RepositoryNotFoundError
4. Return repository data

**PUT /api/v1/repositories/{id} (Update/Refresh)**
1. Extract repository ID from path
2. Query database for repository
3. If not found, raise RepositoryNotFoundError
4. If refresh=true, fetch fresh data from GitHub
5. Update database record
6. Return updated repository data

**DELETE /api/v1/repositories/{id} (Delete)**
1. Extract repository ID from path
2. Query database for repository
3. If not found, raise RepositoryNotFoundError
4. Delete record from database
5. Return 204 No Content

---

## 🛡 Error Handling Strategy

### Exception Hierarchy

```python
Exception
├── RepositoryNotFoundError    # 404 - Repository not in database
├── InvalidRepositoryURLError  # 422 - Invalid URL or GitHub 404
├── GitHubAPIError             # 503 - GitHub API failures
└── RequestValidationError     # 422 - Pydantic validation errors
```

### Global Exception Handlers

```python
# app/exceptions.py

@app.exception_handler(RepositoryNotFoundError)
async def repository_not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Not Found", "detail": str(exc)}
    )

@app.exception_handler(GitHubAPIError)
async def github_api_error_handler(request, exc):
    return JSONResponse(
        status_code=503,
        content={"error": "Service Unavailable", "detail": "..."}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"error": "Validation Error", "errors": [...]}
    )
```

### Failure Scenarios

| Scenario | Handling | HTTP Status |
|----------|----------|-------------|
| Invalid GitHub URL format | Pydantic validation | 422 |
| Repository not on GitHub | GitHub 404 → InvalidRepositoryURLError | 422 |
| Repository not in database | RepositoryNotFoundError | 404 |
| GitHub API rate limit | GitHubAPIError | 503 |
| GitHub API timeout | GitHubAPIError | 503 |
| Network failure | GitHubAPIError | 503 |
| Database error | General exception handler | 500 |

### Resilience Patterns

1. **Timeout Configuration:** Configurable API timeout prevents hanging requests
2. **Rate Limit Awareness:** Detects GitHub rate limits and provides meaningful errors
3. **Connection Pooling:** SQLAlchemy connection pool prevents database exhaustion
4. **Idempotent Operations:** POST returns existing record if repository already analyzed

---

## 🚀 How to Run the Project

### Prerequisites

- Python 3.10+
- PostgreSQL 12+
- Docker (optional, recommended)

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <your-repo-url>
cd github-analyzer

# Copy environment file
cp .env.example .env

# Start services
docker-compose up -d

# API will be available at http://localhost:8000
```

### Option 2: Local Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd github-analyzer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your database credentials

# Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE github_analyzer;"

# Run the application
uvicorn app.main:app --reload
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `GITHUB_API_TOKEN` | GitHub personal access token | Optional |
| `GITHUB_API_TIMEOUT` | API request timeout (seconds) | 30 |
| `APP_HOST` | Application host | 0.0.0.0 |
| `APP_PORT` | Application port | 8000 |
| `DEBUG` | Enable debug mode | False |

---

## 📚 API Documentation

### Interactive Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/repositories` | Analyze a GitHub repository |
| GET | `/api/v1/repositories` | List analyzed repositories |
| GET | `/api/v1/repositories/{id}` | Get repository by ID |
| PUT | `/api/v1/repositories/{id}` | Refresh repository data |
| DELETE | `/api/v1/repositories/{id}` | Delete repository |
| GET | `/health` | Health check |

### Example API Calls

**Create/Analyze Repository:**
```bash
curl -X POST http://localhost:8000/api/v1/repositories \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/fastapi/fastapi"}'
```

**List Repositories:**
```bash
curl "http://localhost:8000/api/v1/repositories?page=1&page_size=10&language=Python"
```

**Get Repository:**
```bash
curl http://localhost:8000/api/v1/repositories/1
```

**Update/Refresh Repository:**
```bash
curl -X PUT http://localhost:8000/api/v1/repositories/1 \
  -H "Content-Type: application/json" \
  -d '{"refresh": true}'
```

**Delete Repository:**
```bash
curl -X DELETE http://localhost:8000/api/v1/repositories/1
```

### Response Examples

**Success Response (201 Created):**
```json
{
  "id": 1,
  "github_id": 160919119,
  "owner": "fastapi",
  "name": "fastapi",
  "full_name": "fastapi/fastapi",
  "description": "FastAPI framework, high performance, easy to learn",
  "url": "https://github.com/fastapi/fastapi",
  "homepage": "https://fastapi.tiangolo.com",
  "language": "Python",
  "stars": 75000,
  "forks": 6000,
  "watchers": 75000,
  "open_issues": 500,
  "size": 12000,
  "is_fork": false,
  "is_archived": false,
  "is_private": false,
  "github_created_at": "2018-12-08T00:00:00Z",
  "github_updated_at": "2024-01-01T00:00:00Z",
  "github_pushed_at": "2024-01-01T00:00:00Z",
  "created_at": "2024-01-08T10:00:00Z",
  "updated_at": null
}
```

**Error Response (422 Unprocessable Entity):**
```json
{
  "error": "Validation Error",
  "detail": "Request validation failed",
  "errors": [
    {
      "field": "body.repo_url",
      "message": "Invalid GitHub repository URL",
      "type": "value_error"
    }
  ]
}
```

---

## 🧪 Testing

### Test Structure

```
tests/
├── conftest.py          # Fixtures and configuration
├── test_services.py     # Unit tests for services
└── test_api.py          # Integration tests for API
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run with verbose output
pytest -v
```

### Test Categories

**Unit Tests (`test_services.py`):**
- GitHub data transformation
- DateTime parsing
- URL validation
- Service methods with mocked dependencies

**Integration Tests (`test_api.py`):**
- Full request/response cycle
- Database operations
- Error handling
- Pagination and filtering

### Test Coverage Goals

- Services: >90%
- API endpoints: >85%
- Overall: >80%

---

## 📝 License

MIT License

---

## 👤 Author

Madhumitha Anandan - Python Backend Engineer Assessment
