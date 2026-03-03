from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
from datetime import datetime
import os

from app.core.config import settings
from app.core.database import create_tables
from app.core.cache import init_cache, close_cache
from app.api import auth, materials, projects, packing_plans, upload, excel_import, box_codes, containers, material_assignments, users, packing_plan_versions, version_management, container_prefixes, batch_operations, draft_changes, project_materials
from app.api import settings as settings_api
from app.utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建数据库表
    logger.info("Creating database tables...")
    await create_tables()
    logger.info("Database tables created successfully")

    # 启动时初始化Redis缓存
    logger.info("Initializing cache...")
    await init_cache()
    logger.info("Cache initialization complete")

    yield

    # 关闭时清理资源
    logger.info("Closing cache...")
    await close_cache()
    logger.info("Application shutdown")

app = FastAPI(
    title="装箱清单管理系统",
    description="发电机装箱清单管理平台API",
    version="1.0.0",
    lifespan=lifespan
)

# Response compression middleware - compress responses > 1KB
# This reduces network transfer time by 60-80% for large JSON responses
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)

# 跨域中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 统一响应格式中间件
@app.middleware("http")
async def add_process_time_header(request, call_next):
    start_time = datetime.now()

    # Log DELETE requests with batch endpoint for debugging
    if request.method == "DELETE" and "/material-assignments/batch" in str(request.url):
        try:
            # Read the body
            body = await request.body()
            logger.info(f"[Middleware] DELETE {request.url}")
            logger.info(f"[Middleware] Body: {body}")
            logger.info(f"[Middleware] Content-Type: {request.headers.get('content-type')}")

            # Important: Create a new request with the body we just read
            # because body() can only be called once
            from starlette.requests import Request
            async def receive():
                return {"type": "http.request", "body": body}
            request = Request(request.scope, receive=receive)
        except Exception as e:
            logger.error(f"[Middleware] Error reading body: {e}")

    response = await call_next(request)
    process_time = datetime.now() - start_time
    response.headers["X-Process-Time"] = str(process_time.total_seconds())
    return response

# 全局异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "code": exc.status_code,
            "message": exc.detail,
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "code": 500,
            "message": "Internal server error",
            "timestamp": datetime.now().isoformat()
        }
    )

# 路由注册
# 重要：批量操作路由必须在具体资源路由之前注册，避免路径参数冲突
# 例如：/material-assignments/batch 必须在 /material-assignments/{assignment_id} 之前匹配
app.include_router(batch_operations.router, prefix="/api", tags=["批量操作"])

# 其他路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(projects.router, prefix="/api/projects", tags=["项目管理"])
app.include_router(materials.router, prefix="/api/materials", tags=["物料管理"])
app.include_router(packing_plans.router, prefix="/api/packing-plans", tags=["装箱方案"])
app.include_router(upload.router, prefix="/api/upload", tags=["文件上传下载"])
app.include_router(excel_import.router, prefix="/api/excel-import", tags=["Excel导入"])
app.include_router(box_codes.router, prefix="/api/box-codes", tags=["箱号编码"])
app.include_router(containers.router, prefix="/api/containers", tags=["容器管理"])
app.include_router(material_assignments.router, prefix="/api/material-assignments", tags=["物料分配"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(packing_plan_versions.router, prefix="/api/packing-plans", tags=["装箱方案版本管理"])
app.include_router(version_management.router, prefix="/api/version-management", tags=["版本管理"])
app.include_router(settings_api.router, prefix="/api", tags=["系统设置"])
app.include_router(container_prefixes.router, prefix="/api/container-prefixes", tags=["箱件前缀管理"])
app.include_router(draft_changes.router, prefix="/api", tags=["草稿变更记录"])
app.include_router(project_materials.router, prefix="/api/project-materials", tags=["项目物料对比"])

@app.get("/api")
async def root():
    return {
        "message": "装箱清单管理系统API",
        "version": settings.VERSION,
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# 配置静态文件服务
frontend_dist_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
if os.path.exists(frontend_dist_path):
    app.mount("/", StaticFiles(directory=frontend_dist_path, html=True), name="static")

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )