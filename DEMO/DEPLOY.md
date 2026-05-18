# 儋州市镇级违纪违法案件批量总结报告系统 — 部署说明

版本：V3.0 | 日期：2026-05-18

---

## 总流程概括

```bash
# 1. 创建数据库（MySQL 中执行）
CREATE DATABASE demo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 2. 获取代码
git clone https://github.com/EasonW3300/report_JW.git
cd report_JW/DEMO

# 3. 创建并激活虚拟环境
python -m venv venv
source venv/bin/activate

# 4. 安装后端依赖
pip install -r requirements.txt

# 5. 配置 .env（数据库连接串 + LLM 配置）

# 6. 构建前端（必须在启动后端之前）
cd frontend
npm install
npm run build
cd ..

# 7. 启动后端
uvicorn app.main:app --host 0.0.0.0 --port 8001

# 8. 访问 http://IP:8001
```

> 步骤 6 必须在步骤 7 之前执行。后端启动时会检测 `frontend/dist/` 目录并挂载为静态文件服务，若启动时该目录不存在则前端无法访问，需重启后端才能生效。

---

## 一、系统概述

本系统用于儋州市纪委对下辖 16 个镇和 3 个办事处的违纪违法案件进行批量分析，自动生成各区域总结报告。

处理流程：上传 Excel 案件总表 → 解析案件数据 → LLM 分类打标 → 按区域生成4章总结报告 → 前端展示进度与报告

技术栈：

- 后端：Python 3.9 + FastAPI + SQLAlchemy async
- 前端：Vue 3 + TypeScript + Tailwind CSS 4
- 数据库：MySQL 8.0（asyncmy 异步驱动）
- LLM：OpenAI 兼容接口（当前配置为 MiniMax M2.5）

---

## 二、环境要求

### 2.1 软件环境

| 软件 | 版本 | 备注 |
|------|------|------|
| Python | 3.9.x | 3.10+ 未验证 |
| Node.js | >= 18.x | 仅构建前端时需要 |
| npm | >= 9.x | 随 Node.js 安装 |
| MySQL | >= 8.0 | 需提前运行 |

### 2.2 网络要求

服务器需能访问 LLM API 地址。当前配置为 `https://api.minimaxi.com`，如切换供应商需确保对应地址可达。

---

## 三、获取代码

```bash
git clone https://github.com/EasonW3300/report_JW.git
cd report_JW/DEMO
```

后文所有路径均相对于 `DEMO/` 目录。

---

## 四、数据库

### 4.1 创建数据库

```sql
CREATE DATABASE demo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4.2 建表语句

后端启动时会通过 SQLAlchemy 自动建表，但如需手动执行，以下为完整建表 SQL：

```sql
USE demo_v3;

