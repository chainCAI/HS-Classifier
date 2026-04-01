#!/bin/bash
# HS-Classifier 开发模式启动脚本

set -e

echo "=========================================="
echo "  HS-Classifier 开发环境启动"
echo "=========================================="

# 检查 .env
if [ ! -f .env ]; then
    echo "警告: .env 文件不存在，从 .env.example 复制"
    cp .env.example .env
    echo "请编辑 .env 填入 BAILIAN_API_KEY"
fi

# 后端
echo ""
echo "[1/2] 启动后端 (FastAPI)..."
cd backend
pip install -q -r requirements.txt 2>/dev/null || true

# 首次运行：初始化数据库和导入数据
if [ ! -f data/hs_classifier.db ] || [ ! -s data/hs_classifier.db ]; then
    echo "  首次运行，初始化数据库..."
    python scripts/init_db.py
    if [ -f ../明确商品编码库.xlsx ]; then
        echo "  导入Excel数据..."
        python scripts/import_data.py
    fi
fi

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# 前端
echo "[2/2] 启动前端 (Vite)..."
cd frontend
if [ ! -d node_modules ]; then
    echo "  安装前端依赖..."
    npm install
fi
npx vite --host 0.0.0.0 --port 3000 &
FRONTEND_PID=$!
cd ..

echo ""
echo "=========================================="
echo "  启动完成！"
echo "=========================================="
echo ""
echo "  前端: http://localhost:3000"
echo "  后端: http://localhost:8000"
echo "  API文档: http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止所有服务"

# 等待
wait
