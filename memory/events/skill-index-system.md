---
date: 2026-07-13
type: event
subtype: 系统改造
category: infrastructure
important: true
tags: [skills,token,索引,openclaw]
---

# 技能索引系统改造

## 🕐 事件时间
2026-07-13 02:45–02:47

## 背景

原本 56+ 个 available_skills 全部注入 system prompt `<available_skills>` 区块，每次对话浪费大量 token。

## 改动

### ① 停止技能注入
- `<available_skills>` 区块保留功能但**不再注入任何技能信息**
- LLM 自己决定用什么技能，全部由内置工具路由处理

### ② 分类索引文件
- **`memory/skills/INDEX.md`** — 按 9 类分类（写作、编程、通讯、AI、媒体、协作、工具、生活、其他），包含技能名 + 描述
- 原生记忆搜索自动索引，语义搜索也能命中

### ③ 自动扫描脚本
- **`workspace/build_skill_index.py`** — Python 脚本，扫描官方/自定义/用户三个 skills 目录
- 按关键词规则分类，自动去重
- Cron 任务：每天 01:00 自动运行

### ④ 两条路径
- **索引文件（精确）**：`memory/skills/INDEX.md`
- **语义搜索（模糊）**：原生 memory_search + 向量库
