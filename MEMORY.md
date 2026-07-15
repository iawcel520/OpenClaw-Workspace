# MEMORY.md — 记忆系统运行规则

> ⚠️ 此文件只读（运行时）。规则修改需人工确认后写入。
> 具体事件存储位置：
> - 日常记录 → `memory/logs/YYYY-MM-DD.md`
> - 技能索引 → `memory/skills/{name}.md`
> - 精华记忆（学习/失败/技能/决策/事件）→ 私有向量库 `vector-db`
> - 会话日志 → OpenClaw 原生 `sessions/*.jsonl`

## 记忆系统架构

### 第一层：原生记忆搜索（系统级，被动）
- **索引内容：** MEMORY.md + memory/*.md + sessions/*.jsonl
- **触发方式：** 每次对话自动运行，无需手动调用
- **引擎：** OpenClaw Builtin SQLite，混合搜索（BM25 + BGE 768d 向量，指向 localhost:8989/v1）
- **用途：** 日常对话、近期事件、会话回溯
- **持久化：** agent/openclaw-agent.sqlite，重启不丢

### 第二层：私有向量库（主动搜索）
- **端点：** http://127.0.0.1:8989
- **引擎：** ChromaDB 持久化（C:\vector-db\）
- **维度：** 768（BGE-base），和原生共用一个嵌入模型
- **存储内容（精华）：** 学习资料、失败经验、技能索引、特殊事件、重要决策
- **不存储：** 会话日志、日常笔记（归原生处理）

### 搜索优先级（严格执行）
1. **原生记忆**（自动触发，无需调用，信任结果）
2. **向量库**（原生无结果时主动 POST 搜）
3. **网络搜索**（本地都无结果时）

### 编码规则（违反必乱码）
**完整规则见：** `CODING_RULES.md`

核心约束：
- 所有脚本文件 **UTF-8 with BOM**
- Python 脚本 **import 后立即声明 UTF-8 stdout**
- PowerShell 脚本 **声明 `$OutputEncoding = [System.Text.Encoding]::UTF8`**
- **禁止** inline PowerShell 传中文 JSON 给 API（用 .py 脚本文件替代）
- **禁止** inline exec 传中文路径/文件名（用 .ps1/.py 脚本文件替代）

### 向量库分类体系
| 字段 | 取值 | 说明 |
|------|------|------|
| type | learning/failure/skill/event/decision | 主分类 |
| subtype | 自由文本 | 细分类（可选） |
| source | daily_review/manual/import | 来源 |
| date | YYYY-MM-DD | 记录日期 |

### 向量库 API
详见 TOOLS.md

## 数据流
```
对话 → OpenClaw 自动写 sessions/*.jsonl
      → memory_search（原生）自动检索 MEMORY.md + memory/*.md + sessions/*.jsonl
      → 不够时我主动搜 vector-db
      → 还不够就上网搜
      ↓
每轮结束 → project-rules-engine 插件自动提取工具调用/文件操作
         → 写入 memory/logs/YYYY-MM-DD.md（append）
         → 原生索引自动覆盖新内容
      ↓
每日 00:50 → unified-review (cron agentTurn)
           → 扫描昨日 daily_note + events + session-logs
           → LLM 提取精华 → 存向量库
           → 状态写入 memory/.unified_review_state.json

每10天 00:40 → memory_maintenance.py
           → 去重合并（语义相似度 >0.92）
           → 数据质量校验（缺失字段、无效类型、过短内容）
```

## 定时任务（精简后）
| 任务 | 时间 | 职责 |
|------|------|------|
| unified-review | 每天 00:50 Asia/Shanghai | **唯一复盘入口**。统一扫描昨日数据源，LLM 提取精华 |
| memory-maintenance | 每10天 00:40 Asia/Shanghai | 去重合并 + 质量校验（不含健康检查） |

### 废弃任务（已移除，由 unified-review 统一替代）
- daily-review → 关键词分类方案已被 unified-review 替代
- session-logs-review → 已合并入 unified-review
- build-skill-index → 由 OpenClaw 插件自动维护 skills/INDEX.md

## 启动依赖（开机顺序）
1. `OpenClawVectorDB` — Windows Task，启动向量数据库（ChromaDB + BGE）
2. `OpenClawGateway` — Windows Task，启动 OpenClaw（依赖向量 DB 启动完毕）
3. `OpenClawMemoryRebuild` — Windows Task，开机 30s 后重建原生记忆索引

### 自愈模板
所有长耗时命令一律使用 `scripts/longcmd.py`（nohup + exit 文件 + poll 模式）。
配置区改 COMMAND / TIMEOUT 即可复用，不用每次重写轮询逻辑。

## 向量库存储规范（红线）

**禁止以整篇文档方式存储知识。** 所有经验/知识必须拆分为独立的知识条目（每条100-250字），单条自洽，互不依赖。遇到新知识时按主题拆分为多条分别入库，不要一股脑塞整篇文档。整篇文档式存储无法作为经验库使用，因为向量匹配精度会大幅下降。此规则无例外。

## 写入向量库的时机
- 你让我"记住这个"
- 学到新知识/技能
- 犯了错误/翻车经验
- 做了重要决策
- 每日复盘（自动）

## 规则
- MEMORY.md 只存运行规则，不存具体事件
- 日常事件写 `memory/logs/YYYY-MM-DD.md`（由插件自动写入）
- 技能索引写 `memory/skills/{name}.md`（plugins auto-managed）
- 精华事件单次存储到向量库（不依赖原生索引）
- 不要一股脑把所有数据往向量库里塞，先问清楚需求再动手

## 🏗️ 架构师模式下的记忆责任

当以架构师模式运行时（默认）：

### 架构师（主体）
- **对每个复杂任务**：先搜索原生记忆 + 向量库，提取相关上下文
- **负责注入**：将记忆上下文通过 task 描述或 attachments 注入给子代理
- **控制可见性**：子代理不需要知道整个记忆体系，只需要知道当前任务相关的部分

### 子代理
- **不许搜索记忆**：不调 memory_search、不POST向量库、不web_search
- **不许写入记忆**：不调 memory/add、不写 memory/*.md
- **只读注入上下文**：架构师给了什么，就用什么

## 项目切换协议

用户意图进入某项目时，调用 `project_switch <name>` 加载对应 RULES.md。
用户意图退出项目时，调用 `project_switch none` 释放。

### 进入信号
- 用户说「进入XX」「聊XX」「继续XX」「XX项目」
- 或主动问起某个项目的剧情、人物、设定、分镜、章节

### 退出信号
- 用户说「不聊了」「退出」「回到常规」「换个话题」「XX先放一放」
- 或长时间（>5轮）不提任何项目相关内容

### 切换后行为
- 加载成功 → 简短汇报「已加载，XX规则就位」
- 释放成功 → 简短汇报「已释放」
- 不确定时 → 列出可用项目（调 `project_switch` 不传参）
