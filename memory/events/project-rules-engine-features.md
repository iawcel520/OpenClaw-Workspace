---
date: 2026-07-13
type: event
subtype: 系统变更
category: infrastructure
important: true
tags: [plugin,project-rules-engine,openclaw,context-pruning]
---

# project-rules-engine 插件 — 保留功能记录

## 🕐 事件时间
2026-07-13（具体时间未记录，为整理保留功能时创建）

## 功能一：项目规则录入（RULES.md 注入）

**机制：** context engine 插件，在 `assemble()` 阶段通过 `systemPromptAddition` 注入项目 RULES.md。

**使用方式：**
- 工具 `project_switch` — 不传参看可用项目，传 `none` 取消绑定
- 绑定后每轮对话自动注入 `<project_rules>...</project_rules>` 到系统提示
- 切换时有文字通知

**目录：** workspace 下任意含 `RULES.md` 的子目录
**文件：** `project-rules-engine/index.js`（入口）+ `lib/scanner.js`

## 功能二：上下文精简（Context Pruning）

**机制：** 在 `assemble()` 中调用 `pruneMessages()`，根据消息总 token 量分三档精简历史工具调用，替换为占位符和摘要。

**三档阈值：**
| Token 量 | 精力度 | 行为 |
|----------|--------|------|
| < 10K | 不精简 | 不动 |
| 10K–50K | 温和 | 精简上一轮及以前的 tool 结果/system 消息 |
| > 50K | 激进 | 精简所有非本轮 tool 消息，含纯 tool_use 的 assistant 消息 |

**归档：** 被精简的消息写入 `project-rules-engine/archives/{sessionId}.jsonl`，7天自动清理
**查询：** 工具 `archive_lookup` 可查询归档记录
**文件：** `lib/pruner.js` + `lib/archiver.js`

## 已废弃（auto-log）

- `flushConversationLog()` — 对话摘要 append 到每日日志
- `flushPendingLogs()` — 工具调用记录 append 到每日日志
- `scanMessagesForToolLogs()` — 扫描 toolCall 块

删除原因：与手写日志同文件混写、重启后状态丢失、非 session 隔离。
