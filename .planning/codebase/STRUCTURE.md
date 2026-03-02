# Codebase Structure

**Analysis Date:** 2026-03-02

## Directory Layout

```
PackingPlanning/
├── backend/                # FastAPI backend application
│   ├── alembic/           # Database migration scripts
│   ├── app/               # Main application code
│   │   ├── api/          # REST API route handlers
│   │   ├── core/         # Core infrastructure (config, database, security)
│   │   ├── models/       # SQLAlchemy ORM models
│   │   ├── schemas/      # Pydantic validation schemas
│   │   ├── services/     # Business logic layer
│   │   └── utils/        # Shared utilities
│   ├── logs/             # Application log files
│   ├── uploads/          # File upload storage
│   └── venv/             # Python virtual environment
├── frontend/              # Vue 3 frontend application
│   ├── dist/             # Production build output
│   ├── node_modules/     # NPM dependencies
│   ├── public/           # Static assets
│   └── src/              # Source code
│       ├── api/          # API client modules
│       ├── assets/       # Images, fonts, static files
│       ├── components/   # Reusable Vue components
│       ├── composables/  # Vue composition functions
│       ├── router/       # Vue Router configuration
│       ├── services/     # API service layer
│       ├── store/        # Pinia state management
│       ├── styles/       # Global SCSS styles
│       ├── utils/        # Utility functions
│       └── views/        # Page-level components
├── docs/                 # Project documentation
└── .planning/            # GSD planning documents
    └── codebase/         # Codebase analysis documents
```

## Directory Purposes

**backend/app/api/:**
- Purpose: FastAPI route handlers and endpoint definitions
- Contains: Router modules for each domain (auth, materials, packing_plans, etc.)
- Key files: `auth.py`, `packing_plans.py`, `materials.py`, `containers.py`, `material_assignments.py`, `batch_operations.py`

**backend/app/core/:**
- Purpose: Core infrastructure and cross-cutting concerns
- Contains: Database configuration, security utilities, caching, dependencies
- Key files: `database.py`, `config.py`, `security.py`, `cache.py`, `dependencies.py`

**backend/app/models/:**
- Purpose: SQLAlchemy ORM model definitions
- Contains: Database table schemas with relationships
- Key files: `packing_plan.py`, `material.py`, `container.py`, `material_assignment.py`, `user.py`, `project.py`

**backend/app/schemas/:**
- Purpose: Pydantic schemas for request/response validation
- Contains: Data transfer objects with validation rules
- Key files: `packing_plan.py`, `material.py`, `container.py`, `user.py`

**backend/app/services/:**
- Purpose: Business logic and data operations
- Contains: Service classes with domain-specific operations
- Key files: `packing_plan_service.py`, `material_service.py`, `container_service.py`, `excel_import_service.py`

**backend/alembic/:**
- Purpose: Database migration management
- Contains: Migration scripts and Alembic configuration
- Key files: `env.py`, `versions/*.py`

**frontend/src/views/:**
- Purpose: Page-level Vue components
- Contains: Full-page views organized by feature
- Key directories: `PackingPlans/`, `Materials/`, `Projects/`, `Login/`, `Dashboard/`, `Users/`, `Settings/`

**frontend/src/components/:**
- Purpose: Reusable Vue components
- Contains: Shared UI components
- Key files: `Layout/index.vue`

**frontend/src/store/:**
- Purpose: Pinia state management stores
- Contains: Global state stores
- Key files: `auth.js`

**frontend/src/services/:**
- Purpose: API client layer
- Contains: Axios-based API service modules
- Key files: `api.js`, `auth.js`

**frontend/src/router/:**
- Purpose: Vue Router configuration
- Contains: Route definitions and navigation guards
- Key files: `index.js`

**frontend/src/views/PackingPlans/:**
- Purpose: Packing plan management features
- Contains: List view, detail view, editor, comparison, recycle bin
- Key files: `IndexRefactored.vue`, `PlanEditorRefactored.vue`, `Detail.vue`, `Compare.vue`, `RecycleBin.vue`

**frontend/src/views/PackingPlans/components/:**
- Purpose: Packing plan-specific components
- Contains: Editor components, import wizards, panels
- Key directories: `PlanEditor/`, `PackingPlans/`

## Key File Locations

**Entry Points:**
- `backend/app/main.py`: FastAPI application entry point with middleware and router registration
- `backend/run.py`: Development server startup script
- `frontend/src/main.js`: Vue application entry point with plugin registration
- `frontend/index.html`: HTML entry point for frontend

