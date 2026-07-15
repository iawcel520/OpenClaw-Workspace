# 定时任务事件记录：A1-覆盖率监控

> 📅 建立时间：2026-07-14  
> 📋 cron ID：bad90324-367a-4950-958a-5fae453ae002  
> ⏰ 调度：35 1 * * * 每天 01:35  tz: Asia/Shanghai  
> 📝 调整：2026-07-14 22:40 由 01:30 错峰改为 01:35（原与 B3 并发）  
> 🤖 模型：内置（不需要LLM）  
> 🔄 状态：enabled  
> 📬 投递：none（静默，仅告警时推送给用户）  
> ⏱️ 超时：60s

## 1. 建立目的

解决"记忆系统运行是否正常只能靠人主动发现"的问题。在体检（2026-07-14）之前，session-logs 的生成完全黑盒：
- session-auto-logger 插件崩溃了也不知道
- unified-review 没跑也不知道
- 向量库几天没新增条目还是不知道

A1 是"系统健康晴雨表"——每日自动检查，有问题才喊人，没问题静默。

## 2. 运转逻辑

```
Step 1: 运行 coverage_monitor.py
Step 2: 脚本检查：
  a. session-logs/ 目录下今日新建 .md 文件数量
  b. 向量库今日新增条目数（date=今天的 hits 数）
  c. 扫描总量对比
Step 3: 判断告警
  → 今日 session-log 新文件 = 0 → ⚠️
  → 今日向量库新增条目 = 0 → ⚠️
Step 4: 有告警则发微信给用户，无告警则完全静默（NO_REPLY）
Step 5: 状态写入 .coverage_state.json
```

## 3. 输入 / 触发条件

- cron 触发：每天 01:30（在 unified-review 00:50 之后1小时，确保复盘数据已写入）
- 输入源1：memory/session-logs/ 目录（检查 + os.path.getctime 计算今日新增）
- 输入源2：向量库 /v1/memory/search（全量扫描，按 metadata.date 过滤今日）

## 4. 输出 / 产物

- `memory/.coverage_state.json`（检查时间、session-log统计、向量库统计、告警列表）
- 有告警时：微信推送给用户（channel: openclaw-weixin）
- 无告警时：无任何输出

## 5. 评判标准

- ✅ 合格：今日 session-log 新文件 ≥ 1 且 今日向量库新增条目 ≥ 1
- ⚠️ 告警条件A：今日无 session-log 新文件（可能会话未启动或插件未写入）
- ⚠️ 告警条件B：今日向量库无新增条目（可能统一复盘未执行）
- ❌ 故障：Vector DB health 检查失败、脚本运行异常

## 6. 故障处理

- Vector DB 失败 → 脚本内部 try/catch 捕获，将 error 字段写入 .coverage_state.json
- 连续3天告警 → 系统中未内置自动通知升级，需人工关注

## 7. 相关脚本/文件

- `scripts/coverage_monitor.py` — 主监控脚本
- `memory/.coverage_state.json` — 状态持久化

## 8. 与其他任务的关联

- 与 unified-review（00:50）：A1 在 01:30 检查复盘是否已执行并产生新条目
- 与 B3（01:40）：错峰 5 分钟，A1 先跑覆盖率检查，B3 随后检查增量标记
- 与 D3（月度体检）：D3 汇总 A1 的 .coverage_state.json，计算月度覆盖率趋势
