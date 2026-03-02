# External Integrations

**Analysis Date:** 2026-03-02

## APIs & External Services

**Internal REST API:**
- FastAPI backend - Full REST API for packing plan management
  - SDK/Client: axios (frontend)
  - Auth: JWT Bearer token in Authorization header
  - Base URL: `/api` (proxied in development from port 3000 to 8000)
  - Endpoints: auth, projects, materials, packing-plans, containers, material-assignments, users, excel-import, upload, settings, version-management

**No External Third-Party APIs:**
- System is self-contained with no external API dependencies
- All functionality implemented internally

## Data Storage

**Databases:**
- MySQL 8.0+
  - Connection: `DATABASE_URL` environment variable
  - Client: SQLAlchemy 2.0.23 with aiomysql 0.2.0 async driver
  - Connection string format: `mysql+aiomysql://user:password@host:port/database`
  - Pool configuration: size=10, max_overflow=20, pool_recycle=180s, pool_pre_ping=True
  - Migration tool: Alembic 1.12.1

**File Storage:**
- Local filesystem
  - Upload directory: `./uploads` (configurable via `UPLOAD_DIR` env var)
  - Max file size: 10MB (configurable via `MAX_FILE_SIZE`)
  - Supported formats: .xlsx, .xls (Excel files)
  - Static files: Frontend dist served from `frontend/dist`

**Caching:**
- Redis 6.0+
  - Connection: `REDIS_URL` environment variable (e.g., `redis://localhost:6379`)
  - Client: redis.asyncio 5.0.1
  - TTL: 5 minutes default for reference data
  - Graceful fallback: System operates without Redis if unavailable
  - Cache keys: projects, materials, users lists
  - Implementation: `app/core/cache.py` with CacheManager class

## Authentication & Identity

**Auth Provider:**
- Custom JWT-based authentication
  - Implementation: `app/core/security.py` and `app/api/auth.py`
  - Token library: python-jose[cryptography] 3.3.0
  - Password hashing: passlib[bcrypt] 1.7.4
  - Token expiry: 1440 minutes (24 hours, configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)
  - Algorithm: HS256
  - Secret key: Configured via `SECRET_KEY` environment variable
  - Token format: Bearer token in Authorization header
  - Frontend storage: Pinia auth store (`@/store/auth`)
  - Auto-logout: 401/403 responses trigger logout and redirect to login

**User Roles:**
- ADMIN - Full system access
- OPERATOR - Limited operational access
- Role-based access control implemented in backend

## Monitoring & Observability

**Error Tracking:**
- None (no external service integration)
- Errors logged locally via loguru

**Logs:**
- Backend: loguru 0.7.2 with structured logging
  - Log directory: `backend/logs/`
  - Features: rotation, structured output, async support
- Frontend: Browser console with different log levels
- Request timing: X-Process-Time header added to all responses

## CI/CD & Deployment

**Hosting:**
- Not configured (local development setup)
- Frontend can be served as static files from `frontend/dist`
- Backend supports ASGI deployment via Uvicorn

**CI Pipeline:**
- None configured

## Environment Configuration

**Required env vars:**
- `DATABASE_URL` - MySQL connection string (required)
- `SECRET_KEY` - JWT signing key (required, change in production)
- `REDIS_URL` - Redis connection string (optional, graceful fallback)
- `DEBUG` - Debug mode flag (default: false)
- `HOST` - Server bind address (default: 0.0.0.0)
- `PORT` - Server port (default: 8000)
- `ALGORITHM` - JWT algorithm (default: HS256)
- `ACCESS_TOKEN_EXPIRE_MINUTES` - Token expiry (default: 1440)
- `ALLOWED_HOSTS` - CORS allowed origins (default: ["*"])
- `UPLOAD_DIR` - File upload directory (default: ./uploads)
- `MAX_FILE_SIZE` - Max upload size in bytes (default: 10485760)

**Secrets location:**
- Backend: `.env` file (not committed, `.env.example` provided)
- Frontend: No secrets stored (uses backend API)

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

## Middleware & Cross-Cutting Concerns

**CORS:**
- Configured via FastAPI CORSMiddleware
- Origins: Controlled by `ALLOWED_HOSTS` environment variable
- Credentials: Enabled
- Methods: All allowed
- Headers: All allowed

**Compression:**
- GZipMiddleware enabled for responses >1KB
- Compression level: 6
- Reduces network transfer by 60-80% for large JSON responses

**Request Proxying:**
- Development: Vite dev server proxies `/api` requests to backend (port 3000 → 8000)
- Production: Backend serves frontend static files and API from same origin

**Session Management:**
- Stateless JWT tokens (no server-side sessions)
- Redis caching for frequently accessed data (optional)
- Token refresh not implemented (tokens expire after 24 hours)

---

*Integration audit: 2026-03-02*
