#!/bin/bash
set -e

echo "============================================"
echo "  DEMO V3 离线部署 - Linux ARM64"
echo "  数据库: MySQL (直接部署)"
echo "============================================"
echo ""

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
cd "$SCRIPT_DIR"

# 1. 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 python3，请先安装 Python 3.12+"
    exit 1
fi

# 2. 创建虚拟环境
echo "[1/4] 创建 Python 虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 3. 从本地 wheels 安装依赖
echo "[2/4] 安装 Python 依赖（离线）..."
if [ -d "wheels" ] && [ "$(ls -A wheels 2>/dev/null)" ]; then
    pip install --no-index --find-links=wheels -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "  部分包离线安装失败，尝试在线安装缺失的包..."
        pip install -r requirements.txt
    fi
else
    echo "  wheels/ 目录为空，尝试从 PyPI 在线安装..."
    pip install -r requirements.txt
fi

# 4. 配置 MySQL 连接
echo "[3/4] 配置数据库连接..."
echo ""
echo "请输入 MySQL 连接信息（正式环境 MySQL 为直接部署）："
echo ""

read -p "MySQL 用户名 (默认: root): " db_user
db_user=${db_user:-root}

read -s -p "MySQL 密码: " db_pass
echo ""

read -p "MySQL 主机地址 (默认: localhost): " db_host
db_host=${db_host:-localhost}

read -p "MySQL 端口 (默认: 3306): " db_port
db_port=${db_port:-3306}

read -p "数据库名 (默认: demo_v3): " db_name
db_name=${db_name:-demo_v3}

DB_URL="mysql+asyncmy://${db_user}:${db_pass}@${db_host}:${db_port}/${db_name}"

echo ""
echo "DATABASE_URL: mysql+asyncmy://${db_user}:***@${db_host}:${db_port}/${db_name}"
echo ""

# 验证 MySQL 连接
echo "验证 MySQL 连接..."
if command -v mysql &> /dev/null; then
    if mysql -u"${db_user}" -p"${db_pass}" -h"${db_host}" -P"${db_port}" -e "USE ${db_name};" 2>/dev/null; then
        echo "  MySQL 连接成功，数据库 ${db_name} 已存在"
    else
        echo "  数据库 ${db_name} 不存在，尝试创建..."
        if mysql -u"${db_user}" -p"${db_pass}" -h"${db_host}" -P"${db_port}" -e "CREATE DATABASE ${db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" 2>/dev/null; then
            echo "  数据库 ${db_name} 创建成功"
        else
            echo "  警告: 无法创建数据库，请手动执行:"
            echo "    mysql -u root -p -e \"CREATE DATABASE ${db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\""
        fi
    fi
else
    echo "  警告: 未找到 mysql 客户端，跳过连接验证"
    echo "  请确保 MySQL 已运行且数据库 ${db_name} 已创建"
fi

# 5. 配置 .env
echo ""
echo "[4/4] 配置环境变量..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  已从 .env.example 创建 .env"
fi

# 更新数据库连接串
sed -i "s|^DATABASE_URL=.*|DATABASE_URL=${DB_URL}|" .env
echo "  已更新 DATABASE_URL"

echo ""
echo "============================================"
echo "  环境配置完成！"
echo ""
echo "  请编辑 .env 文件配置 LLM API Key："
echo "    vim ${SCRIPT_DIR}/.env"
echo ""
echo "  必填项："
echo "    LLM_LIGHT_API_KEY=你的API密钥"
echo "    LLM_HEAVY_API_KEY=你的API密钥"
echo ""
echo "  配置完成后，启动服务："
echo "    source venv/bin/activate"
echo "    nohup venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8001 > server.log 2>&1 &"
echo ""
echo "  或直接运行: bash deploy.sh start"
echo "============================================"

# 如果带 start 参数，直接启动
if [ "$1" = "start" ]; then
    echo ""
    echo "启动后端服务..."
    nohup venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8001 > server.log 2>&1 &
    echo "后端已启动，日志: server.log"
    echo "访问地址: http://$(hostname -I | awk '{print $1}'):8001"
fi
