# Architecture

**Analysis Date:** 2026-03-02

## Pattern Overview

**Overall:** Three-tier architecture with async backend and reactive frontend

**Key Characteristics:**
- Backend: FastAPI async REST API with SQLAlchemy ORM and async database operations
- Frontend: Vue 3 Composition API with Pinia state management and Element Plus UI
- Database: MySQL with async connection pooling via aiomysql driver
- Communication: RESTful JSON API with JWT authentication and axios HTTP client

## Layers

**Presentation Layer (Frontend):**
- Purpose: User interface and client-side state management
- Location: `frontend/src/`
- Contains: Vue 3 components, Pinia stores, composables, router configuration
- Depends on: Backend REST API via axios HTTP client
- Used by: End users through web browser

**API Layer (Backend Routes):**
- Purpose: HTTP request handling, authentication, and response formatting
- Location: `backend/app/api/`
- Contains: FastAPI routers, request validation, permission checks, response schemas
- Depends on: Service layer for business logic, core utilities for auth/database
- Used by: Frontend via HTTP requests

**Service Layer (Backend Business Logic):**
- Purpose: Business logic, data transformation, and complex operations
- Location: `backend/app/services/`
- Contains: Service classes with static methods for domain operations
- Depends on: Models for data access, schemas for validation
- Used by: API layer routers

**Data Access Layer (Models):**
- Purpose: Database schema definition and ORM relationships
- Location: `backend/app/models/`
- Contains: SQLAlchemy models with relationships and constraints
- Depends on: Core database configuration
- Used by: Service layer for data operations

**Core Infrastructure:**
- Purpose: Cross-cutting concerns and shared utilities
- Location: `backend/app/core/`
- Contains: Database engine, config, security, caching, dependencies
- Depends on: External libraries (SQLAlchemy, Redis, JWT)
- Used by: All backend layers

## Data Flow

**User Authentication Flow:**

1. User submits credentials via `frontend/src/views/Login/index.vue`
2. `frontend/src/store/auth.js` calls `authAPI.login()` via axios
3. `backend/app/api/auth.py` router validates credentials
4. `backend/app/core/security.py` generates JWT token
5. Token stored in localStorage and Pinia store
6. Subsequent requests include token in Authorization header via axios interceptor

**Packing Plan CRUD Flow:**

1. User interacts with `frontend/src/views/PackingPlans/` components
2. Component calls API via `frontend/src/services/` or `frontend/src/api/`
3. `backend/app/api/packing_plans.py` receives request with JWT validation
4. Permission check via `check_plan_permission()` function
5. `backend/app/services/packing_plan_service.py` executes business logic
6. Service queries database via `backend/app/models/packing_plan.py` SQLAlchemy model
7. Response formatted via Pydantic schemas in `backend/app/schemas/`
8. Frontend updates Pinia store and re-renders Vue components

**Material Assignment Flow:**

1. User drags material to container in `PlanEditorRefactored.vue`
2. Component emits event to parent with material and container IDs
3. API call to `backend/app/api/material_assignments.py`
4. `backend/app/services/material_assignment_service.py` creates assignment record
5. Database transaction via `backend/app/models/material_assignment.py`
6. Real-time UI update via reactive Pinia store

**State Management:**
- Frontend: Pinia stores (`frontend/src/store/`) with reactive state and localStorage persistence
- Backend: Async database sessions with transaction management and connection pooling
- Cache: Redis for session data and frequently accessed configuration

## Key Abstractions

**PackingPlan:**
- Purpose: Core domain entity representing a packing list with version control
- Examples: `backend/app/models/packing_plan.py`, `frontend/src/views/PackingPlans/`
- Pattern: Aggregate root with status workflow (DRAFT → PUBLISHED → ARCHIVED)

**Material:**
- Purpose: Represents physical components to be packed
- Examples: `backend/app/models/material.py`, `frontend/src/views/Materials/`
- Pattern: Entity with project-scoped unique constraint on material_code

**Container:**
- Purpose: Represents physical boxes/crates for packing materials
- Examples: `backend/app/models/container.py`, `frontend/src/views/PackingPlans/components/PlanEditor/`
- Pattern: Entity with plan-scoped unique container codes

**MaterialAssignment:**
- Purpose: Many-to-many relationship linking materials to containers within a plan
- Examples: `backend/app/models/material_assignment.py`
- Pattern: Association entity with quantity tracking and soft delete

**User:**
- Purpose: Authentication and authorization with role-based access control
- Examples: `backend/app/models/user.py`, `frontend/src/store/auth.js`
- Pattern: Entity with enum-based roles (ADMIN, OPERATOR)

**Service Classes:**
- Purpose: Encapsulate business logic and database operations
- Examples: `PackingPlanService`, `MaterialService`, `ContainerService`
- Pattern: Static methods with async database sessions as dependency injection

## Entry Points

**Backend Application:**
- Location: `backend/app/main.py`
- Triggers: Uvicorn ASGI server startup
- Responsibilities: FastAPI app initialization, middleware registration, router mounting, lifespan management (database tables, Redis cache)

**Frontend Application:**
- Location: `frontend/src/main.js`
- Triggers: Browser loads index.html
- Responsibilities: Vue app creation, Pinia store initialization, router setup, Element Plus registration, icon registration

**Backend CLI:**
- Location: `backend/run.py`
- Triggers: Manual execution via `python run.py`
- Responsibilities: Development server startup with auto-reload

**Database Migrations:**
- Location: `backend/alembic/env.py`
- Triggers: `alembic upgrade head` command
- Responsibilities: Database schema versioning and migration execution

## Error Handling

**Strategy:** Centralized error handling with user-friendly messages and proper HTTP status codes

**Patterns:**
- Backend global exception handler in `backend/app/main.py` catches all unhandled exceptions
- HTTPException with status codes (401, 403, 404, 422, 500) for specific error types
- Frontend axios interceptors in `frontend/src/services/api.js` handle HTTP errors
- ElMessage notifications display Chinese error messages to users
- Validation errors (422) return detailed field-level error information
- Database rollback on transaction failures via async session context manager
- Logger integration via `backend/app/utils/logger.py` for error tracking

## Cross-Cutting Concerns

**Logging:**
- Backend uses loguru with structured logging to `backend/logs/` directory
- Frontend uses console.log with Chinese debug messages
- Request/response logging via middleware in `backend/app/main.py`

**Validation:**
- Backend: Pydantic schemas in `backend/app/schemas/` for request/response validation
- Frontend: Element Plus form validation with reactive rules
- Database: SQLAlchemy constraints and unique indexes

**Authentication:**
- JWT token-based authentication via `backend/app/core/security.py`
- Token stored in localStorage and Pinia store on frontend
- Axios request interceptor adds Authorization header
- Route guards in `frontend/src/router/index.js` check authentication
- Permission checks in API layer via `check_plan_permission()` function

**Caching:**
- Redis integration via `backend/app/core/cache.py`
- Session data and configuration caching
- Connection pooling for database and Redis

**Performance:**
- GZip compression middleware for responses >1KB (60-80% reduction)
- Async database operations with connection pooling (pool_size=10, max_overflow=20)
- CTE queries for batch aggregation to eliminate N+1 queries
- Frontend code splitting and lazy loading via Vue Router
- Database indexes on foreign keys and frequently queried columns

---

*Architecture analysis: 2026-03-02*
