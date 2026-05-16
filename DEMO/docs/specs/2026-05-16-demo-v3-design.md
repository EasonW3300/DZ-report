# DEMO V3 设计文档 - 儋州市镇级违纪违法案件批量总结报告系统

## 一、项目背景与目标

### 1.1 现状

当前DEMO（V2）是一个单镇查询式报告生成系统：用户上传Excel → 输入自然语言查询指定镇名 → 后端解析并生成单个镇的报告。存在以下限制：

- 每次只能查询一个镇/办事处
- 采用问答式交互，不符合真实使用场景
- 无数据持久化，刷新即丢失
- 不支持多Excel/多会话管理
- 报告生成无进度反馈

### 1.2 改进目标

- **取消问答交互**，改为上传即自动批量处理
- **批量生成**16个镇+3个办事处共19个区域的案件总结报告
- **实时进度展示**：Excel解析、LLM打标、报告生成各阶段进度通过SSE推送
- **MySQL数据持久化**：任务、案件、报告数据落盘
- **多会话管理**：支持同一窗口上传多个Excel，各自独立处理
- **低耦合设计**：便于后续迭代到完整案件管理系统

### 1.3 技术选型

| 模块 | 技术 | 说明 |
|------|------|------|
| 后端框架 | FastAPI | 复用现有，异步支持好 |
| 数据库 | MySQL + SQLAlchemy (async) | 数据持久化 |
| 前端 | Vue3 + Vite + Tailwind CSS | 组件化开发，适合复杂交互 |
| 进度推送 | SSE | 服务端主动推送，实时性好 |
| LLM调用 | LangChain + OpenAI兼容接口 | 复用现有LLM客户端 |
| 后台任务 | asyncio.create_task | 纯asyncio，无需Celery |
| 进度管理 | 内存dict | ProgressManager单例，不落盘 |

---

## 二、系统架构

### 2.1 整体架构图

```
┌──────────────────────────────────────────────────────────────┐
│                  前端 (Vue3 + Vite SPA)                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────┐  │
│  │ 案例Tab  │ │ 上传面板  │ │ 进度面板  │ │ 报告列表/查看  │  │
│  └──────────┘ └──────────┘ └──────────┘ └────────────────┘  │
└──────────────────────┬───────────────────────────────────────┘
                       │ REST API + SSE
┌──────────────────────▼───────────────────────────────────────┐
│                  FastAPI 后端                                 │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  API Layer                                             │  │
│  │  POST /api/tasks          创建任务（上传Excel）         │  │
│  │  GET  /api/tasks          任务列表                     │  │
│  │  GET  /api/tasks/{id}/progress  SSE进度流              │  │
│  │  GET  /api/tasks/{id}/reports  报告列表                │  │
│  │  GET  /api/tasks/{id}/reports/{region}  报告内容       │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌──────────────────┐  ┌─────────────────────────────────┐  │
│  │ 内存进度管理器    │  │ 后台流水线 (asyncio.create_task) │  │
│  │ ProgressManager  │  │ parsing → labeling → generating  │  │
│  │ dict[task_id]    │  │ → done                          │  │
│  └──────────────────┘  └─────────────────────────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Excel    │ │ LLM      │ │ Region   │ │ Report        │  │
│  │ Parser   │ │ Labeler  │ │ Aggregator│ │ Generator    │  │
│  │ (复用)   │ │ (复用+新)│ │ (复用)   │ │ (新增4章)    │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
└──────────────────────┬───────────────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────────────┐
│                    MySQL 数据库                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ tasks    │  │ cases    │  │ reports  │                   │
│  └──────────┘  └──────────┘  └──────────┘                   │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 任务状态机

```
pending → parsing → labeling → generating → done
  │          │          │           │
  └──────────┴──────────┴───────────┘
                    │
                    ▼
                  failed
