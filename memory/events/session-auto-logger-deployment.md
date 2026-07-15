---
date: 2026-07-13
type: event
subtype: 功能部署
category: infrastructure
important: true
tags: [session-auto-logger,openclaw,会话日志,plugin]
---

# 会话自动日志扩展（session-auto-logger）部署上线

## 🕐 事件时间
2026-07-13 01:12–02:16

## 背景

之前需要人工往 `memory/logs/` 写重要事件，人（包括 LLM）会忘。需要一个自动记录会话内容 + 自动提炼精华的方案。

## 技术方案

### 1. 会话自动日志扩展

**文件：** `extensions/session-auto-logger/index.mjs`（ESM，零外部依赖）
**插件配置：** `extensions/session-auto-logger/openclaw.plugin.json`
**加载方式：** OpenClaw 6.10 原生扩展系统，`definePluginEntry() + api.on()` SDK

**日志输出：** `workspace/memory/session-logs/{sessionKey}_{YYYYMMDD_HHmm}.md`

**6 个 hook：**
| hook | 触发 | 职责 |
|------|------|------|
| `gateway_start` | 启动 | 初始化 logs/session 目录 |
| `session_start(reason=new)` | 新会话 | 创建独立 md 日志文件 |
| `message_received` | 用户消息 | 记录用户提问（含按需创建兜底） |
| `agent_end` | 回复完成 | 记录助手回复（4 种 event shape 兜底） |
| `session_end` | 会话结束 | 写入结束标记 + 清理 |

**关键设计：**
- `getSessionKey()` 兜底 4 层 event 路径取值
- `extractText()` 兼容 string/array/object 三种 content 格式
- `agent_end` 兜底 event.content / event.response / event.reply 三条路径
- 按需创建机制：`session_start` 未触发时，`message_received` 自动创建日志文件

### 2. 每日复盘链路升级

**原链路：** `00:30 daily_review.py` → rules 分析 memory/logs/ → 向量库
**新链路：**
```
00:30 daily_review.py           → rules 分析 memory/logs/（不变）
00:50 session_logs_review.py    → LLM 分析 session-logs/
                              ↓
                  统一存入私有向量库
```

**新增脚本：** `workspace/session_logs_review.py`
- 模型：agnès-2.0-flash（免费，20 rpm, 3 并发）
- 超时：30 分钟
- 20 rpm 速率控制（每 3s 一次请求）
- 文件级去重（`memory/.session_logs_reviewed.json`）
- 语义去重（向量相似度 >70% 跳过）
- 暂态容错（失败文件次日重试）
- 低质量过滤（<30 字对话跳过）

**Cron 任务：** `session-logs-review`，每天 00:50 Asia/Shanghai，isolated 静默运行

### 3. 向量库数据

**事件记录（type=event, subtype=plugin_deployment）**
- id: `272da9e7...`
- 完整记录部署路径：残留文件清理 → 字段兜底修复 → 按需创建机制 → 验证通过

**技能记录（type=skill, subtype=session_auto_log）**
- id: `1e6b77cf...`
- 完整技术方案：6 hook 职责、取值兜底、按需创建设计

**升级记录（type=event, subtype=system_upgrade）**
- id: `e3339bc6...`
- 复盘体系升级描述

## 修复的问题

| # | 问题 | 修复方式 |
|---|------|---------|
| 1 | 残留 `openclaw.json123` 文件导致 compaction 配置校验冲突 | 删除残留文件 |
| 2 | `getSessionKey()` 查找路径不全 | 增加 4 层兜底 |
| 3 | `extractText()` 只处理 string/array | 增加 object 字段直取 |
| 4 | `agent_end` 只从 `event.messages` 拿回复 | 增加 3 条兜底路径 |
| 5 | 按需创建机制缺失 | `message_received` 发现无日志时自动建文件 |
| 6 | 旧数据误导 | 向量库原 18 条旧记录已全部删除 |

## 验证

- 01:51 Gateway 重启，扩展自动发现加载
- 01:55 用户+助手双端写入测试通过
- 日志文件：`agent_main_main_20260713_0151.md`
