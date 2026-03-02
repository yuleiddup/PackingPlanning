# Coding Conventions

**Analysis Date:** 2026-03-02

## Naming Patterns

**Files:**
- Backend Python: snake_case for modules - `auth_service.py`, `material_service.py`, `packing_plan_service.py`
- Frontend Vue: PascalCase for components - `BoxCodeSelector.vue`, `ImportDialog.vue`, `MaterialForm.vue`
- Frontend JavaScript: camelCase for utilities - `debounce.js`, `projectUtils.js`, `packaging-diagnostics.js`
- API modules: kebab-case - `container-prefixes.js`, `container-code-rules.js`
- Test files: `test_*.py` prefix pattern - `test_main.py`, `test_import_debug.py`, `test_excel_export.py`

**Functions:**
- Backend: snake_case - `get_materials()`, `create_user()`, `authenticate_user()`, `batch_delete_materials()`
- Frontend: camelCase - `handleLogin()`, `handleRegister()`, `getCurrentUser()`, `validateEmail()`

**Variables:**
- Backend: snake_case - `db_material`, `user_create`, `material_ids`, `old_data`, `new_data`
- Frontend: camelCase - `loginForm`, `registerForm`, `activeTab`, `loading`, `authStore`

**Types:**
- Backend Pydantic schemas: PascalCase - `UserCreate`, `UserUpdate`, `UserResponse`, `MaterialCreate`, `MaterialListResponse`
- Backend SQLAlchemy models: PascalCase - `User`, `Material`, `PackingPlan`, `Container`, `MaterialAssignment`
- Backend Enums: PascalCase with UPPER_CASE values - `UserRole.ADMIN`, `UserStatus.ACTIVE`, `ChangeType.MATERIAL_DELETED`

## Code Style

**Formatting:**
- Backend: No explicit formatter configured, follows PEP 8 conventions
- Frontend: Prettier configured via `package.json` with command `npm run format`
- Indentation: 2 spaces for Vue/JavaScript, 4 spaces for Python (PEP 8 standard)

**Linting:**
- Backend: No explicit linter configuration found
- Frontend: ESLint configured with `eslint-plugin-vue` for Vue 3 support
- Command: `npm run lint` with auto-fix enabled via `--fix` flag

## Import Organization

**Backend Order:**
1. Standard library imports - `from datetime import datetime`, `from typing import List, Optional`
2. Third-party framework imports - `from fastapi import APIRouter, Depends`, `from sqlalchemy import select`
3. Local application imports - `from app.core.database import get_db`, `from app.models.user import User`

**Frontend Order:**
1. Vue core imports - `import { ref, reactive } from 'vue'`, `import { useRouter } from 'vue-router'`
2. Third-party UI library imports - `import { ElMessage } from 'element-plus'`
3. Local imports with @ alias - `import { useAuthStore } from '@/store/auth'`, `import api from '@/services/api'`

**Path Aliases:**
- Frontend: `@` maps to `src/` directory configured in `vite.config.js`
- Backend: Absolute imports from `app/` package root

## Error Handling

**Backend Patterns:**
- HTTPException for API errors with status codes and detail messages
- Custom exceptions for domain logic - `UnassignedMaterialsError` with `to_dict()` method for JSON serialization
- Service layer returns `None` for not found, raises exceptions for validation errors
- Global exception handlers in `app/main.py` for HTTPException and generic Exception

**Frontend Patterns:**
- Try-catch blocks with async/await for API calls
- Return success/failure objects - `{ success: true }` or `{ success: false, message: '...' }`
- Axios interceptors handle HTTP status codes centrally in `services/api.js`
- ElMessage for user-facing error notifications in Chinese

**Status Code Handling:**
- 401: Token expired, logout and redirect to login
- 403: Permission denied, logout and redirect to login
- 404: Resource not found
- 422: Validation errors, handled by individual components
- 500: Server internal error

## Logging

**Backend Framework:** loguru