```

### 2.3 关键设计决策

1. **进度管理**：`ProgressManager` 是内存中的单例，维护 `dict[task_id, ProgressState]`。流水线更新进度时调用 `ProgressManager.update()`，SSE端点从中读取并推送。
2. **后台任务**：上传Excel后，`asyncio.create_task(run_pipeline(task_id))` 启动后台协程，不阻塞API响应。
3. **MySQL职责**：仅持久化最终结果——task记录、case打标数据、report报告内容。进度信息不落盘。
4. **复用策略**：`excel_parser.py`、`region.py`、`llm/base.py` 直接复用现有DEMO代码；`label_extractor.py` 需适配新的打标prompt格式；报告生成器需全新编写（4章独立prompt）。

---

## 三、数据模型

### 3.1 tasks 表

```sql
CREATE TABLE tasks (
    id VARCHAR(36) PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    status ENUM('pending','parsing','labeling','generating','done','failed')
        NOT NULL DEFAULT 'pending',
    total_cases INT DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);
```

注：进度字段（parsed_cases、labeled_cases、current_stage_detail等）不在此表，由内存ProgressManager管理。

### 3.2 cases 表

```sql
CREATE TABLE cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    processing_id INT,

    -- 基础信息（从Excel直接提取）
    region VARCHAR(50),
    name VARCHAR(100),
    unit VARCHAR(200),
    position VARCHAR(200),
    rank_type VARCHAR(100),
    case_source VARCHAR(100),
    party_discipline_penalty VARCHAR(100),
    filing_year INT,

    -- 原始文本
    hearing_report TEXT,
    raw_data JSON,

    -- 打标结果（30+标签维度）
    is_leader TINYINT(1) DEFAULT 0,
    age_group VARCHAR(50),
    violation_start_year INT,
    violation_end_year INT,
    violation_duration INT,
    time_segment VARCHAR(200),
    political_discipline TINYINT(1) DEFAULT 0,
    organizational_discipline TINYINT(1) DEFAULT 0,
    integrity_discipline TINYINT(1) DEFAULT 0,
    mass_discipline TINYINT(1) DEFAULT 0,
    work_discipline TINYINT(1) DEFAULT 0,
    life_discipline TINYINT(1) DEFAULT 0,
    eight_point_regulations TINYINT(1) DEFAULT 0,
    formalism TINYINT(1) DEFAULT 0,
    bureaucratism TINYINT(1) DEFAULT 0,
    corruption_bribery_crime TINYINT(1) DEFAULT 0,
    malfeasance_crime TINYINT(1) DEFAULT 0,
    other_duty_crime TINYINT(1) DEFAULT 0,
    violate_laws_regulations TINYINT(1) DEFAULT 0,
    mass_micro_corruption TINYINT(1) DEFAULT 0,
    damage_business_env TINYINT(1) DEFAULT 0,
    other_violation_type TINYINT(1) DEFAULT 0,
    specific_behavior VARCHAR(500),
    violation_field VARCHAR(100),
    abuse_position TINYINT(1) DEFAULT 0,
    involve_amount TINYINT(1) DEFAULT 0,
    total_amount DECIMAL(12,2),
    amount_range VARCHAR(50),
    voluntary_confession TINYINT(1) DEFAULT 0,
    refund_compensation TINYINT(1) DEFAULT 0,

    -- 打标元数据
    label_raw_output TEXT,
    label_status ENUM('pending','done','failed') DEFAULT 'pending',

    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    INDEX idx_task_region (task_id, region)
);
```

### 3.3 reports 表

```sql
CREATE TABLE reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id VARCHAR(36) NOT NULL,
    region VARCHAR(50) NOT NULL,
    chapter1 TEXT,
    chapter2 TEXT,
    chapter3 TEXT,
    chapter4 TEXT,
    full_report LONGTEXT,
    case_count INT DEFAULT 0,
    status ENUM('pending','generating','done','failed','skipped')
        NOT NULL DEFAULT 'pending',
    error_message TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    UNIQUE KEY uk_task_region (task_id, region)
);
```

### 3.4 内存进度模型（不落盘）

```python
@dataclass
class ProgressState:
    task_id: str
    status: str = "pending"
    total_cases: int = 0
    parsed_cases: int = 0
    labeled_cases: int = 0
    current_stage_detail: str = ""
    reports_done: int = 0
    reports_total: int = 0
    error_message: str = ""
