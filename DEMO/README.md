# 儋州市镇级违纪违法案件批量总结报告系统 - 部署指南

> 目标平台：Linux x86_64 | Python 3.12 | MySQL 8.0+（直接部署）

## 部署步骤

### 1. 确保 MySQL 已运行并创建数据库

```bash
systemctl status mysql
# 如未启动：systemctl start mysql

mysql -u root -p
# 在 MySQL 中执行：
CREATE DATABASE demo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 复制部署包到服务器

```bash
cp -r /media/cdrom/deploy_package_x86 /opt/demo-report
cd /opt/demo-report
```

### 3. 执行部署脚本

```bash
chmod +x deploy.sh
bash deploy.sh
```

脚本会交互式询问 MySQL 连接信息（用户名、密码、主机、端口、数据库名），自动验证连接并尝试建库。

### 4. 配置 LLM API Key

```bash
vim .env
# 修改以下三项：
DATABASE_URL=mysql+asyncmy://root:你的密码@localhost:3306/demo_v3   #确保一定创建的库名是demo_v3
LLM_LIGHT_API_KEY=你的API密钥
LLM_HEAVY_API_KEY=你的API密钥
```

### 5. 启动服务

```bash
bash deploy.sh start
```

## 访问系统

浏览器打开：`http://服务器IP:8001`

## 常用运维命令

| 操作 | 命令 |
|------|------|
| 查看日志 | `tail -f /opt/demo-report/server.log` |
| 查看进程 | `ps aux \| grep uvicorn` |
| 停止服务 | `pkill -f uvicorn` |
| 重启服务 | `pkill -f uvicorn && bash deploy.sh start` |

## 目录结构

| 目录/文件 | 说明 |
|----------|------|
| `app/` | 后端 Python 代码 |
| `prompts/` | LLM Prompt 模板文件 |
| `frontend/dist/` | 前端构建产物 |
| `wheels/` | Python 依赖包（离线安装用） |
| `.env.example` | 环境变量模板 |
| `.env` | 实际配置文件（自动生成） |
| `deploy.sh` | 一键部署脚本 |
| `requirements.txt` | 依赖清单 |
