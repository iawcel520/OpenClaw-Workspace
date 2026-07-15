# 定时任务事件记录：memory-maintenance（记忆维护）

> 📅 建立时间：2026-07-14（任务本身早于此次体检即存在，本次体检改写了其执行时间和模型）  
> 📋 cron ID：45020373-4c6d-4c46-bfb6-0ab5fb7101c3  
> ⏰ 调度：40 0 */10 * * 每10天 00:40  tz: Asia/Shanghai  
> 🤖 模型：agnes（内置模型，后改为 agnes-2.0-flash）  
> 🔄 状态：enabled  
> 📬 投递：none（静默）  
> ⏱️ 超时：300s

## 1. 建立目的

解决"向量库随时间增长出现重复和质量下降"的问题。

在 memory-maintenance 之前：
- 记忆反复写入，同一件事多条记录长期并存
- 低质量条目积累（过短内容、格式不规范）
- 向量库相关性排序被干扰

memory-maintenance 定期去重合并 + 质量校验，保持向量库小而精。

## 2. 运转逻辑

```
Step 1: 运行 memory_maintenance.py
Step 2: 去重合并（语义相似度 > 0.92）：
  → 全量扫描向量库
  → 两两比较 text 的 embedding 相似度
  → 相似度 > 0.92 → 合并为一条（保留较完整的那条，合并 metadata）
Step 3: 质量校验：
  → 缺失字段检查：必填字段 type/subtype/date 是否完整
  → 无效类型检查：type 不在 [learning/failure/skill/event/decision] 中
  → 过短清洗：text长度 < 10字
Step 4: 健康检查：
  → vector DB health endpoint
  → embedding API 维度验证
  → 全量文档数统计
Step 5: 写入维护日志（memory/maintenance/目录）
```

## 3. 输入 / 触发条件

- cron 触发：每10天 00:40
- 输入源：向量库全量数据

## 4. 输出 / 产物

- 合并去重后的向量库（写回）
- 质量校验报告（问题条目列表、建议操作）
- health check 报告

## 5. 评判标准

- ✅ 合格：去重完成 + 质量全OK + health healthy
- ⚠️ 告警：发现需要手动确认的合并（相似度在 0.85-0.92 之间，不确定是否真重复）
- ❌ 故障：脚本执行报错 / 向量库连接异常 / 合并后发现数据丢失

## 6. 故障处理

- 向量库连接失败 → 跳过，下次运行时重试
- 合并冲突 → 保留两者（不覆盖），标记为"需人工确认"

## 7. 相关脚本/文件

- `memory_maintenance.py` — 主维护脚本（**注意：不在 scripts/ 目录下，直接在 workspace 根目录**）
- `memory/maintenance/` — 维护日志目录

## 8. 与其他任务的关联

- 与 A2（每月15号）：maintenance 做"精确去重"，A2 做"质量清理"。两者互补。A2 的阈值(>180天)更宽松
- 与 D3（月度体检）：D3 汇总 maintenance 结果，纳入月度评分
