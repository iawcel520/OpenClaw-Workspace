# 定时任务事件记录：D1-记忆查询成功率

> 📅 建立时间：2026-07-14  
> 📋 cron ID：f29d3c33-0938-4dc6-8829-8a24a7a6b10a  
> ⏰ 调度：0 2 * * 6 每周六 02:00  tz: Asia/Shanghai  
> 🤖 模型：内置（不需要LLM）  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：300s（5分钟）

## 1. 建立目的

解决"记忆系统是否真的有用无法量化"的问题。

在 D1 之前：
- 记忆系统有50条记录，但不知道搜索能不能找到
- 向量库条目积累了但相关性排序无法验证
- 一切凭感觉——"好像能搜到"或"好像搜不到"

D1 提供量化指标：命中率（hit rate）= 抽样查询中有多少能被 top-5 命中。

## 2. 运转逻辑

```
Step 1: 运行 hit_rate_test.py
Step 2: 从 .hit_rate_queries.txt 随机抽样20条 query
Step 3: 对每条 query 执行向量库搜索，取 top-5 结果
Step 4: 判断命中：
  → base score ≥ 0.6 → 优秀命中（计入hits）
  → base score ≥ 0.5 → 有效命中（计入hits）
  → base score ≥ 0.4 → 弱相关（不计入hits）
  → base score < 0.4 → 未命中
Step 5: 计算 hit_rate = hits_count / total_sample
Step 6: 写入 .hit_rate_state.json
Step 7: hit_rate < 60% 时告警用户
```

## 3. 输入 / 触发条件

- cron 触发：每周六 02:00
- 输入源1：memory/.hit_rate_queries.txt（测试 query 库）
- 输入源2：向量库搜索 API

## 4. 输出 / 产物

- `memory/.hit_rate_state.json`（测试时间、sample数、命中数、命中率、详细结果）
- 微信汇报：命中率 + 质量评价

## 5. 评判标准

- ✅ 合格：hit_rate ≥ 80%（记忆系统搜索质量良好）
- ⚠️ 告警：60% ≤ hit_rate < 80%（基本正常，有提升空间）
- ❌ 故障：hit_rate < 60%（需要检查向量库质量或 query 库）

## 6. 故障处理

- 向量库连接失败 → 状态文件记录 error 字段，汇报用户
- query 文件缺失 → 脚本自动生成默认 query 集合
- 命中率持续低（连续3次 < 60%）→ 建议检查向量库中条目 text 质量和 metadata 完整性

## 7. 相关脚本/文件

- `scripts/hit_rate_test.py` — 命中率测试主脚本
- `memory/.hit_rate_queries.txt` — 测试 query 库（首次运行自动生成）
- `memory/.hit_rate_state.json` — 状态持久化

## 8. 与其他任务的关联

- 与 A1：A1 验证"有无产出"，D1 验证"产出好不好"
- 与 D2（vector_search_tracker）：D2 追踪实际搜索的命中情况，D1 用固定 query 做标准化测试
- 与 D3（月度体检）：D3 汇总 D1 的命中率趋势
