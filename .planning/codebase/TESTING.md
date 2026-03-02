# Testing Patterns

**Analysis Date:** 2026-03-02

## Test Framework

**Backend Runner:**
- No formal test framework configured (pytest or unittest not in requirements.txt)
- Ad-hoc test scripts in project root for debugging and validation
- Scripts: `test_main.py`, `test_import_debug.py`, `test_excel_export.py`, `test_sort_api.py`

**Frontend Runner:**
- No test framework configured (no jest, vitest, or mocha in package.json)
- No test files found in `frontend/src/` directory structure

**Run Commands:**
```bash
# Backend - manual script execution
python test_main.py              # Basic API test
python test_import_debug.py      # Excel import debugging
python test_excel_export.py      # Excel export validation
python test_sort_api.py          # API endpoint testing

# Frontend - no test commands configured
# No npm test or npm run test available
```

## Test File Organization

**Backend Location:**
- Test scripts located in project root `backend/` directory
- Not co-located with source code
- No dedicated `tests/` directory structure

**Naming:**
- Pattern: `test_*.py` prefix
- Descriptive names indicating functionality - `test_aggregation_fix.py`, `test_comparison_debug.py`, `test_duplicate_assignments.py`

**Structure:**
```
backend/
├── test_main.py                    # Basic API server test
├── test_import_debug.py            # Excel import debugging
├── test_excel_export.py            # Export functionality
├── test_sort_api.py                # API endpoint testing
├── test_material_import_with_project.py
└── test_*.py                       # 20+ ad-hoc test scripts
```

## Test Structure

**Backend Suite Organization:**
```python
# test_main.py - Simple FastAPI application test
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="装箱清单管理系统",
    description="发电机装箱清单管理平台API",
    version="1.0.0"
)

@app.get("/")
async def root():
    return {"message": "装箱清单管理系统API", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    uvicorn.run("test_main:app", host="127.0.0.1", port=8000, reload=True)
```

**Patterns:**
- Manual script execution with direct API calls
- No formal test assertions or test runners
- Scripts serve as debugging tools and integration tests
- Focus on specific functionality rather than comprehensive coverage

## Mocking

**Framework:** Not configured

**Patterns:**
- No mocking framework detected (no unittest.mock, pytest-mock, or responses library)
- Tests appear to run against actual database and services
- No test database configuration found

**What to Mock:**
- Not applicable - no mocking patterns established

**What NOT to Mock:**
- Not applicable - no mocking patterns established

## Fixtures and Factories

**Test Data:**
- Test user creation script: `backend/create_test_user.py`
- Creates admin user (admin/admin123) and test user (test/test123)
- Test Excel files in `backend/` directory:
  - `TEST-001_首次发布.xlsx`
  - `TEST-002_NULL测试.xlsx`
  - `TEST-003_v00_修改前.xlsx`, `TEST-003_v01_修改后.xlsx`
  - `TEST-004_v00_删除前.xlsx`, `TEST-004_v01_删除后.xlsx`
  - `TEST-006_v00_箱件清单.xlsx`, `TEST-006_v00_装箱清单.xlsx`

**Location:**
- Test data files in `backend/` root directory
- No dedicated fixtures directory
- User creation script for database seeding

## Coverage

**Requirements:** None enforced

**View Coverage:**
```bash
# No coverage tools configured
# No pytest-cov or coverage.py in requirements.txt
```

## Test Types

**Unit Tests:**
- Not implemented
- No isolated component testing detected

**Integration Tests:**
- Ad-hoc integration test scripts in backend root
- Test full API endpoints and workflows
- Manual execution required

**E2E Tests:**
- Not implemented
- No Playwright, Cypress, or Selenium configuration found
- Playwright listed in MCP server preferences but not configured for testing

## Common Patterns

**Backend Testing Approach:**
```python
# Manual API testing pattern from test_main.py
if __name__ == "__main__":
    uvicorn.run(
        "test_main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
```

**Debugging Scripts:**
- Scripts focus on specific bug reproduction
- Named after issues being debugged - `test_422_error.py`, `test_api_500_error.py`
- Include detailed logging for troubleshooting

**Excel Testing:**
- Multiple test Excel files for import/export validation
- Version comparison testing with v00/v01 file pairs
- NULL value handling tests

## Testing Gaps

**Missing Infrastructure:**
- No formal test framework (pytest, unittest)
- No test runner configuration
- No CI/CD integration for automated testing
- No code coverage measurement
- No frontend testing infrastructure
- No mocking or fixture framework
- No test database configuration

**Untested Areas:**
- Frontend components and views (no test files)
- Backend service layer unit tests
- API endpoint comprehensive testing
- Authentication and authorization flows
- Database model validation
- Error handling edge cases

**Current Testing Strategy:**
- Manual testing via ad-hoc scripts
- Debugging-focused rather than regression prevention
- Integration testing through direct API calls
- Excel import/export validation with sample files
- User acceptance testing in development environment

## Recommendations for Testing Implementation

**Backend Testing Setup:**
```bash
# Add to requirements.txt
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
httpx==0.25.2  # Already present for async testing
faker==20.1.0  # For test data generation
```

**Frontend Testing Setup:**
```bash
# Add to package.json devDependencies
npm install --save-dev vitest @vue/test-utils jsdom
npm install --save-dev @vitest/ui  # Optional UI for test results
```

**Suggested Test Structure:**
```
backend/
├── tests/
│   ├── unit/
│   │   ├── test_services/
│   │   ├── test_models/
│   │   └── test_utils/
│   ├── integration/
│   │   ├── test_api/
│   │   └── test_database/
│   └── conftest.py  # Pytest fixtures
└── pytest.ini

frontend/
├── src/
│   └── __tests__/
│       ├── unit/
│       │   ├── components/
│       │   └── utils/
│       └── integration/
└── vitest.config.js
```

**Test Commands to Add:**
```bash
# Backend
pytest                              # Run all tests
pytest --cov=app --cov-report=html  # With coverage
pytest -v tests/unit/               # Unit tests only

# Frontend
npm run test                        # Run all tests
npm run test:unit                   # Unit tests
npm run test:coverage               # With coverage
```

---

*Testing analysis: 2026-03-02*
