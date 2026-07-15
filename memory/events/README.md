# memory/ 目录分类说明

此文件定义本地记忆体系中每个子目录的职责、写入时机、格式规范。

---

## 目录结构

```
memory/
├── MEMORY.md          # 运行规则（本文件的上级）
├── events/            # 特殊事件（精华、跨日期）
├── logs/              # 短期记忆（日常流水）
├── session-logs/      # 会话归档（原生管理）
├── skills/            # 技能索引（自动管理）
└── heartbeat-state.json  # 心跳状态
```

---

## 📁 events/ — 特殊事件

### 存放内容
- 重要项目决策和里程碑
- 服务崩溃、故障、安全事件
- 系统/架构的重大变更
- 值得长期保留的经验教训

### 不放
- 日常对话记录 → `logs/`
- 自动生成的会话日志 → `session-logs/`

### 命名规范
```
{事件类型}-{简短描述}.md
```
示例：
- `向量DB崩溃根因与修复.md`
- `浏览器实例-规则绑定.md`
- `project-rules-engine-features.md`
- `session-auto-logger-deployment.md`

### 文件格式
```markdown
---
date: YYYY-MM-DD
type: event | incident | milestone | decision
subtype: 自由文本
category: project | infrastructure | security
important: true | false
tags: [关键词列表]
---

# 标题

## 🕐 事件时间
何时发生

## 📍 根因 / 背景
发生了什么

## 🔍 诊断链路
（可选）如何排查的

## 🛠️ 修复方案
（可选）怎么解决的

## ✅ 修复结果
（可选）最终状态

## 📋 启示
（可选）以后如何避免
```

### 写入时机
- 故障排查完成后
- 重大决策做出时
- 重要里程碑达成时
- 系统架构变更后

---

## 📁 logs/ — 每日流水

### 存放内容
- 每天的对话记录摘要
- project-rules-engine 自动提取的工具调用和文件操作
- 每日发生的小型事件

### 命名规范
```
YYYY-MM-DD.md
```

### 写入方式
- **自动写入：** project-rules-engine 插件自动提取当天工具调用和文件操作
- **手动写入：** 我主动记录需要在日期粒度保留的信息

### 自动生成格式
```markdown
## 🔧 工具调用记录
- {时间戳} 调用 {工具名} 操作 {目标}

## 📝 文件操作记录  
- {时间戳} {操作} {文件路径}
```

### daily_review 标记
已被 daily_review.py 提取精华的日志会加上 `<!-- daily_reviewed -->`。

---

## 📁 session-logs/ — 会话归档

### 存放内容
- 原生 session 归档的 .md（由 OpenClaw 管理）

### 规则
- 不要手动写入、编辑或删除
- 仅供 memory_search 检索和 session-logs 技能分析
- 由 OpenClaw 原生自动管理

### 文件命名
```
{agent}_{session}_{timestamp}.md
```

---

## 📁 skills/ — 技能索引

### 存放内容
- SKILL.md 的元信息索引（名称、描述、文件路径、tags）
- 技能之间的依赖关系和分类

### 管理方式
- 插件自动管理
- 用于 memory_search 返回技能结果时快速定位

### 文件结构
```markdown
# 技能索引

| 技能名 | 描述 | 版本 | 分类 |
|--------|------|------|------|
| browser-automation | 浏览器自动化 | sha256:xxx | 自动化 |
| vector-db | 向量数据库 | sha256:xxx | 基础设施 |
```

### 手动维护
当新技能安装或删除时，更新 INDEX.md。

---

## 🔄 写入流程

```
事件发生
  ↓
是日常小事件？ → logs/YYYY-MM-DD.md（自动/手动）
  ↓
是重要的特殊事件？ → memory/events/{类型}-{描述}.md（手动）
  ↓
有价值可复用的知识？ → 向量库（通过 memory_add 手动或 daily_review 自动）
```

---

## 📊 和向量库的分工

| 本地记忆 `memory/` | 向量库 `vector-db/` |
|---------------------|---------------------|
| 日常流水（logs/） | 精华（essence） |
| 特殊事件（events/） | 学习资料 |
| 技能索引（skills/） | 失败经验 |
| 会话归档（session-logs/） | 重要决策 |
| 按文件/日期检索 | 语义搜索 |

**规则：** 本地是"按时间线的事件记录"，向量库是"按主题的知识沉淀"。

---

## ⚠️ 红线

- **events/ 不要塞日常对话** — 那是 logs/ 的职责
- **logs/ 不要重复 events/ 的内容** — 如果有重大事件，在 logs/ 里引用 events/ 文件名即可
- **session-logs/ 绝对不手动改** — 原生管
- **events/ 不是垃圾桶** — 只有"值得长期回顾"的才放进来
