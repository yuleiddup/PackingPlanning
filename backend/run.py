#!/usr/bin/env python3
"""
开发环境启动脚本
"""

import sys
import uvicorn
from app.core.config import settings

# Windows 平台特殊处理：抑制 ConnectionResetError 警告
if sys.platform == "win32":
    import asyncio

    # 自定义异常处理器，忽略 ConnectionResetError
    def windows_exception_handler(loop, context):
        exception = context.get("exception")
        if isinstance(exception, ConnectionResetError):
            # 忽略 Windows 上常见的连接重置错误
            return
        # 其他异常使用默认处理
        loop.default_exception_handler(context)

    # 设置事件循环策略
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if not settings.DEBUG else "debug",
    )
