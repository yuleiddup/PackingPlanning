# Technology Stack

**Analysis Date:** 2026-03-02

## Languages

**Primary:**
- Python 3.12.6 - Backend API and business logic
- JavaScript (ES6+) - Frontend application

**Secondary:**
- SQL - Database schema and migrations
- HTML/CSS - Frontend markup and styling

## Runtime

**Environment:**
- Python 3.12.6 (backend)
- Node.js v20.12.0 (frontend build and development)

**Package Manager:**
- pip (Python) - Backend dependency management
- npm (Node.js) - Frontend dependency management
- Lockfile: `package-lock.json` present (frontend), no Python lockfile

## Frameworks

**Core:**
- FastAPI 0.104.1 - Async Python web framework for REST API
- Vue.js 3.3.8 - Progressive JavaScript framework with Composition API
- SQLAlchemy 2.0.23 - Async ORM for database operations
- Pinia 2.1.7 - State management for Vue 3

**Testing:**
- pytest 7.4.3 - Python testing framework
- pytest-asyncio 0.21.1 - Async test support

**Build/Dev:**
- Vite 5.4.19 - Frontend build tool with hot module replacement
- Uvicorn 0.24.0 - ASGI server for FastAPI
- Alembic 1.12.1 - Database migration tool

## Key Dependencies

**Critical:**
- aiomysql 0.2.0 - Async MySQL driver for SQLAlchemy
- redis 5.0.1 - Caching layer with graceful fallback
- python-jose[cryptography] 3.3.0 - JWT token generation and validation
- passlib[bcrypt] 1.7.4 - Password hashing with bcrypt
- pandas 2.2.0+ - Excel data processing and manipulation
- openpyxl 3.1.2 - Excel .xlsx file reading/writing
- xlrd 2.0.1 - Legacy Excel .xls file reading

**Infrastructure:**
- pydantic 2.5.0 - Data validation and settings management
- pydantic-settings 2.0.3 - Environment configuration
- python-dotenv 1.0.0 - Environment variable loading
- loguru 0.7.2 - Structured logging with rotation
- httpx 0.25.2 - Async HTTP client

**Frontend UI:**
- Element Plus 2.4.4 - Vue 3 component library
- @element-plus/icons-vue 2.1.0 - Icon components
- axios 1.6.2 - HTTP client with interceptors
- vue-router 4.2.5 - Client-side routing
- vuedraggable 4.1.0 - Drag-and-drop functionality
- vue-virtual-scroller 2.0.0-beta.8 - Virtual scrolling for large lists
- dayjs 1.11.10 - Date/time manipulation
- lodash-es 4.17.21 - Utility functions

**Frontend Dev Tools:**
- @vitejs/plugin-vue 4.6.2 - Vue 3 plugin for Vite
- unplugin-auto-import 0.16.7 - Auto-import Vue APIs
- unplugin-vue-components 0.25.2 - Auto-import components
- unplugin-element-plus 0.8.0 - Element Plus optimization
- eslint 8.54.0 - JavaScript linting
- prettier 3.1.0 - Code formatting
- sass 1.69.5 - CSS preprocessing

## Configuration

**Environment:**
- Backend uses `.env` file for configuration (`.env.example` provided)
- Key variables: DATABASE_URL, REDIS_URL, SECRET_KEY, JWT settings, CORS, file upload limits
- Frontend uses Vite environment variables and proxy configuration
- Configuration managed via `pydantic-settings` with type validation

**Build:**
- `vite.config.js` - Frontend build configuration with proxy, aliases, code splitting
- `alembic.ini` - Database migration configuration
- `pyproject.toml` - Python project metadata and dependencies
- `package.json` - Frontend dependencies and scripts

## Platform Requirements

**Development:**
- Python 3.12+ with virtual environment support
- Node.js 20.x for frontend development
- MySQL 8.0+ database server
- Redis 6.0+ (optional, graceful fallback if unavailable)
- Windows/Linux/macOS compatible

**Production:**
- ASGI-compatible server (Uvicorn recommended)
- MySQL 8.0+ with connection pooling
- Redis for caching (optional but recommended)
- Static file serving for frontend dist
- CORS configuration for cross-origin requests

---

*Stack analysis: 2026-03-02*
