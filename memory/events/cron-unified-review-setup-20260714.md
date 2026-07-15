# 定时任务事件记录：unified-review（统一复盘）

> 📅 建立时间：2026-07-14  
> 📋 cron ID：be63daf1-35bd-48d5-9487-0f56eace11c3  
> ⏰ 调度：50 0 * * * 每天 00:50  tz: Asia/Shanghai  
> 🤖 模型：agnes-2.0-flash  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：1800s（30分钟）

## 1. 建立目的

解决"每日信息碎片无法沉淀为精华记忆"的问题。之前：
- 日常对话记录 session-logs 是原始流水，无法高效检索
- 重要决策和学习散落在对话里，复盘时靠手动回看
- session-logs 目录有文件但从未被分析，形同虚设

统一复盘把每日流水变成结构化精华，存入向量库，让历史对话真正可被未来检索。

## 2. 运转逻辑

```
Step 1: 执行 daily_review.py，输出昨日结构化数据
Step 1.5: session_log_marker.py --pending → 获取待扫描文件
  → 逐个读取：会话时间、消息数、主题、工具调用、决策
  → 扫描完后：session_log_marker.py --mark 标记为已扫描
Step 2: 对 daily_events + session-log 提取精华
  → 分类：learning / failure / decision / event / skill
Step 3: smart_vector_add.py 写入向量库（去重>0.85）
Step 4: 写入 memory/.unified_review_state.json
Step 5: 生成微信推送，announce 自动投递
```

## 3. 输入 / 触发条件

- cron 触发：每天 00:50
- 输入源1：daily_review.py 输出（昨日 events + session_logs 摘要）
- 输入源2：session-logs 目录下未扫描的 .md 文件
- 输入源3：daily_note 和 event_files

## 4. 输出 / 产物

- 向量库新增精华条目（type: learning/failure/decision/event/skill）
- `.unified_review_state.json`（日期、处理数、存储数、分类统计）
- 微信推送摘要（核心事件数 + scanned session-log 数 + 精华数 + 跳过重复数）
- session-logs 文件被标记为已扫描

## 5. 评判标准

- ✅ 合格：处理完所有事件 + session-log，无异常，向量库成功写入新条目
- ⚠️ 告警：微信推送发送失败，但脚本执行成功
- ❌ 故障：daily_review.py 执行报错 / smart_vector_add 连续3条写入失败 / session_log_marker 报错

## 6. 故障处理

失败 → isolated 会话自身报错被记录 → 用户可通过 session-logs 查看失败原因 → 无重试机制（下次 00:50 自然重试）

## 7. 相关脚本/文件

- `scripts/daily_review.py` — 主要数据收集脚本
- `scripts/session_log_marker.py` — B3 增量标记（Step 1.5 调用）
- `scripts/smart_vector_add.py` — A3 去重写入（Step 3 调用）
- `memory/.unified_review_state.json` — 状态持久化

## 8. 与其他任务的关联

- 与 B3（增量标记集成）：B3 在 01:30 检查 unified-review 是否超过3天未运行，如有异常则告警
- 与 A1（覆盖率监控）：A1 在 01:30 检查今日向量库新增条目数，间接验证复盘是否执行
- 与 B1（跨日聚合）：B1 在周日读取本任务积累的向量库新条目，进行跨日聚合
- 与 D1（hit rate）：D1 在周六检验包含本任务存入条目的搜索命中率
