# 定时任务事件记录：D3-月度体检报告

> 📅 建立时间：2026-07-14  
> 📋 cron ID：25726176-92a1-46b8-b8e3-48779cfee5e8  
> ⏰ 调度：0 3 1 * * 每月1号 03:00  tz: Asia/Shanghai  
> 🤖 模型：内置（不需要LLM）  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：600s（10分钟）

## 1. 建立目的

解决"记忆系统长期运行状态无法汇总到一份报告"的问题。

D3 之前：
- 覆盖率信息在 A1 的 .coverage_state.json 里
- 命中率信息在 D1 的 .hit_rate_state.json 里
- 向量库质量信息在 maintenance 日志里
- 复盘状态在 .unified_review_state.json 里

这些信息分散。D3 把它们聚合为一份月度报告，让用户一图看尽全局。

## 2. 运转逻辑

```
Step 1: 运行 monthly_health_report.py
Step 2: 采集数据：
  a. 向量库状态（条目总数、分类分布：type数量、最近30天活跃天数）
  b. session-logs 覆盖（总文件数、近7天新增、近30天新增、平均大小）
  c. cron 任务状态（读取 .unified_review_state.json / .coverage_state.json 等）
Step 3: 趋势分析：
  → 统计最近14天每天新增条目数
  → 对比前后半周期，判断趋势（up/down/stable）
  → 计算峰值日
Step 4: 评分：
  → 基础分 100
  → 扣分项：向量库异常(-30)、条目过少(-10)、session-logs异常(-20)、近7天无新log(-15)、趋势异常(-10)
Step 5: 评分 < 70 → 重点标注问题项
Step 6: 写入 .monthly_health_report.json
Step 7: 推送微信汇报
```

## 3. 输入 / 触发条件

- cron 触发：每月1号 03:00
- 数据源：向量库 + session-logs + 各类 .state.json 文件

## 4. 输出 / 产物

- `memory/.monthly_health_report.json` — 完整报告
- 微信汇报：评分 + 异常标注 + 趋势

## 5. 评判标准

- ✅ 合格：评分 ≥ 70 + 报告成功推送
- ⚠️ 告警：评分 < 70，需列出问题清单
- ❌ 故障：脚本执行失败 / 报告推送失败

## 6. 故障处理

- 某个数据源缺失（如 .coverage_state.json 不存在）→ 跳过该项评分，标注"数据不足"
- 评分过低 → 自动标注建议优先修复的问题

## 7. 相关脚本/文件

- `scripts/monthly_health_report.py` — 主报告生成脚本
- `memory/.monthly_health_report.json` — 报告持久化

## 8. 与其他任务的关联

- 汇总 A1/B3/D1/memory-maintenance/A2 的所有状态文件
- 与 C1（每月1号 03:00）：同天运行，C1 用 Agnes LLM，D3 纯规则，时间上同一时段但不冲突
