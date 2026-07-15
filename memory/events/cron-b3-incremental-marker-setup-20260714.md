# 定时任务事件记录：B3-增量标记集成

> 📅 建立时间：2026-07-14  
> 📋 cron ID：ce2bdb83-9c27-47e2-9d0e-9cf53070553a  
> ⏰ 调度：40 1 * * * 每天 01:40  tz: Asia/Shanghai  
> 📝 调整：2026-07-14 22:40 由 01:30 错峰改为 01:40（原与 A1 并发）  
> 🤖 模型：内置（不需要LLM）  
> 🔄 状态：enabled  
> 📬 投递：none（静默）  
> ⏱️ 超时：30s

## 1. 建立目的

解决"统一复盘每次全量扫描 session-logs，效率低且有重复提取"的问题。

在 B3 之前：
- unified-review 每天 00:50 扫描整个 session-logs 目录
- 同一个文件被反复提取，产生重复精华
- smart_vector_add.py 虽可去重，但 LLM 资源浪费在分析旧文件上

增量标记：让 unified-review 每次只处理新文件，已处理过的标记录"已扫描"。B3 定时任务提供旁路监测——如果 unified-review 超过3天未运行，则主动提醒。

## 2. 运转逻辑

```
Step 1: 检查 unified-review 的 lastRunAtMs（最后运行时间戳）
Step 2: 如果超过3天未运行：
  → 运行 session_log_marker.py --pending 查看待扫描文件
  → 如果 pending 数量 > 5：发微信告警
  → 如果 ≤ 5：静默
Step 3: 如果3天内运行过：直接结束（静默）
```

## 3. 输入 / 触发条件

- cron 触发：每天 01:30
- 输入源：session_log_marker.py 的 STATE_FILE（`.session_logs_reviewed.json`）和 unified-review cron 任务的 lastRunAtMs

## 4. 输出 / 产物

- 正常情况：无输出（纯静默）
- 异常情况：微信通知用户"unified-review 超过 N 天未运行，M 个 session-logs 待扫描"

## 5. 评判标准

- ✅ 合格：unified-review 在3天内运行过
- ⚠️ 告警：unified-review 超过3天未运行 且 pending session-log > 5个
- ❌ 故障：session_log_marker.py 执行异常或 STATE_FILE 损坏

## 6. 故障处理

- session_log_marker.py 报错 → 运行失败，30s 超时后自动终止
- STATE_FILE 损坏 → 下次运行会重新创建（覆盖式初始化）

## 7. 相关脚本/文件

- `scripts/session_log_marker.py` — 增量标记主脚本
- `memory/.session_logs_reviewed.json` — 标记持久化

## 8. 与其他任务的关联

- 与 unified-review：B3 监控 unified-review 的运行状态，防漏跑
- 与 A1（01:35）：错峰 5 分钟，A1 先跑覆盖率，B3 随后检查 unified-review 运行间隔
