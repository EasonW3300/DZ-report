# Prompt 外置化设计文档

## 背景

运维需要能够根据用户需求实时调整 prompt，当前 V2 管线中 6 个 prompt 分散在不同位置（部分外部文件、部分硬编码），修改不便且不统一。

## 目标

将 V2 管线的所有 prompt 统一外置为独立 txt 文件，运维只需编辑对应文件即可调整模型行为，修改即时生效无需重启服务。

## 方案

统一 prompt 目录 + 每次调用时实时读取文件。

## Prompt 文件目录结构

```
DEMO/prompts/
├── labeling.txt          # 打标智能体主模板
├── chapter1.txt          # 第一章：该镇案件总体情况
├── chapter2.txt          # 第二章：案件类型分析
├── chapter3.txt          # 第三章：案件特点总结
├── chapter4.txt          # 第四章：廉政教育意见建议
└── case_summary.txt      # 案件批量归纳（>20条时使用）
```

## 代码改造

### 1. 新增 `app/prompts.py` — 统一 Prompt 加载器

```python
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")
```

- `name` 参数对应文件名（不含 `.txt`），如 `load_prompt("chapter1")`
- 每次调用实时读取文件，运维修改即时生效
- 文件不存在时抛出明确异常

### 2. 改造 `app/labeler/prompt.py`

- 删除 `_load_template()` 中的外部文件路径判断和硬编码回退逻辑
- 改为调用 `load_prompt("labeling")`
- 删除全局缓存变量 `_PROMPT_TEMPLATE`，确保每次调用实时读取

### 3. 改造 `app/reporters/report_generator.py`

- `_load_chapter_prompt()` 改为调用 `load_prompt(f"chapter{chapter_num}")`
- `_summarize_cases()` 中的硬编码 prompt 提取到 `prompts/case_summary.txt`，改为调用 `load_prompt("case_summary")`
- 删除 `PROMPTS_DIR`、`CHAPTER_FILES` 等旧的路径常量

### 4. 清理旧文件

- 删除 `DEMO/打标智能体(1).txt`（根目录旧文件，内容已迁移到 `prompts/labeling.txt`）
- 删除 `DEMO/prompt/` 目录（与 chapter 文件重复的遗留目录）
- 删除 `app/reporters/prompts/` 目录（迁移到统一目录后不再需要）

### 5. 不改动的文件

- `app/llm/prompts.py`（summary_generator 的 3 个 prompt）— 不在本次范围
- `app/pipeline/demo_pipeline.py`（V3 管线）— 死代码，不在本次范围
- 前端代码 — 无需改动

## Prompt 文件内容来源

| 文件 | 内容来源 | 模板变量 |
|------|---------|---------|
| `labeling.txt` | `DEMO/打标智能体(1).txt` 原样复制 | `{question}`, `{mcpResult}`, `{pre}` |
| `chapter1.txt` | `app/reporters/prompts/chapter1.txt` 原样复制 | `{question}`, `{mcpResult}` |
| `chapter2.txt` | `app/reporters/prompts/chapter2.txt` 原样复制 | `{question}`, `{mcpResult}` |
| `chapter3.txt` | `app/reporters/prompts/chapter3.txt` 原样复制 | `{question}`, `{mcpResult}` |
| `chapter4.txt` | `app/reporters/prompts/chapter4.txt` 原样复制 | `{question}`, `{mcpResult}` |
| `case_summary.txt` | 从 `report_generator.py:186-191` 硬编码提取 | `{batch_text}` |

## 运维使用方式

1. 找到对应功能的 prompt 文件，如 `DEMO/prompts/chapter1.txt`
2. 用任意文本编辑器修改内容
3. 保存后，下次 LLM 调用自动使用新 prompt，无需重启服务
