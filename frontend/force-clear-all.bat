@echo off
echo ================================================
echo 强制清除所有缓存（包括node_modules）
echo 警告：这将删除node_modules，需要重新npm install
echo ================================================
echo.

set /p confirm="确认要执行吗？(Y/N): "
if /i not "%confirm%"=="Y" (
    echo 操作已取消
    pause
    exit /b
)

echo.
echo [1/6] 停止所有Node进程...
taskkill /F /IM node.exe >nul 2>&1
timeout /t 2 /nobreak >nul

echo [2/6] 清除node_modules...
if exist "node_modules" (
    echo 正在删除node_modules（这可能需要几分钟）...
    rmdir /s /q "node_modules"
    echo node_modules已清除
) else (
    echo node_modules不存在，跳过
)

echo [3/6] 清除package-lock.json...
if exist "package-lock.json" (
    del /f /q "package-lock.json"
    echo package-lock.json已删除
)

echo [4/6] 清除dist目录...
if exist "dist" (
    rmdir /s /q "dist"
    echo dist目录已清除
)

echo [5/6] 重新安装依赖...
echo 正在运行 npm install（这可能需要几分钟）...
call npm install

echo [6/6] 启动开发服务器...
echo.
echo ================================================
echo 所有缓存已清除，正在启动服务器...
echo 启动完成后，请在浏览器中按 Ctrl+Shift+R 硬刷新
echo ================================================
echo.

npm run dev
