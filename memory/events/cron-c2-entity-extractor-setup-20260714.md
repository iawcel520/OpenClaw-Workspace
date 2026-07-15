# 定时任务事件记录：C2-人物项目实体库

> 📅 建立时间：2026-07-14  
> 📋 cron ID：9a22bbc8-c363-4392-a549-3b1116ad981f  
> ⏰ 调度：0 2 * * 3 每周三 02:00  tz: Asia/Shanghai  
> 🤖 模型：agnes-2.0-flash  
> 🔄 状态：enabled  
> 📬 投递：announce → openclaw-weixin  
> ⏱️ 超时：1200s（20分钟）

## 1. 建立目的

解决"人物关系和项目关联只能靠向量语义搜索匹配，且搜索准确率低"的问题。

在 C2 之前：
- 搜索"上次小李让我修的问题"只能靠关键词撞运气
- 搜索"OpenClaw用了什么数据库"依赖相似度
- 一问"我们上次做了哪些项目"系统完全无法回答（因为没建索引）

C2 建立实体库（人物/项目/工具/产品/概念）+ 关系图谱，让管理层检索成为可能。

## 2. 运转逻辑

```
Step 1: 运行 entity_extractor.py
  → 扫描全量向量库
  → 正则提取英文候选（工具/产品名）和中文候选（人物/项目名）
  → 按频次排序 → 生成 memory/.c2_prompt.txt
Step 2: agentTurn（agnes）读取 prompt
  → 识别真正的实体（排除停用词/无意字符串）
  → 分类：person / project / tool / product / concept
  → 合并同义词（如"豆包"和"豆包浏览器"可能合并）
  → 建立实体关系
Step 3: 输出 JSON 实体库 → 写入 .entity_db_new.json
Step 4: 对比旧 .entity_db.json → 统计新增/变化/合并
Step 5: 覆盖旧库 → 推送微信汇报
```

## 3. 输入 / 触发条件

- cron 触发：每周三 02:00（02:00 时段无其他 Agnes 任务，与 B1 周日错开）
- 输入源：向量库全量数据

## 4. 输出 / 产物

- `memory/.entity_db.json` — 结构化实体库
  - entities: [{name, type, frequency, aliases}]
  - relations: [{from, to, type}]
- 微信汇报：新增实体数、关系数、分类统计

## 5. 评判标准

- ✅ 合格：实体库成功更新（entities > 0）+ 微信汇报成功发出
- ⚠️ 告警：无新增实体（可能数据量不够，或agnes理解异常）
- ❌ 故障：脚本报错 / agnes 输出 JSON 解析失败 / 实体库写入失败

## 6. 故障处理

- 脚本执行失败 → agentTurn 直接告诉用户
- agnes 输出非 JSON → agentTurn 捕获解析错误，提示"实体库格式异常，需要手动修复"
- 实体库写入失败 → 保留旧版本 .entity_db.json（不会覆盖）

## 7. 相关脚本/文件

- `scripts/entity_extractor.py` — 数据收集 + prompt 生成
- `memory/.c2_prompt.txt` — 中间 prompt 文件
- `memory/.entity_db.json` — 实体库持久化

## 8. 与其他任务的关联

- 与 B1（周日）：B1 处理记忆聚合，C2 处理实体关联，两者互补
- 与 C1（每月1号）：C1 的建立关系图谱，C2 建的实体库，两者数据互补
