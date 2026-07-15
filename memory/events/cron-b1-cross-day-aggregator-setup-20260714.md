# 定时任务事件记录：B1-跨日记忆聚合

> 📅 建立时间：2026-07-14  
> 📋 cron ID：11de8bfc-5c6d-437c-8eb8-205d9a0ba75a  
> ⏰ 调度：0 2 * * 0 每周日 02:00  tz: Asia/Shanghai  
> 🤖 模型：agnes-2.0-flash  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：900s（15分钟）

## 1. 建立目的

解决"碎片化日记无法升级为长期洞察"的问题。

B1 之前的问题：
- unified-review 每天存入一条条独立的精华（"今天学了装饰器"、"今天修了bug"）
- 同主题的天数多了，记忆条目变成碎片（"装饰器"出现3次、"bug修复"出现5次）
- 没有"长期模式"——不知道某件事怎么开始的、经历了什么、最终结果

B1 把连续7-30天的记忆聚合成洞察："连续3天在修同一个bug，最终发现是缓存问题"。让日记变故事。

## 2. 运转逻辑

```
Step 1: 运行 cross_day_aggregator.py --days 30
  → 扫描最近30天向量库条目
  → 按关键词粗分组（基于中文词频，每组≥2条）
  → 生成 memory/.b1_prompt.txt（含分组数据 + 任务指令）
Step 2: agentTurn（agnes）读取 prompt
  → 逐组分析：条目间是"同一件事的发展"还是"表面相关"
  → 同一件事 → 聚合成一条"长期模式"记忆
  → 不同事 → 保留独立
  → 输出 AGGREGATED 列表 + KEPT_INDEPENDENT 列表
Step 3: 用 smart_vector_add.py 写入（type=event/subtype=aggregated）
Step 4: 推送微信汇报
```

## 3. 输入 / 触发条件

- cron 触发：每周日 02:00（一周结束时，有一周的数据积累）
- 输入源：向量库最近30天条目（date 在最近30天内）

## 4. 输出 / 产物

- 向量库新增聚合记忆（type: event, subtype: aggregated）
- 微信汇报：扫描条数 / 聚合出条数 / 保留独立条数 / 新写入条数

## 5. 评判标准

- ✅ 合格：聚合出 ≥ 1 条长期模式；或明确说明"主题分散，无需人工聚合"
- ⚠️ 告警：连续3周"无记忆可聚合"（可能记忆系统产出不足）
- ❌ 故障：脚本报错 / agnes 输出格式异常 / smart_vector_add 写入失败

## 6. 故障处理

- 脚本执行失败 → 900s 超时后自动终止
- agnes 输出无有效聚合 → 汇报用户"本周记忆主题分散，未发现可聚合模式"
- smart_vector_add 跳过（高重复率）→ 正常，说明记忆已存在

## 7. 相关脚本/文件

- `scripts/cross_day_aggregator.py` — 数据收集 + prompt 生成
- `scripts/smart_vector_add.py` — 去重写入（被 Step 3 调用）
- `memory/.b1_prompt.txt` — 中间 prompt 文件

## 8. 与其他任务的关联

- 与 unified-review：B1 依赖 unified-review 积累的向量库条目做聚合
- 与 A1：A1 验证"有无产出"，B1 验证"产出的质量（是否足够聚合）"
- 与 C2：B1 聚合记忆内容，C2 聚合实体关系，两者配合使用
