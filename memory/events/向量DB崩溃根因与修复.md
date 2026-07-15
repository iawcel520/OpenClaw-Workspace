---
date: 2026-07-13
type: event
subtype: 服务崩溃
category: infrastructure
important: true
tags: [vector-db,chromadb,huggingface,powershell,scheduled-task]
---

# 向量 DB 崩溃根因与修复

## 🕐 事件时间
2026-07-13 04:25（首次崩溃） → 11:52（排查开始） → 12:09（修复完成）

## 📍 根因

**Scheduled Task 以 SYSTEM 用户运行 vector-db.py，找不到 BGE 模型缓存。**

向量 DB Scheduled Task 运行用户为 `SYSTEM`，其 HOME 目录是：
```
C:\Windows\System32\config\systemprofile\
```

而 BGE 模型（SentenceTransformers/bge-base-en-v1.5）的缓存路径是：
```
C:\Users\Administrator\.cache\huggingface\hub\models--BAAI--bge-base-en-v1.5
```

SYSTEM 用户的 HOME 不在 Administrator 下，SentenceTransformers 找不到缓存，尝试重新下载，但由于 SYSTEM 用户的网络限制/路径权限/TLS 问题导致下载失败，最终被 SIGKILL。

## 🔍 诊断链路

| 检查项 | 结果 |
|--------|------|
| `python -c "import sentence_transformers"` | ✅ 正常 |
| `python -c "import chromadb"` | ✅ 正常 |
| SentenceTransformer("BAAI/bge-base-en-v1.5") | ✅ 32秒完成，模型完好 |
| Administrator HF 缓存 | ✅ 存在 |
| SYSTEM `.cache\huggingface` | ❌ 不存在 |
| hf-mirror.com 连通性 | ✅ 102ms 延迟 |
| 端口 8989 | ❌ 无进程监听 |
| Scheduled Task 最近运行 | 08:38 端口 bind 失败，0x80070000 |
| chroma.sqlite3 | ✅ 668KB，数据完好 |
| 磁盘/内存 | ✅ 内存 15.94GB 用量 38.8%，磁盘剩余 145GB |

## 🛠️ 修复方案

在 vector-db.py 启动前硬编码 HF_HOME：

```python
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# Fix: 以 SYSTEM 运行时 HOME 路径错误，需要手动指定 HF 缓存目录
os.environ["HF_HOME"] = r"C:\Users\Administrator\.cache\huggingface"
```

这使得无论什么用户运行脚本，HF_HOME 始终指向正确的模型缓存路径。

## ✅ 修复结果

```
$ schtasks /run /tn 'OpenClawVectorDB'
# 等待 15 秒后...
$ curl http://127.0.0.1:8989/health
{"status": "ok", "dimension": 768, "documents": 24}
```

向量 DB 恢复正常。

## 📋 启示

- Scheduled Task 的用户身份导致路径解析问题非常隐蔽，不检查很难发现
- 以后部署服务时，应将 HF_HOME / CUDA_PATH 等关键环境变量显式声明
- 心跳监控需要能区分"服务挂"和"启动失败"两种不同场景，并做不同的告警策略
