# 🩺 心跳检查清单

## ⏱ 频率
每 60 分钟一次

## 🧠 记忆系统健康检测

### 启动时重置追踪
每次心跳先检查系统 boot time：
- 读取 `heartbeat-state.json` 里的 `lastBootTime`
- 如果当前 boot time ≠ 记录值 → 重置所有失败计数器为 0，更新 `lastBootTime`
- 重启后第一次心跳的所有异常立即告警（不等连续两次）

### 检查项

#### 1️⃣ 向量 DB 健康（核心组件）⚠️ 一次异常立即尝试自愈 + 告警
```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8989/health' -TimeoutSec 5
```
- ✅ 正常：返回 `{ "status":"healthy" }` — 跳过
- ❌ 失败：==**进入自愈流程 → 再失败才告警**==
  1. 尝试重启 `OpenClawVectorDB` Windows 任务（`Start-ScheduledTask -TaskName 'OpenClawVectorDB'`）
  2. 等待 5 秒
  3. 再次检查 health 接口
  4. 恢复成功 → 静默通知用户「向量 DB 挂了，已自动重启恢复」
  5. 仍然失败 → **立即微信通知用户「向量DB挂了，自愈失败，需要手动处理」**
- 向量 DB 是所有记忆搜索的基础，挂一次就该喊人，但先给它一次自己活过来的机会

#### 2️⃣ 嵌入 API（连续两次异常才告警）
```powershell
$body = '{"model":"BAAI/bge-base-en-v1.5","input":["健康检测"]}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8989/v1/embeddings' -Method POST -Body $body -ContentType 'application/json' -TimeoutSec 10 | ConvertTo-Json -Depth 3
```
- ✅ 正常：`data[0].embedding` 长度 768 — 跳过
- ❌ 连续两次失败 → 告警

#### 3️⃣ session-logs 目录（仅汇报，不告警）
检查 `workspace/memory/session-logs/` 最新日志文件的生成时间
- ✅ 汇报最新日志时间，无异常逻辑

### 结果处理
- 全部正常 → 静默跳过
- 向量 DB 异常一次 → 立即通知用户
- 嵌入 API 连续两次异常 → 通知用户
- 重启后首次心跳异常 → 全部立即通知

### 💓 心跳状态追踪
存于 `memory/heartbeat-state.json`：
```json
{
  "lastBootTime": 1783881000,
  "lastCheckTime": 1783897130,
  "vectorDbConsecutiveFailures": 0,
  "embeddingConsecutiveFailures": 0,
  "sessionLogsFailures": 0
}
```