```

---

## 四、API接口设计

### 4.1 任务管理

**POST /api/tasks** — 创建任务（上传Excel）
- Request: `multipart/form-data` (file)
- Response: `{ id, filename, status }`
- 行为：保存文件 → 创建task记录到MySQL → `asyncio.create_task(run_pipeline(task_id))` → 立即返回

**GET /api/tasks** — 获取所有任务列表
- Response: `[{ id, filename, status, total_cases, created_at }]`

**GET /api/tasks/{id}** — 获取任务详情
- Response: `{ id, filename, status, total_cases, reports: [...] }`

### 4.2 进度推送

**GET /api/tasks/{id}/progress** — SSE进度流
- Response: `text/event-stream`
- 事件格式：
  ```
  event: progress
  data: {"status":"labeling","total_cases":80,"parsed_cases":80,"labeled_cases":36,"current_stage_detail":"智能体正在进行分类打标（已打标 36/80 条）","reports_done":0,"reports_total":8}
  ```
- 推送策略：
  - ProgressManager内部维护asyncio.Queue，update()被调用时写入队列
  - SSE端点从队列读取并立即推送，无需轮询间隔
  - 前端连接后先推送一次当前状态
  - 任务done/failed时推送最终状态后关闭连接
  - 连接断开后前端自动重连

### 4.3 报告查询

**GET /api/tasks/{id}/reports** — 获取报告列表
- Response: `[{ region, case_count, status }]`

**GET /api/tasks/{id}/reports/{region}** — 获取报告内容
- Response: `{ region, case_count, chapter1, chapter2, chapter3, chapter4, full_report, status }`

### 4.4 健康检查

**GET /api/health** — 健康检查
- Response: `{ status: "ok" }`

---

## 五、后端处理流水线

### 5.1 流水线总览

```
Stage 1: Excel解析 (parsing)
    ↓
Stage 2: LLM打标 (labeling)
    ↓
Stage 3: 报告生成 (generating)
    ↓
