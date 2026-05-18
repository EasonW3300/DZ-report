# 前端报告 Markdown 渲染优化设计

## 目标

将 DEMO 前端报告展示从纯文本（`whitespace-pre-wrap`）升级为 Markdown → HTML 渲染，提升报告可读性和专业感。

## 约束

- **仅修改前端**，后端 API、LLM 打标、报告生成逻辑完全不变
- 报告内容仍以纯文本存储在数据库中，前端负责 Markdown → HTML 转换
- 一级标题由前端自动拼接（基于 region 名称），不依赖后端 LLM 输出

## 报告格式规范

```markdown
# xx镇违纪违法案件总结报告

## 一、该镇案件总体情况
xxxxxx

## 二、案件类型分析
### （一）时间分布特征
xxxxxx
### （二）违反政治纪律类案件
xxxxxx

## 三、案件特点总结
### （一）"四风问题"突出
xxxxxx
### （二）群众纪律松弛
xxxxxx

## 四、廉政教育意见建议
xxxxxx
```

## 技术方案

### Markdown 解析库：marked

选择 `marked`（~30KB），理由：
- 轻量、零配置、解析速度快
- 项目仅需基础 Markdown → HTML 转换，无需代码高亮、数学公式等高级功能
- 社区成熟、维护活跃

### 文件变更清单

| 文件 | 变更 |
|------|------|
| `frontend/package.json` | 新增 `marked` 依赖 |
| `frontend/src/components/ReportContent.vue` | 核心改动：Markdown 渲染 + 居中标题 + 排版样式 |
| `frontend/src/style.css` | 新增 `.report-body` 内 Markdown HTML 排版样式 |

### ReportContent.vue 改动细节

1. **标题拼接**：在 `content` 前拼接 `# ${region}违纪违法案件总结报告\n\n`
2. **Markdown 渲染**：用 `marked()` 将拼接后的文本解析为 HTML
3. **HTML 展示**：用 `v-html` 替代 `{{ content }}` 纯文本插值
4. **移除旧样式**：删除 `whitespace-pre-wrap`
5. **下载 Word 同步更新**：使用渲染后的 HTML 生成 Word 文件

### 排版样式设计

为 `.report-body` 容器内的 Markdown HTML 元素定义样式：

| 元素 | 样式 |
|------|------|
| `h1` | 居中、20px、粗体、底部 16px 间距 |
| `h2` | 粗体、16px、左侧 3px 竖线装饰（主色）、上下 12px 间距 |
| `h3` | 粗体、14px、上下 8px 间距 |
| `p` | 首行缩进 2em、行高 1.8、段间距 8px |
| `ul/ol` | 左缩进 2em |
| `strong` | 粗体、主色 |

## 不涉及的部分

- 后端 API 接口不变
- LLM 打标逻辑不变
- 报告生成 Prompt 不变
- 数据库模型不变
- 其他前端组件（TaskSidebar、ProgressPanel、ReportGrid）不变
