@echo off
echo ================================================
echo 清除所有缓存并重启前端服务
echo ================================================
echo.

echo [1/5] 停止所有Node进程...
taskkill /F /IM node.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo [2/5] 清除Vite缓存...
if exist "node_modules\.vite" (
    rmdir /s /q "node_modules\.vite"
    echo Vite缓存已清除
) else (
    echo Vite缓存目录不存在，跳过
)

echo [3/5] 清除dist目录...
if exist "dist" (
    rmdir /s /q "dist"
    echo dist目录已清除
) else (
    echo dist目录不存在，跳过
)

echo [4/5] 等待3秒...
timeout /t 3 /nobreak >nul

echo [5/5] 重新启动开发服务器...
echo.
echo ================================================
echo 服务器启动中，请等待...
echo 启动完成后，请在浏览器中按 Ctrl+Shift+R 硬刷新
echo ================================================
echo.

npm run dev