完成 (done)
```

### 5.2 Stage 1: Excel解析

1. 调用现有 `parse_excel(file_bytes)` 解析为 `list[RawCaseRow]`
2. 对每行：
   - 调用 `validate_raw_row()` 校验，缺审理报告的跳过
   - 调用 `extract_region(row.data["raw_unit_name"])` 提取区域
   - 写入cases表（基础字段 + raw_data JSON，标签字段为默认值）
3. 更新tasks表的 `total_cases`
4. 进度更新：`ProgressManager.update(task_id, parsed_cases=N, detail="正在解析Excel文件（已解析 N/M 条）")`

### 5.3 Stage 2: LLM打标

1. 从DB读取该task下所有 `label_status=pending` 的案件
2. 对每条案件构建打标prompt：
   - `{question}` = 固定文本："请对以下案件进行分类打标"
   - `{mcpResult}` = 格式化的案件数据（审理报告 + Excel字段）
   - `{pre}` = `|||`（分隔符）
3. 并发调用LLM（Semaphore=5，批次大小=10）
4. 解析LLM返回的 `|||` 分隔格式，提取30+标签维度
5. 更新cases表对应记录的所有标签字段 + `label_status=done`
6. 失败重试：每条最多3次，仍失败则 `label_status=failed`
7. 进度更新：`ProgressManager.update(task_id, labeled_cases=N, detail="智能体正在进行分类打标（已打标 N/M 条）")`

**打标prompt来源**：`DEMO/打标智能体(1).txt`

### 5.4 Stage 3: 报告生成

1. 统计19个区域各自的案件数量
2. 为每个区域在reports表创建一条记录（status=pending）
3. 对每个有案件的区域（跳过0案件的，标记skipped）：
   a. 查询该区域所有案件的打标数据
   b. 将案件数据格式化为prompt需要的"相关知识"格式
   c. 依次调用LLM生成4章内容：
      - 第一章：`prompt/第一章：该镇案件总体情况.txt` 模板
      - 第二章：`prompt/第二章：案件分析类型.txt` 模板
      - 第三章：`prompt/第三章：案件特点总结.txt` 模板
      - 第四章：`prompt/第四章：廉政教育意见建议.txt` 模板
   d. 合并4章为完整报告
   e. 写入reports表（chapter1-4 + full_report + status=done）
   f. 进度更新：`ProgressManager.update(task_id, reports_done=N, detail="正在生成「XX镇」案件总结报告（第 N/X 个）")`
4. 每个镇的报告生成失败不影响其他镇

### 5.5 并发控制参数

| 参数 | 值 | 说明 |
|------|-----|------|
| LLM打标最大并发 | 5 | Semaphore限制 |
| LLM打标批次大小 | 10 | 每批10条并发 |
| LLM调用重试次数 | 3 | 指数退避（2s × 2^attempt） |
| 报告生成 | 串行 | 一次一个镇，每个镇4章串行 |

### 5.6 进度文本映射

| 状态 | 进度文本 |
|------|---------|
| pending | "等待处理..." |
| parsing | "正在解析Excel文件（已解析 N/M 条）" |
| labeling | "智能体正在进行分类打标（已打标 N/M 条）" |
| generating | "正在生成「XX镇」案件总结报告（第 N/X 个）" |
| done | "全部处理完成！共生成 X 份报告" |
| failed | "处理失败：{error_message}" |

---

## 六、前端设计

### 6.1 页面布局

**主页面**：左右分栏布局
- **左侧（220px深色侧边栏）**：案例Tab列表 + 上传新案例按钮
  - 每个Tab显示：案例编号、文件名、状态（处理中/已完成）
  - 点击Tab切换到对应案例的处理页面
- **右侧（主内容区）**：
  - 上方：进度面板（进度条 + 阶段指示器 + 详细文本）
  - 下方：报告按钮网格（分"镇"和"办事处"两组，4列布局）

**报告查看**：页面内展开
- 点击报告按钮后，报告列表折叠为一行标签
- 下方展开报告全文（4章内容）
- 点击其他镇标签切换报告内容
- 点击"关闭"按钮收起报告，恢复完整列表

### 6.2 报告按钮状态

| 状态 | 样式 | 说明 |
|------|------|------|
| 已完成 | 蓝色边框，可点击 | 显示区域名+案件数 |
| 生成中 | 灰色填充，禁用 | 显示"生成中..." |
| 等待中 | 灰色填充，禁用 | 显示"等待中" |
| 0案件 | 虚线灰色，禁用 | 显示"0件案件" |

### 6.3 组件结构

```
src/
├── App.vue
├── main.ts
├── api/
│   └── index.ts               # API调用封装
├── composables/
│   ├── useTask.ts             # 任务管理
│   └── useSSE.ts              # SSE进度订阅
├── views/
│   └── TaskView.vue           # 主页面（案例列表+进度+报告）
├── components/
│   ├── TaskSidebar.vue        # 左侧案例Tab列表
│   ├── ProgressPanel.vue      # 进度展示面板
│   ├── ReportGrid.vue         # 19个区域报告按钮网格
│   └── ReportContent.vue      # 报告内容展开面板
└── types/
    └── index.ts               # TypeScript类型定义
