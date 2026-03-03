# Project Context

## Purpose
Generator packing plan management system (发电机装箱清单管理) that manages packing lists for generator components with version control, Excel import/export, and visual drag-and-drop editing.

## Tech Stack

### Backend
- Python 3.x with FastAPI framework
- SQLAlchemy with async support (aiomysql driver)
- MySQL 8.0+ database
- Redis 6.0+ for caching and session management
- Alembic for database migrations
- JWT authentication with bcrypt password hashing
- Loguru for structured logging
- Pandas/OpenPyXL for Excel processing

### Frontend
- Vue 3 with Composition API
- Element Plus UI component library
- Pinia for state management
- Vue Router for navigation
- Vite for build tooling and dev server
- vuedraggable for drag-and-drop functionality
- Axios for HTTP client with interceptors
- unplugin-auto-import for component auto-importing

### Infrastructure
- Default ports: Backend 8000, Frontend 3000 (Vite dev)
- API proxy in vite.config.js for seamless development
- File uploads stored in `backend/uploads/` (max 10MB)

## Project Conventions

### Code Style
- **Backend**: Python with async/await patterns, type hints encouraged
- **Frontend**: Vue 3 Composition API, auto-imported components
- **Formatting**: Prettier and ESLint for frontend, follows PEP 8 for backend
- **Naming**:
  - Database: snake_case for tables/columns
  - API: camelCase for JSON responses
  - Frontend: camelCase for variables, PascalCase for components

### Architecture Patterns
- **Backend**:
  - Layered architecture: API → Services → Models
  - Async database operations throughout
  - Repository pattern with SQLAlchemy models
  - Middleware for CORS, authentication, logging
- **Frontend**:
  - Component-based with auto-import
  - Centralized state with Pinia stores
  - Composables for shared logic
  - Route-based code splitting

### Testing Strategy
- Backend testing scripts in `backend/` for debugging specific functionality
- Test data creation scripts for development environment
- API endpoint testing with detailed error reporting
- Import/export functionality testing with sample files
- Manual testing workflows for drag-and-drop visual editor

### Git Workflow
- Feature branches for new development
- Commit messages should be descriptive
- Database migrations via Alembic commands
- Environment-specific configurations (.env files)

## Domain Context

### Version Control System
- Packing plans have version numbers (v00, v01, v02...) with automatic incrementing
- Draft → Published → Archived status workflow
- Version history tracking with change logs and operation audit trail
- Each version is immutable once published

### Material Assignment Flow
1. Create/import materials from Excel or manual entry with data validation
2. Create containers/boxes for the packing plan with coding rules
3. Assign materials to containers using drag-and-drop visual editor
4. Real-time quantity editing and validation
5. Generate final packing lists and export to Excel with proper formatting

### Excel Integration
- Import existing packing lists to auto-generate complete plans
- Support for .xlsx and .xls formats with pandas/openpyxl
- Automatic data validation and error reporting with detailed feedback
- Smart column mapping and data normalization
- Export final packing lists with customizable templates

### Authentication & Permissions
- JWT token-based authentication with refresh token support
- Role-based access control: ADMIN and OPERATOR roles
- Session management with Redis caching for performance
- Password hashing with bcrypt for security

## Important Constraints

### Technical
- Requires MySQL 8.0+ and Redis 6.0+ for optimal performance
- File uploads limited to 10MB for Excel files
- Async operations required throughout backend
- Hot reload enabled for development (both backend and frontend)

### Business
- Multi-tenancy through project separation
- Audit logging required for all operations in operation_log table
- Version control is mandatory for packing plans
- Data integrity critical for material assignments

### Security
- CORS configuration for cross-origin requests
- SQL injection prevention via SQLAlchemy ORM
- File type validation for uploads
- JWT token expiration and refresh mechanisms
- Role-based route protection on backend and frontend

## External Dependencies

### Key Services
- MySQL database server (localhost:3306)
- Redis cache server for sessions and performance
- File system for upload storage (`backend/uploads/`)

### API Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Development Tools
- Alembic for database migrations
- Uvicorn for ASGI server (auto-reload in dev)
- Vite dev server with HMR (Hot Module Replacement)

### Database Schema
- Multi-table design with proper foreign key relationships
- Key tables: packing_plans, materials, containers, material_assignments, users, operation_log
- Comprehensive audit logging in operation_log table
- Version control tables for historical tracking
