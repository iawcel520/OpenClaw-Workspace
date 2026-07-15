# 定时任务事件记录：C1-记忆关系图谱

> 📅 建立时间：2026-07-14  
> 📋 cron ID：2fd2d1c8-69ec-4ee9-aec1-ee2a24e5db18  
> ⏰ 调度：0 3 1 * * 每月1号 03:00  tz: Asia/Shanghai  
> 🤖 模型：agnes-2.0-flash  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：1800s（30分钟）

## 1. 建立目的

解决"记忆条目之间是孤立的，无法回答'这件事从头到尾是怎么回事'"的问题。

C1 之前：
- 搜索"bug修复"得到5条独立记录，但无法知道这5条的时间线
- 不知道"先修了什么、后修了什么、最终怎么解决的"
- 不能回答因果关系（"这个bug是因为上次改了什么引起的吗？"）

C1 构建条目间的因果/补充/矛盾/顺序关系，让记忆变成有连接的知识图。

## 2. 运转逻辑

```
Step 1: 运行 relation_mapper.py --sample 30
  → 从向量库随机抽样30条记忆
  → 生成 memory/.c1_prompt.txt（含抽样数据 + 任务指令）
Step 2: agentTurn（agnes）读取 prompt
  → 通读30条记忆
  → 条款间关系：causal / supplementary / contradictory / sequential / related
  → 为每一对关系标注类型和简要说明
Step 3: 输出 JSON → .relation_db.json
Step 4: 推送微信汇报
```

## 3. 输入 / 触发条件

- cron 触发：每月1号 03:00（与 D3 同一时段但错开，同天但不冲突）
- 输入源：向量库全量数据（抽样）

## 4. 输出 / 产物

- `memory/.relation_db.json` — 关系图谱持久化
  - relations: [{from: 条目ID, to: 条目ID, type: 类型, reason: 说明}]
- 微信汇报：分析条数、发现关系数、关系类型分布

## 5. 评判标准

- ✅ 合格：发现 ≥ 5 条关系 + 图谱写入成功
- ⚠️ 告警：关系 < 5（可能样本少或记忆关联度低）
- ❌ 故障：脚本报错 / agnes 输出 JSON 解析失败 / 关系库写入失败

## 6. 故障处理

- agnes 输出超长或格式异常 → agentTurn 捕获解析错误，提示"输出格式异常，需要手动修复"
- 关系库写入失败 → 保留旧版本
- 抽样无关系（输出空图谱） → 汇报"本次抽样记忆间未发现明确关系"

## 7. 相关脚本/文件

- `scripts/relation_mapper.py` — 数据收集 + prompt 生成
- `memory/.c1_prompt.txt` — 中间 prompt 文件
- `memory/.relation_db.json` — 关系库持久化

## 8. 与其他任务的关联

- 与 C2（周三）：C2 识别实体（名词），C1 建立关系（动词/连接）。实体库是点，关系图是边
- 与 D3（每月1号）：同天运行，D3含"cron 任务运行状态"，会记录 C1 是否运行
