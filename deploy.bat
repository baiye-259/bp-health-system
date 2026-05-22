@echo off
REM ============================================================
REM  高血压知识库 API — 自动化部署脚本 (Windows)
REM  使用方法: deploy.bat
REM ============================================================

echo 🔍 检查 Python 环境...

where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo    ❌ 未找到 Python，请先安装 Python 3.9+
    echo       下载地址: https://www.python.org/downloads/
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo    ✅ Python 已找到: %PYVER%

echo.
echo 📦 安装依赖...
python -m pip install -r requirements.txt --quiet

echo.
echo 🧪 运行测试...
python -m pytest test_api.py -v --tb=short

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ 后端测试全部通过！
    echo.
    echo 📋 接下来的手动步骤：
    echo    1. 将代码推送到 GitHub: git push origin main
    echo    2. 登录 Vercel (https://vercel.com) 并导入此仓库
    echo    3. 点击 Deploy 按钮完成部署
    echo.
    echo 💡 提示: Vercel 会自动检测 vercel.json 并使用 @vercel/python 构建
) else (
    echo.
    echo ❌ 测试失败，请检查 test_api.py 的输出
    exit /b 1
)