```

### 6.4 交互流程

1. 用户打开页面 → 显示空状态，引导上传
2. 用户上传Excel → 创建任务，新增Tab，自动切换到该Tab
3. 前端通过SSE订阅进度 → 实时更新进度条和阶段文本
4. 报告生成完成后 → 报告按钮变为可点击状态
5. 用户点击报告按钮 → 页面内展开报告内容
6. 用户点击"下载Word" → 客户端生成.doc文件下载
7. 用户上传第二个Excel → 新增Tab，后台并行处理

---

## 七、目录结构

### 7.1 后端目录结构（在DEMO/下重构）

```
DEMO/
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI入口
│   ├── config.py              # 配置（含MySQL DSN、LLM配置等）
│   ├── database.py            # MySQL连接管理（SQLAlchemy async）
│   ├── models.py              # SQLAlchemy ORM模型（Task/Case/Report）
│   ├── progress.py            # ProgressManager（内存进度管理单例）
│   ├── api/
│   │   ├── __init__.py
│   │   ├── tasks.py           # 任务CRUD + SSE进度接口
│   │   └── reports.py         # 报告查询接口
│   ├── services/
│   │   ├── __init__.py
│   │   └── pipeline.py        # 后台处理流水线（核心编排）
│   ├── parsers/
│   │   ├── __init__.py
│   │   └── excel_parser.py    # Excel解析（复用现有代码）
│   ├── labeler/
│   │   ├── __init__.py
│   │   ├── prompt.py          # 打标prompt模板
│   │   └── llm_labeler.py     # LLM打标器
│   ├── reporters/
│   │   ├── __init__.py
│   │   ├── prompts/           # 四章prompt模板文件
│   │   │   ├── chapter1.txt
│   │   │   ├── chapter2.txt
│   │   │   ├── chapter3.txt
│   │   │   └── chapter4.txt
│   │   └── report_generator.py # 报告生成器
│   ├── core/
│   │   ├── __init__.py
│   │   └── region.py          # 区域提取（复用现有代码）
│   └── llm/
│       ├── __init__.py
│       └── base.py            # LLM客户端（复用现有代码）
├── frontend/                  # Vue3 SPA前端
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       └── ...
├── prompt/                    # 原始prompt参考文件（保留）
├── uploads/                   # 上传文件存储
├── .env                       # 环境变量
└── requirements.txt           # Python依赖
```

### 7.2 新增依赖

**Python (requirements.txt新增)**：
```
sqlalchemy[asyncio]>=2.0
aiomysql>=0.2.0
pymysql>=1.1.0
```

**Node.js (frontend/package.json)**：
```
vue@3
vue-router@4
tailwindcss
@heroicons/vue
```

---

## 八、错误处理与边界情况

| 场景 | 处理方式 |
|------|---------|
| LLM单条打标失败 | 重试3次，仍失败则标记label_status=failed，跳过 |
| LLM单章报告生成失败 | 重试3次，仍失败则该章为空，报告status=failed |
| Excel文件格式错误 | 任务标记failed，提示具体错误 |
| 某行缺少审理报告 | 跳过该行，不计入total_cases |
| 无法识别区域 | 标记region="未知"，不纳入任何镇的报告 |
| 某镇0案件 | 报告status=skipped |
| 所有镇都0案件 | 任务标记done，提示"未识别到有效案件" |
| LLM服务不可用 | 任务标记failed |
| 用户刷新页面 | 前端从API重新加载任务列表，SSE重连 |
| 上传第二个Excel | 创建新任务，新增Tab，并行处理 |
| 服务重启 | 进行中的任务进度丢失，但DB中最终结果保留 |

---

## 九、低耦合设计原则

| 原则 | 实现方式 |
|------|---------|
| 模块独立 | parsers/labeler/reporters 三个目录互不依赖，通过数据模型交接 |
| 可替换 | LLM打标器可替换为规则引擎，只需实现相同接口 |
| 无框架依赖 | 后端不依赖Celery/Redis/RabbitMQ，纯asyncio |
| 数据库可替换 | 数据库操作封装在database.py，后续可替换为PostgreSQL |
| 前后端分离 | Vue3 SPA独立构建部署，通过REST API交互 |
| 现有代码复用 | excel_parser.py、region.py、base.py 直接复用 |
| 进度与存储分离 | 进度在内存，结果在DB，互不干扰 |

---

## 十、测试数据

- 模拟数据文件：`DEMO/【模拟数据80条】.xlsx`
- 打标prompt参考：`DEMO/打标智能体(1).txt`
- 报告prompt参考：`DEMO/prompt/` 目录下四个章节文件
- 19个区域：16个镇（那大镇、白马井镇、中和镇、排浦镇、木棠镇、峨蔓镇、光村镇、海头镇、和庆镇、兰洋镇、南丰镇、雅星镇、大成镇、东成镇、王五镇、新州镇）+ 3个办事处（干冲区办事处、新英湾区办事处、三都区办事处）
