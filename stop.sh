#!/bin/bash
# HS-Classifier 停止脚本

echo "停止 HS-Classifier..."

# 停止后台进程
pkill -f "uvicorn app.main:app" 2>/dev/null
pkill -f "vite" 2>/dev/null

# 停止 Docker 容器（如果有）
docker compose down 2>/dev/null || true

echo "已停止"