-- 任务表
CREATE TABLE IF NOT EXISTS tasks (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    total_cases INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 案件表
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER NOT NULL AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    processing_id INTEGER,
    region VARCHAR(50),
    name VARCHAR(100),
    unit VARCHAR(200),
    position VARCHAR(200),
    rank_type VARCHAR(100),
    case_source VARCHAR(100),
    party_discipline_penalty VARCHAR(100),
    filing_year INTEGER,
    hearing_report TEXT,
    raw_data JSON,
    is_leader SMALLINT NOT NULL DEFAULT 0,
    age_group VARCHAR(50),
    violation_start_year INTEGER,
    violation_end_year INTEGER,
    violation_duration INTEGER,
    time_segment VARCHAR(200),
    political_discipline SMALLINT NOT NULL DEFAULT 0,
    organizational_discipline SMALLINT NOT NULL DEFAULT 0,
    integrity_discipline SMALLINT NOT NULL DEFAULT 0,
    mass_discipline SMALLINT NOT NULL DEFAULT 0,
    work_discipline SMALLINT NOT NULL DEFAULT 0,
    life_discipline SMALLINT NOT NULL DEFAULT 0,
    eight_point_regulations SMALLINT NOT NULL DEFAULT 0,
    formalism SMALLINT NOT NULL DEFAULT 0,
    bureaucratism SMALLINT NOT NULL DEFAULT 0,
    corruption_bribery_crime SMALLINT NOT NULL DEFAULT 0,
    malfeasance_crime SMALLINT NOT NULL DEFAULT 0,
    other_duty_crime SMALLINT NOT NULL DEFAULT 0,
    violate_laws_regulations SMALLINT NOT NULL DEFAULT 0,
    mass_micro_corruption SMALLINT NOT NULL DEFAULT 0,
    damage_business_env SMALLINT NOT NULL DEFAULT 0,
    other_violation_type SMALLINT NOT NULL DEFAULT 0,
    specific_behavior VARCHAR(500),
    violation_field VARCHAR(100),
    abuse_position SMALLINT NOT NULL DEFAULT 0,
    involve_amount SMALLINT NOT NULL DEFAULT 0,
    total_amount DECIMAL(12, 2),
    amount_range VARCHAR(50),
    voluntary_confession SMALLINT NOT NULL DEFAULT 0,
    refund_compensation SMALLINT NOT NULL DEFAULT 0,
    label_raw_output TEXT,
    label_status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 报告表
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER NOT NULL AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    region VARCHAR(50) NOT NULL,
    chapter1 TEXT,
    chapter2 TEXT,
    chapter3 TEXT,
    chapter4 TEXT,
    full_report TEXT,
    case_count INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    error_message TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### 4.3 数据库用户（可选）

如需创建专用用户：

```sql
CREATE USER 'demo_user'@'%' IDENTIFIED BY '密码';
GRANT ALL PRIVILEGES ON demo_v3.* TO 'demo_user'@'%';
FLUSH PRIVILEGES;
```

---

## 五、后端部署

### 5.1 安装依赖

```bash
cd DEMO

python -m venv venv

# Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

pip install -r requirements.txt
```

Windows 下 greenlet 编译失败时执行：

```bash
pip install greenlet --only-binary=:all:
```

### 5.2 配置环境变量

在 `DEMO/` 目录下创建 `.env` 文件：

```env
# 数据库（格式：mysql+asyncmy://用户名:密码@主机:端口/数据库名）
DATABASE_URL=mysql+asyncmy://root:密码@localhost:3306/demo_v3

# LLM 轻量模型（打标）
LLM_LIGHT_URL=https://api.minimaxi.com/v1
LLM_LIGHT_API_KEY=你的API密钥
LLM_LIGHT_MODEL=MiniMax-M2.5-highspeed

# LLM 重量模型（报告生成）
LLM_HEAVY_URL=https://api.minimaxi.com/v1
LLM_HEAVY_API_KEY=你的API密钥
LLM_HEAVY_MODEL=MiniMax-M2.5-highspeed
```

配置项说明：

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| DATABASE_URL | 是 | mysql+asyncmy://root:root@localhost:3306/demo_v3 | MySQL 异步连接串 |
| LLM_LIGHT_URL | 是 | 空 | 轻量模型 API 地址 |
| LLM_LIGHT_API_KEY | 是 | 空 | 轻量模型 API Key |
| LLM_LIGHT_MODEL | 是 | 空 | 轻量模型名称 |
| LLM_HEAVY_URL | 是 | 空 | 重量模型 API 地址 |
| LLM_HEAVY_API_KEY | 是 | 空 | 重量模型 API Key |
| LLM_HEAVY_MODEL | 是 | 空 | 重量模型名称 |
| APP_HOST | 否 | 0.0.0.0 | 监听地址 |
| APP_PORT | 否 | 8001 | 监听端口 |
| LLM_LABEL_CONCURRENCY | 否 | 10 | 打标并发数 |
| LLM_LABEL_BATCH_SIZE | 否 | 10 | 打标批次大小 |
| LLM_MAX_RETRIES | 否 | 3 | LLM 调用重试次数 |
| LLM_RETRY_DELAY | 否 | 2.0 | 重试间隔（秒） |

切换 LLM 供应商时，修改 `LLM_*_URL`、`LLM_*_API_KEY`、`LLM_*_MODEL` 即可，系统使用 OpenAI 兼容协议。

### 5.3 启动验证

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

正常启动后输出：

```
INFO:     Starting DEMO V3...
INFO:     Database initialized successfully
INFO:     Uvicorn running on http://0.0.0.0:8001
```

验证方式：

| 检查项 | 地址 | 预期返回 |
|--------|------|---------|
| 健康检查 | http://IP:8001/api/health | {"status":"ok","database":true} |
| API 文档 | http://IP:8001/docs | Swagger UI 页面 |

---

## 六、前端构建与部署

### 6.1 构建

```bash
cd DEMO/frontend
npm install
npm run build
```

输出目录为 `frontend/dist/`。

### 6.2 一体化部署

后端 `main.py` 会自动检测 `frontend/dist/` 目录并挂载为静态文件服务。构建完成后只需启动后端，访问 `http://IP:8001` 即可使用完整系统，无需单独部署前端。

### 6.3 Nginx 分离部署

如需前后端分离部署，Nginx 配置参考：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        root /path/to/DEMO/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

`proxy_buffering off` 为必填项，SSE 进度推送依赖此配置。

---

## 七、生产环境启动

### 7.1 直接启动

```bash
cd DEMO
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 2
```

### 7.2 systemd 守护进程

创建 `/etc/systemd/system/demo-report.service`：

```ini
[Unit]
Description=儋州市镇级违纪违法案件批量总结报告系统
After=network.target mysql.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/DEMO
Environment=PATH=/path/to/DEMO/venv/bin
ExecStart=/path/to/DEMO/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable demo-report
sudo systemctl start demo-report
```

### 7.3 nohup 后台运行

```bash
cd DEMO
source venv/bin/activate
nohup uvicorn app.main:app --host 0.0.0.0 --port 8001 > server.log 2>&1 &
```

---

## 八、Prompt 运维调整

所有 LLM 提示词已外置为独立文件，修改后即时生效，无需重启服务。

### 8.1 文件清单

路径：`DEMO/prompts/`

| 文件 | 功能 | 模板变量 |
|------|------|---------|
| labeling.txt | 案件分类打标 | {question}, {mcpResult}, {pre} |
| chapter1.txt | 第一章：该镇案件总体情况 | {question}, {mcpResult} |
| chapter2.txt | 第二章：案件类型分析 | {question}, {mcpResult} |
| chapter3.txt | 第三章：案件特点总结 | {question}, {mcpResult} |
| chapter4.txt | 第四章：廉政教育意见建议 | {question}, {mcpResult} |
| case_summary.txt | 案件批量归纳（>20条时触发） | {batch_text} |

### 8.2 调整方式

编辑对应文件，保存即可。注意保留模板变量（花括号内容），删除会导致程序报错。

### 8.3 注意事项

- 文件名不可修改，代码按文件名加载
- 编码保持 UTF-8
- 修改前建议备份原文件

---

## 九、系统功能说明

### 9.1 操作流程

1. 浏览器访问系统地址
2. 上传 Excel 案件总表（.xlsx / .xls）
3. 系统自动处理，实时显示进度：Excel 解析 → 分类打标 → 报告生成
4. 完成后下方显示 16 镇和 3 办事处按钮
5. 点击按钮查看该区域4章总结报告
6. 支持多 Excel 上传，每个创建独立案例 Tab
7. 支持删除案例

### 9.2 Excel 格式要求

| 列名 | 说明 | 必填 |
|------|------|------|
| 被调查人 | 当事人姓名 | 是 |
| 工作单位及职务 | 单位全称 | 是 |
| 职级 | 职级类型 | 否 |
| 案件来源 | 来源渠道 | 否 |
| 党纪处分 | 处分档次 | 否 |
| 立案时间 | 立案日期 | 否 |
| 审理报告 | 案件详细描述 | 是（为空则跳过该行） |

### 9.3 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/tasks | 上传 Excel 创建任务 |
| GET | /api/tasks | 任务列表 |
| GET | /api/tasks/{id} | 任务详情 |
| GET | /api/tasks/{id}/progress | SSE 进度流 |
| DELETE | /api/tasks/{id} | 删除任务 |
| GET | /api/reports?task_id={id} | 报告列表 |
| GET | /api/reports/{id} | 报告详情 |
| GET | /api/health | 健康检查 |

---

## 十、常见问题

### 10.1 后端

| 现象 | 原因 | 处理 |
|------|------|------|
| ModuleNotFoundError | 依赖未安装 | pip install -r requirements.txt |
| greenlet 编译失败 | Windows + Python 3.9 | pip install greenlet --only-binary=:all: |
| 数据库连接失败 | MySQL 未启动或密码错误 | 检查 MySQL 状态和 .env 中 DATABASE_URL |
| Prompt file not found | prompt 文件缺失 | 确认 prompts/ 目录下6个文件完整 |

### 10.2 前端

| 现象 | 原因 | 处理 |
|------|------|------|
| 页面空白 | 前端未构建 | cd frontend && npm run build |
| API 404 | 后端未启动 | 确认后端运行在 8001 端口 |
| 进度不更新 | Nginx 代理缓冲 | 添加 proxy_buffering off |

### 10.3 LLM

| 现象 | 原因 | 处理 |
|------|------|------|
| 打标/生成失败 | API Key 无效或网络不通 | 检查 .env 中 LLM_* 配置 |
| 报告章节为空 | LLM 输出被截断 | 系统已内置重试，持续为空则检查模型 max_tokens |
| 输出含 think 标签 | 模型输出思维链 | 系统已内置过滤，如仍有残留检查 app/llm/base.py |

### 10.4 数据库

| 现象 | 原因 | 处理 |
|------|------|------|
| 表不存在 | 首次启动未自动建表 | 重启后端，或手动执行第四章建表 SQL |
| 字符集乱码 | 未使用 utf8mb4 | ALTER DATABASE demo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; |
| 连接池耗尽 | 高并发 | 调整 database.py 中 pool_size 和 max_overflow |

---

## 十一、目录结构

```
DEMO/
├── .env                     环境变量（手动创建，含敏感信息）
├── requirements.txt         Python 依赖
├── app/                     后端应用
│   ├── main.py              FastAPI 入口
│   ├── config.py            配置定义
│   ├── database.py          数据库连接
│   ├── models.py            数据表模型
│   ├── progress.py          进度管理
│   ├── prompts.py           Prompt 加载器
│   ├── api/
│   │   ├── tasks.py         任务 API
│   │   └── reports.py       报告 API
│   ├── core/
│   │   └── region.py        16镇+3办事处定义
│   ├── labeler/
│   │   ├── llm_labeler.py   打标逻辑
│   │   └── prompt.py        打标 prompt 构建
│   ├── llm/
│   │   └── base.py          LLM 调用封装
│   ├── parsers/
│   │   └── excel_parser.py  Excel 解析
│   ├── reporters/
│   │   └── report_generator.py  报告生成
│   └── services/
│       └── pipeline.py      3阶段流水线
├── prompts/                 外置 Prompt 文件
│   ├── labeling.txt
│   ├── chapter1.txt
│   ├── chapter2.txt
│   ├── chapter3.txt
│   ├── chapter4.txt
│   └── case_summary.txt
├── frontend/                Vue 3 前端
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
└── uploads/                 上传文件存储（运行时创建）
```

---

## 十二、部署检查清单

- [ ] MySQL 运行中，demo_v3 数据库已创建，3张表已建好
- [ ] .env 文件已配置（数据库连接串、LLM API Key）
- [ ] pip install -r requirements.txt 执行成功
- [ ] cd frontend && npm install && npm run build 执行成功
- [ ] frontend/dist/ 目录存在且包含 index.html
- [ ] prompts/ 目录下6个文件完整
- [ ] 后端启动正常，/api/health 返回 {"status":"ok"}
- [ ] 浏览器访问 http://IP:8001 显示前端页面
- [ ] 上传测试 Excel 后可走完3阶段流程
- [ ] 报告内容可正常查看和下载