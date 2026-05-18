@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ============================================
echo   DEMO V3 离线部署打包脚本
echo   目标架构: Linux ARM64 (aarch64)
echo   数据库: MySQL (直接部署，不包含Docker镜像)
echo ============================================
echo.

set PKG_DIR=deploy_package
set PYTHON_VER=3.12

if exist %PKG_DIR% (
    echo 清理旧打包目录...
    rmdir /s /q %PKG_DIR%
)
mkdir %PKG_DIR%

echo [1/5] 构建前端...
cd frontend
call npm run build
if errorlevel 1 (
    echo 前端构建失败！
    pause
    exit /b 1
)
cd ..
echo       前端构建完成: frontend/dist/

echo [2/5] 下载 Python 依赖 (linux/aarch64)...
mkdir %PKG_DIR%\wheels
pip download -r requirements.txt -d %PKG_DIR%\wheels --platform manylinux2014_aarch64 --python-version %PYTHON_VER% --only-binary=:all:
if errorlevel 1 (
    echo 部分包无预编译wheel，尝试下载源码包...
    pip download -r requirements.txt -d %PKG_DIR%\wheels --platform manylinux2014_aarch64 --python-version %PYTHON_VER%
)
echo       依赖下载完成: %PKG_DIR%/wheels/

echo [3/5] 复制后端代码...
xcopy /e /i /q app %PKG_DIR%\app\
xcopy /e /i /q prompts %PKG_DIR%\prompts\
copy requirements.txt %PKG_DIR%\
copy .env %PKG_DIR%\.env.example

echo [4/5] 复制前端构建产物...
mkdir %PKG_DIR%\frontend\dist
xcopy /e /i /q frontend\dist %PKG_DIR%\frontend\dist\

echo [5/5] 生成部署脚本...
(
echo #!/bin/bash
echo set -e
echo.
echo echo "============================================"
echo echo "  DEMO V3 离线部署 - Linux ARM64"
echo echo "  数据库: MySQL ^(直接部署^)"
echo echo "============================================"
echo.
echo SCRIPT_DIR=$^(cd "$^(dirname "$0"^)" ^&^& pwd^)
echo cd "$SCRIPT_DIR"
echo.
echo if ! command -v python3 ^&^> /dev/null; then
echo     echo "错误: 未找到 python3，请先安装 Python 3.12+"
echo     exit 1
echo fi
echo.
echo echo "[1/4] 创建 Python 虚拟环境..."
echo python3 -m venv venv
echo source venv/bin/activate
echo.
echo echo "[2/4] 安装 Python 依赖（离线）..."
echo if [ -d "wheels" ] ^&^& [ "$^(ls -A wheels 2^>/dev/null^)" ]; then
echo     pip install --no-index --find-links=wheels -r requirements.txt
echo else
echo     echo "  wheels/ 目录为空，尝试从 PyPI 在线安装..."
echo     pip install -r requirements.txt
echo fi
echo if [ $? -ne 0 ]; then
echo     echo "错误: 依赖安装失败"
echo     exit 1
echo fi
echo.
echo echo "[3/4] 配置数据库连接..."
echo echo ""
echo echo "请输入 MySQL 连接信息（正式环境 MySQL 为直接部署）："
echo echo ""
echo.
echo read -p "MySQL 用户名 ^(默认: root^): " db_user
echo db_user=$^{db_user:-root^}
echo.
echo read -s -p "MySQL 密码: " db_pass
echo echo ""
echo.
echo read -p "MySQL 主机地址 ^(默认: localhost^): " db_host
echo db_host=$^{db_host:-localhost^}
echo.
echo read -p "MySQL 端口 ^(默认: 3306^): " db_port
echo db_port=$^{db_port:-3306^}
echo.
echo read -p "数据库名 ^(默认: demo_v3^): " db_name
echo db_name=$^{db_name:-demo_v3^}
echo.
echo DB_URL="mysql+asyncmy://$^{db_user^}:$^{db_pass^}@$^{db_host^}:$^{db_port^}/$^{db_name^}"
echo.
echo echo ""
echo echo "DATABASE_URL: mysql+asyncmy://$^{db_user^}:***@$^{db_host^}:$^{db_port^}/$^{db_name^}"
echo echo ""
echo.
echo echo "验证 MySQL 连接..."
echo if command -v mysql ^&^> /dev/null; then
echo     if mysql -u"$^{db_user^}" -p"$^{db_pass^}" -h"$^{db_host^}" -P"$^{db_port^}" -e "USE $^{db_name^};" 2^>/dev/null; then
echo         echo "  MySQL 连接成功，数据库 $^{db_name^} 已存在"
echo     else
echo         echo "  数据库 $^{db_name^} 不存在，尝试创建..."
echo         if mysql -u"$^{db_user^}" -p"$^{db_pass^}" -h"$^{db_host^}" -P"$^{db_port^}" -e "CREATE DATABASE $^{db_name^} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" 2^>/dev/null; then
echo             echo "  数据库 $^{db_name^} 创建成功"
echo         else
echo             echo "  警告: 无法创建数据库，请手动执行"
echo         fi
echo     fi
echo else
echo     echo "  警告: 未找到 mysql 客户端，跳过连接验证"
echo fi
echo.
echo echo "[4/4] 配置环境变量..."
echo if [ ! -f .env ]; then
echo     cp .env.example .env
echo fi
echo sed -i "s|^DATABASE_URL=.*|DATABASE_URL=$^{DB_URL^}|" .env
echo echo "  已更新 DATABASE_URL"
echo.
echo echo ""
echo echo "============================================"
echo echo "  环境配置完成！请编辑 .env 配置 LLM API Key"
echo echo "  配置完成后启动: bash deploy.sh start"
echo echo "============================================"
echo.
echo if [ "$1" = "start" ]; then
echo     echo "启动后端服务..."
echo     nohup venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8001 ^> server.log 2^>^&1 ^
echo     echo "访问地址: http://$^(hostname -I ^| awk '{print $1}'^):8001"
echo fi
) > %PKG_DIR%\deploy.sh

echo.
echo ============================================
echo   打包完成！
echo   输出目录: %PKG_DIR%/
echo.
echo   目录结构:
echo     %PKG_DIR%/app/          后端代码
echo     %PKG_DIR%/prompts/      Prompt 文件
echo     %PKG_DIR%/frontend/dist/ 前端构建产物
echo     %PKG_DIR%/wheels/       Python 依赖 (ARM64)
echo     %PKG_DIR%/deploy.sh     一键部署脚本
echo     %PKG_DIR%/requirements.txt
echo     %PKG_DIR%/.env.example
echo.
echo   注意: 正式环境 MySQL 为直接部署
echo         打包不包含 Docker MySQL 镜像
echo.
echo   下一步: 将 %PKG_DIR% 目录刻录光盘
echo   目标机器执行: bash deploy.sh
echo ============================================
pause