**Configuration:**
- Console output with color formatting and DEBUG/INFO level based on settings
- File rotation: `logs/app.log` (10 MB rotation, 7 days retention)
- Error-specific log: `logs/error.log` (10 MB rotation, 30 days retention)
- Format: `{time} | {level} | {name}:{function}:{line} - {message}`

**Frontend Patterns:**
- `console.log()` for debugging with Chinese messages - "路由守卫: 导航从", "认证状态:", "API调用摘要:"
- `console.error()` for error logging with detailed context
- Emoji prefixes for visual categorization - "🔄", "✅", "❌", "💥", "📊"
- Structured logging with objects for complex data

## Comments

**When to Comment:**
- Complex business logic requiring explanation
- Foreign key constraint handling - extensive comments in `material_service.py` delete methods
- Performance optimizations - "Use joinedload for project relationship (one-to-many is optimal for joined)"
- API behavior notes - "422验证错误：由各组件自行处理错误消息，不在此显示"

**JSDoc/TSDoc:**
- Not consistently used in frontend
- Backend uses docstrings for service methods - `"""获取物料列表 - Optimized with eager loading"""`
- Parameter documentation in docstrings with Args sections

## Function Design

**Size:**
- Backend service methods range from 10-100 lines
- Complex operations like `delete_material()` and `batch_delete_materials()` exceed 100 lines with extensive documentation
- Frontend component methods typically 10-30 lines

**Parameters:**
- Backend: Type hints required - `async def get_materials(db: AsyncSession, skip: int = 0, limit: int = 50)`
- Optional parameters with defaults - `plan_id: Optional[int] = None`, `user_id: Optional[int] = None`
- Frontend: No type annotations, rely on JSDoc or inline comments

**Return Values:**
- Backend: Type hints for return values - `-> Optional[Material]`, `-> MaterialListResponse`, `-> bool`
- Pydantic models for structured responses
- Frontend: Implicit returns, typically objects or promises

## Module Design

**Backend Exports:**
- Service classes with static methods - `class MaterialService:`, `class AuthService:`
- Router instances - `router = APIRouter()`
- Models and schemas exported via `__init__.py` barrel files

**Frontend Exports:**
- Named exports for API functions - `export const userApi = { ... }`
- Default exports for Vue components and stores - `export default api`, `export const useAuthStore = defineStore(...)`

**Barrel Files:**
- Backend: `app/models/__init__.py`, `app/services/__init__.py`
- Frontend: Not used, direct imports preferred

## Language Requirements

**User-Facing Content:**
- All UI text, messages, and tooltips must be in Chinese (简体中文)
- ElMessage notifications in Chinese - "登录成功", "注册失败", "权限不足"
- Form validation messages in Chinese - "请输入用户名", "密码长度不能少于6位"
- API error messages returned to frontend in Chinese when possible

**Code and Debug:**
- Console.log debug messages in Chinese for consistency
- Code comments can be in English or Chinese
- Variable names and function names in English following conventions

## Async/Await Patterns

**Backend:**
- All database operations use async/await with AsyncSession
- Service methods are async - `async def get_materials(...)`, `async def create_user(...)`
- Use `await db.execute()`, `await db.commit()`, `await db.refresh()`

**Frontend:**
- API calls use async/await with try-catch
- Vue Composition API with async setup functions
- Pinia store actions are async for API interactions

## State Management

**Backend:**
- No global state, request-scoped dependencies via FastAPI Depends
- Database sessions managed per request
- Redis cache for session data (initialized in lifespan)

**Frontend:**
- Pinia stores for global state - `useAuthStore()`
- localStorage for token and user persistence
- Reactive state with Vue 3 Composition API - `ref()`, `reactive()`

## Middleware and Interceptors

**Backend:**
- CORS middleware for cross-origin requests
- GZip compression middleware for responses >1KB
- Custom middleware for request timing and logging
- Global exception handlers for consistent error responses

**Frontend:**
- Axios request interceptor adds Authorization header
- Axios response interceptor handles errors centrally
- Router guards for authentication and authorization checks

---

*Convention analysis: 2026-03-02*