**Configuration:**
- `backend/app/core/config.py`: Backend configuration with environment variables
- `backend/.env`: Environment variables (DATABASE_URL, REDIS_URL, JWT_SECRET)
- `backend/alembic.ini`: Alembic migration configuration
- `frontend/vite.config.js`: Vite build configuration with API proxy
- `frontend/package.json`: NPM dependencies and scripts

**Core Logic:**
- `backend/app/services/packing_plan_service.py`: Packing plan business logic
- `backend/app/services/excel_import_service.py`: Excel import processing
- `backend/app/api/packing_plans.py`: Packing plan REST API endpoints
- `frontend/src/views/PackingPlans/PlanEditorRefactored.vue`: Main packing plan editor
- `frontend/src/store/auth.js`: Authentication state management

**Testing:**
- `backend/test_*.py`: Backend testing scripts (root level)
- `backend/create_test_user.py`: Test user creation script

## Naming Conventions

**Files:**
- Backend Python: `snake_case.py` (e.g., `packing_plan_service.py`, `material_assignment.py`)
- Frontend Vue: `PascalCase.vue` for components (e.g., `PlanEditor.vue`, `MaterialsPanel.vue`)
- Frontend JS: `camelCase.js` for utilities (e.g., `auth.js`, `api.js`)
- Database migrations: `timestamp_description.py` (e.g., `add_created_by_to_projects.py`)

**Directories:**
- Backend: `snake_case` (e.g., `packing_plans`, `material_assignments`)
- Frontend: `PascalCase` for component directories (e.g., `PackingPlans`, `PlanEditor`)
- Frontend: `lowercase` for utility directories (e.g., `api`, `store`, `utils`)

**Code:**
- Backend classes: `PascalCase` (e.g., `PackingPlanService`, `MaterialAssignment`)
- Backend functions: `snake_case` (e.g., `get_packing_plans`, `create_material`)
- Frontend components: `PascalCase` (e.g., `EditorHeader`, `MaterialsPanel`)
- Frontend composables: `camelCase` with `use` prefix (e.g., `useAuthStore`, `useMaterials`)

## Where to Add New Code

**New Feature:**
- Primary code: Create new router in `backend/app/api/`, service in `backend/app/services/`, view in `frontend/src/views/`
- Tests: Add test script in `backend/` root for backend features

**New Component/Module:**
- Backend model: Add to `backend/app/models/` with corresponding schema in `backend/app/schemas/`
- Backend service: Add to `backend/app/services/` with static methods
- Backend API: Add router to `backend/app/api/` and register in `backend/app/main.py`
- Frontend component: Add to `frontend/src/components/` for shared, or `frontend/src/views/{Feature}/components/` for feature-specific
- Frontend view: Add to `frontend/src/views/{Feature}/` and register route in `frontend/src/router/index.js`

**Utilities:**
- Backend helpers: Add to `backend/app/utils/`
- Frontend helpers: Add to `frontend/src/utils/`
- Frontend composables: Add to `frontend/src/composables/` or `frontend/src/views/{Feature}/composables/`

**API Integration:**
- Backend endpoint: Add router to `backend/app/api/`, service to `backend/app/services/`
- Frontend service: Add to `frontend/src/services/` or `frontend/src/api/`
- Register backend router in `backend/app/main.py` with appropriate prefix and tags

**Database Changes:**
- Create migration: `alembic revision --autogenerate -m "description"`
- Migration files: Generated in `backend/alembic/versions/`
- Apply migration: `alembic upgrade head`

## Special Directories

**backend/uploads/:**
- Purpose: Temporary storage for uploaded Excel files
- Generated: Yes, by file upload operations
- Committed: No (should be in .gitignore)

**backend/logs/:**
- Purpose: Application log files with rotation
- Generated: Yes, by loguru logger
- Committed: No (should be in .gitignore)

**backend/venv/:**
- Purpose: Python virtual environment
- Generated: Yes, by `python -m venv venv`
- Committed: No (should be in .gitignore)

**frontend/dist/:**
- Purpose: Production build output
- Generated: Yes, by `npm run build`
- Committed: No (should be in .gitignore)

**frontend/node_modules/:**
- Purpose: NPM package dependencies
- Generated: Yes, by `npm install`
- Committed: No (should be in .gitignore)

**backend/alembic/versions/:**
- Purpose: Database migration scripts
- Generated: Yes, by `alembic revision`
- Committed: Yes (version control for schema changes)

**.planning/codebase/:**
- Purpose: GSD codebase analysis documents
- Generated: Yes, by GSD map-codebase command
- Committed: Yes (documentation for development)

**frontend/src/views/PackingPlans/composables/:**
- Purpose: Composition functions specific to packing plans feature
- Generated: No, manually created
- Committed: Yes
- Contains: `api/`, `packing-plans/` subdirectories with reusable logic

---

*Structure analysis: 2026-03-02*
