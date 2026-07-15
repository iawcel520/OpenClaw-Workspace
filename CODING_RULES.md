# 编码规则 — 严禁乱码

> 此文件每次会话都会被 memory_search 索引。
> **所有涉及中文的脚本和命令，必须遵守以下规则，否则必然乱码。**

---

## 根因

Windows PowerShell 默认使用 GB2312 (Code Page 936) 作为控制台输入输出编码。
当 `exec` 工具通过 PowerShell 壳执行命令时，中文内容（路径、文件名、对话正文、JSON 数据）
会被 PowerShell 尝试用 GB2312 编码，导致 UTF-8 中文被错误转码为乱码。

典型症状：
- 向量库存储的中文变成 `??????`（问号）
- 脚本输出的中文日志变成乱码
- 文件内容写入后打开是乱码
- inline 命令中的中文路径/参数被截断（如 `C:\Users\Administrator\.cache` 变成 `C:\Users\Administrator\.cache` 但中文名文件找不到）

---

## 规则（严格执行）

### 0. 脚本退出码规范（所有脚本统一）

| 退出码 | 含义 | 使用场景 |
|--------|------|----------|
| 0 | 成功 | 正常完成 |
| 1 | 通用错误 | 未知错误、运行时异常 |
| 2 | 配置/权限错误 | 缺少配置、权限不足、环境未就绪 |
| 3-9 | 保留 | —— |
| 124 | timeout 超时 | 长时间命令未响应 |

```python
# Python 示例
import sys
sys.exit(0)   # 成功
sys.exit(1)   # 通用错误
sys.exit(2)   # 配置错误
sys.exit(124)  # 超时
```

```powershell
# PowerShell 示例
exit 0
exit 1
exit 2
exit 124
```

### 1. 脚本文件编码
所有脚本文件（.py / .ps1 / .bat）必须是 **UTF-8 with BOM** 编码。
- Notepad++ / VS Code 保存时选择 "UTF-8 with BOM"
- 或者 Python 脚本在文件开头加：`# -*- coding: utf-8 -*-`

### 2. Python 脚本 stdout 编码
每个 Python 脚本必须在开头（import 之后）显式设置 UTF-8 stdout：
```python
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
```
或者设置环境变量：`$env:PYTHONIOENCODING='utf-8'`

### 3. PowerShell 脚本输出编码
每个 .ps1 脚本必须显式声明输出编码：
```powershell
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

### 4. 向量库 API 操作 — 禁止 inline PowerShell
**绝对禁止**通过 inline PowerShell 调用向量库 API 并包含中文 JSON：
```powershell
# ❌ 错误 — 中文会被 GB2312 截断
$body = '{"texts":["中文内容"],...}'
Invoke-RestMethod -Uri '...' -Body $body
```

正确做法：把完整逻辑写入 .py 脚本文件，用 `python script.py` 执行：
```python
# ✅ 正确 — Python 内部处理 UTF-8
import requests, json
body = {"texts": ["中文内容"], ...}
r = requests.post(url, json=body)  # requests 自动处理 UTF-8
```

### 5. file_write 工具写中文
通过 `file_write` 工具写入文件时，如果内容是中文字符串，确保：
- 直接用 `write` 工具（OpenClaw 内部处理 UTF-8）
- 或者用 Python 脚本文件操作，脚本内声明 UTF-8 stdout

### 6. exec 命令中的中文路径/参数
避免在 inline exec 命令中直接使用中文路径/文件名。
- **替代方案 1**：写入 .ps1/.py 脚本，由 shell 直接执行（不经过 PowerShell 二次解析）
- **替代方案 2**：用拉丁字母重命名文件和路径（用户项目可见中文名除外）

### 7. 浏览器脚本（Playwright/CDP）
浏览器自动化脚本中如果包含中文（如页面标题、链接文字等待条件）：
- 脚本文件必须是 UTF-8 with BOM
- 脚本开头声明 `# -*- coding: utf-8 -*-` 和 UTF-8 stdout
- 传递给 `evaluate` 或 `waitFor` 的中文字符串用 `Buffer.from(str).toString('base64')` 绕过编码问题，或在脚本内直接定义

---

## 检查清单（每次使用脚本前）

- [ ] 脚本文件是 UTF-8 with BOM？
- [ ] Python 脚本有 `sys.stdout.reconfigure` 或 TextIOWrapper？
- [ ] PowerShell 脚本有 `$OutputEncoding = UTF8`？
- [ ] 向量库 API 调用是通过 .py 脚本文件执行，而不是 inline PowerShell？
- [ ] 没有通过 inline PowerShell 传递中文 JSON？
- [ ] 浏览器脚本中的中文字符串已正确编码？

---

## 应急修复

如果已经出现乱码，执行以下步骤：
