# 儋州市镇级违纪违法案件批量总结报告系统 - 部署指南

## 部署前准备

**目标环境要求：**
- 操作系统：Linux ARM64 (aarch64)
- Python：3.12+
- MySQL：8.0+（直接部署，非Docker）

## 快速部署

### 1. 复制部署包
```bash
cp -r /media/cdrom/deploy_package /opt/demo-report
cd /opt/demo-report
```

### 2. 确保 MySQL 已运行
```bash
systemctl status mysql
# 如未启动：systemctl start mysql
```

### 3. 创建数据库
```bash
mysql -u root -p
# 然后在 MySQL 中执行：
CREATE DATABASE demo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
exit;
```

### 4. 执行部署脚本
```bash
chmod +x deploy.sh
bash deploy.sh
```

脚本会询问 MySQL 连接信息（用户名、密码、主机地址、端口、数据库名）。

### 5. 配置 LLM API Key
```bash
vim .env
# 修改以下两项：
LLM_LIGHT_API_KEY=你的API密钥
LLM_HEAVY_API_KEY=你的API密钥
```

### 6. 启动服务
```bash
bash deploy.sh start
```

## 访问系统

浏览器打开：`http://服务器IP:8001`

## 常见问题

**asyncmy 安装失败？**
目标服务器需要安装编译工具链：
```bash
sudo apt install build-essential python3-dev   # Debian/Ubuntu
sudo yum install gcc python3-devel              # CentOS/RHEL
```

**服务启动失败？**
查看日志：`tail -f /opt/demo-report/server.log`

**查看服务状态？**
```bash
ps aux | grep uvicorn
```

**重启服务？**
```bash
cd /opt/demo-report
pkill -f uvicorn  # 停止现有进程
bash deploy.sh start
```

## 目录结构说明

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
