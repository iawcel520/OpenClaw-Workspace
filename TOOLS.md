# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras
_(none configured)_

### SSH
_(none configured)_

### TTS
_(none configured)_
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.

## Private Vector DB

**Server:** `http://127.0.0.1:8989`  
**Startup:** Automatic via `OpenClawVectorDB` Windows task  
**DB Path:** `C:\vector-db`  
**Server script:** `C:\vector-db\vector-db.py`  
**Model:** BAAI/bge-base-en-v1.5 (768d, local)

### Quick Actions

**Search:**
```powershell
$body = '{"query":"your question","n_results":10}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8989/v1/memory/search' -Method POST -Body $body -ContentType 'application/json'
```

> ⚠️ **实际返回格式（ChromaDB v0.4+）：**
> ```json
> {
>   "query": "your question",
>   "total": 50,
>   "hits": [
>     {
>       "id": "abc123...",
>       "text": "记忆的文本内容",
>       "metadata": { "type": "learning", "source": "daily_review", "date": "2026-07-14" },
>       "score": 0.614
>     }
>   ]
> }
> ```
> 遍历用 `result.hits`，不再用 `result.ids/metadatas/distances`。

**Add memory:**
```powershell
$body = '{"texts":["content"],"source":"essence","metadatas":[{"type":"learning"}]}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8989/v1/memory/add' -Method POST -Body $body -ContentType 'application/json'
```

**Check status:**
```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8989/health'
```

### Metadata types for `type` field
- `learning` — learning materials, tutorials, references
- `failure` — 翻车/失败经验
- `skill` — skills, how-to, configurations
- `event` — important events, decisions
- `decision` — key decisions with rationale

### Startup Dependencies (Boot Sequence)
1. `OpenClawVectorDB` — Windows Task, starts vector DB server (ChromaDB + BGE)
2. `OpenClawGateway` — Windows Task, starts OpenClaw (depends on vector DB being up)
3. `OpenClawMemoryRebuild` — Windows Task, runs 30s after boot to rebuild native memory index

**Important:** All three must run for the full memory system to work across sessions.

### Helper scripts
- `C:\Users\Administrator\.openclaw\workspace\import_sessions.py` — one-time import
- `C:\vector-db\vector-db.py` — the server
- `C:\Users\Administrator\.openclaw\workspace\memory_maintenance.py` — every 10 days: health check + dedup + quality
- `C:\Users\Administrator\.openclaw\workspace\rebuild_memory_index.py` — rebuild native index on startup
- `C:\Users\Administrator\.openclaw\workspace\search_vector.py` — quick CLI search of vector DB
- `C:\Users\Administrator\.openclaw\workspace\ps.ps1` — EncodedCommand helper，把命令做 Unicode Base64 编码后执行，适合单行但引号复杂的情况
- `C:\Users\Administrator\.openclaw\workspace\test_pwsh.ps1` — 验证 pwsh 引号处理的测试脚本

## PowerShell 引号注意事项

`exec` 工具通过 PowerShell 壳执行命令，复杂引号嵌套（单引号、双引号、变量）会被中间层吞噬。

**解决方案：** 将完整逻辑写入 `.ps1` 脚本文件，用 `pwsh -File` 执行。

```powershell
pwsh -File 'C:\path\to\script.ps1'
```

脚本内可自由使用任意引号组合、变量、here-string。

- ✅ `pwsh -File` 执行脚本文件 — 100% 不丢引号
- ❌ `pwsh -Command` + 复杂内嵌引号 — 会被 exec 的 PowerShell 壳吃掉


