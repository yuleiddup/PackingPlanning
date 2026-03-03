<!-- OPENSPEC:START -->
# OpenSpec Instructions

These instructions are for AI assistants working in this project.

Always open `@/openspec/AGENTS.md` when the request:
- Mentions planning or proposals (words like proposal, spec, change, plan)
- Introduces new capabilities, breaking changes, architecture shifts, or big performance/security work
- Sounds ambiguous and you need the authoritative spec before coding

Use `@/openspec/AGENTS.md` to learn:
- How to create and apply change proposals
- Spec format and conventions
- Project structure and guidelines

Keep this managed block so 'openspec update' can refresh the instructions.

<!-- OPENSPEC:END -->

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a generator packing plan management system (发电机装箱清单管理) built with FastAPI backend and Vue.js 3 frontend. The system manages packing lists for generator components, supporting version control, Excel import/export, and visual drag-and-drop editing.

## Development Commands

### Backend Setup and Development

**Environment Setup:**
```bash
cd backend
python -m venv venv
# Windows activation:
venv\Scripts\activate
# Linux/macOS activation:
source venv/bin/activate
# Install dependencies:
pip install -r requirements.txt
```

**Database Operations:**
```bash
# Create database (MySQL must be running)
mysql -u root -p -e "CREATE DATABASE packing_planning DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Run migrations
alembic upgrade head

# Create test users (admin/admin123, test/test123)
python create_test_user.py
```

**Run Backend:**
```bash
# Development server (auto-reload, uses settings from .env)
python run.py

# Direct uvicorn (alternative method)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Testing & Debugging:**
```bash
# Debug Excel import functionality
python test_import_debug.py

# Test API endpoint issues
python test_sort_api.py

# General backend functionality test
python test_main.py
```

### Frontend Setup and Development

**Environment Setup:**
```bash
cd frontend
npm install
```

**Development:**
```bash
# Development server with hot reload (runs on port 3000 with API proxy to :8000)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Linting
npm run lint

# Code formatting
npm run format
```

## Architecture Overview

### Backend Architecture (FastAPI)

**Core Structure:**
- `app/main.py` - Application entry point with middleware and route registration
- `app/core/` - Configuration, database setup, and core utilities
- `app/api/` - REST API endpoints organized by domain
- `app/models/` - SQLAlchemy data models with async support
- `app/schemas/` - Pydantic request/response schemas
- `app/services/` - Business logic layer
- `app/utils/` - Shared utilities and helpers

**Key API Modules:**
- `auth.py` - JWT authentication and user management
- `packing_plans.py` - Core packing plan CRUD operations with version control
- `packing_plan_versions.py` - Version control for packing plans
- `containers.py` - Container/box management
- `material_assignments.py` - Material-to-container assignments
- `excel_import.py` - Excel file processing and import
- `materials.py` - Material/component management
- `projects.py` - Project management
- `box_codes.py` - Box coding rules and generation
- `container_prefixes.py` - Container prefix management
- `settings.py` - Application configuration and packaging settings
- `upload.py` - File upload handling
- `users.py` - User management with role-based access
- `version_management.py` - Version control operations

**Database Models:**
- Multi-table design with proper foreign key relationships
- Version control system for packing plans (v00 → v01 → v02...)
- Material assignments linking materials to containers
- Comprehensive audit logging with operation_log table
- Role-based user permissions (ADMIN, OPERATOR roles)

### Frontend Architecture (Vue.js 3)

**Tech Stack:**
- Vue 3 with Composition API
- Element Plus UI components
- Pinia for state management
- Vue Router for navigation
- Vite for building and development with hot module replacement
- vuedraggable for drag-and-drop functionality
- Axios for HTTP client with request/response interceptors

**Key Features:**
- Visual packing plan editor with drag-and-drop material assignment
- Real-time data synchronization between components
- Excel import/export workflows with progress feedback
- Responsive design for desktop and mobile
- Component auto-import with unplugin-auto-import
- Element Plus auto-import for components

### Key Patterns and Concepts

**Version Control System:**
- Packing plans have version numbers (v00, v01, v02...) with automatic incrementing
- Draft → Published → Archived status workflow
- Version history tracking with change logs and operation audit trail

**Material Assignment Flow:**
1. Create/import materials from Excel or manual entry with data validation
2. Create containers/boxes for the packing plan with coding rules
3. Assign materials to containers using drag-and-drop visual editor
4. Real-time quantity editing and validation
5. Generate final packing lists and export to Excel with proper formatting

**Excel Integration:**
- Import existing packing lists to auto-generate complete plans
- Support for both .xlsx and .xls formats with pandas/openpyxl
- Automatic data validation and error reporting with detailed feedback
- Smart column mapping and data normalization
- Export final packing lists with customizable templates

**Authentication & Permissions:**
- JWT token-based authentication with refresh token support
- Role-based access control (ADMIN, OPERATOR roles)
- Session management with Redis caching for performance
- Password hashing with bcrypt for security

## Development Notes

**Database Configuration:**
- Default MySQL connection: `mysql+aiomysql://packing_user:packing123@localhost:3306/packing_planning`
- Async database operations using aiomysql driver
- Alembic for database migrations with auto-generation support
- Requires MySQL 8.0+ and Redis 6.0+ for optimal performance

**File Upload Handling:**
- Upload directory: `backend/uploads/` with proper permissions
- Max file size: 10MB for Excel files
- Supports .xlsx and .xls formats for import operations
- File validation and virus scanning for security

**API Documentation:**
- Swagger UI available at: `http://localhost:8000/docs`
- ReDoc available at: `http://localhost:8000/redoc`
- Comprehensive API documentation with request/response examples

**Logging & Monitoring:**
- Backend uses loguru for structured logging with rotation
- Log files stored in `backend/logs/` directory
- Frontend logs available in browser console with different levels
- Error tracking and performance monitoring capabilities

**Environment Configuration:**
- Backend uses `.env` file for configuration management
- Key settings: DATABASE_URL, REDIS_URL, JWT_SECRET, DEBUG mode
- Default ports: Backend 8000, Frontend 3000 (Vite dev server)
- Environment-specific configurations for development/production

**Development Workflow:**
- Hot reload enabled for both backend (uvicorn) and frontend (Vite)
- API proxy configuration in vite.config.js for seamless development
- Automatic code formatting with prettier and ESLint
- Database migration workflow with alembic commands

**Testing Strategy:**
- Backend testing scripts for debugging specific functionality
- Test data creation scripts for development environment
- API endpoint testing with detailed error reporting
- Import/export functionality testing with sample files

**Security Considerations:**
- CORS configuration for cross-origin requests
- SQL injection prevention with SQLAlchemy ORM
- File type validation for uploads
- JWT token expiration and refresh mechanisms
- Role-based route protection on both backend and frontend

**Performance Optimizations:**
- Async database operations for better concurrency
- Redis caching for frequently accessed data
- Frontend code splitting and lazy loading
- Optimized database queries with proper indexing
- File upload streaming for large Excel files

## Coding Standards

**Language Requirements:**
- All frontend UI text, messages, and tooltips must be in Chinese (简体中文)
- All console.log debug messages must be in Chinese for consistency
- ElMessage notifications (success, warning, error) must be in Chinese
- Code comments can be in English or Chinese, but user-facing text must be Chinese
- Backend API error messages returned to frontend should be in Chinese when possible