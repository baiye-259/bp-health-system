#!/bin/bash
# ============================================================
#  高血压知识库 API — 自动化部署脚本 (macOS / Linux)
#  使用方法: bash deploy.sh
# ============================================================
set -e

echo "🔍 检查 Python 环境..."
if command -v python3 &> /dev/null; then
    PYTHON=python3
    echo "   ✅ python3 已找到: $(python3 --version)"
elif command -v python &> /dev/null; then
    PYTHON=python
    echo "   ✅ python 已找到: $(python --version)"
else
    echo "   ❌ 未找到 Python，请先安装 Python 3.9+"
    echo "      下载地址: https://www.python.org/downloads/"
    exit 1
fi

echo ""
echo "📦 安装依赖..."
$PYTHON -m pip install -r requirements.txt --quiet

echo ""
echo "🧪 运行测试..."
if $PYTHON -m pytest test_api.py -v --tb=short; then
    echo ""
    echo "✅ 后端测试全部通过！"
    echo ""
    echo "📋 接下来的手动步骤："
    echo "   1. 将代码推送到 GitHub: git push origin main"
    echo "   2. 登录 Vercel (https://vercel.com) 并导入此仓库"
    echo "   3. 点击 Deploy 按钮完成部署"
    echo ""
    echo "💡 提示: Vercel 会自动检测 vercel.json 并使用 @vercel/python 构建"
else
    echo ""
    echo "❌ 测试失败，请检查 test_api.py 的输出"
    exit 1
fi
