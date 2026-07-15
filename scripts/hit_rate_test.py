# -*- coding: utf-8 -*-
"""
D1: 记忆查询成功率（Hit Rate）
从历史query集合中抽样，跑搜索，计算 top-5 命中率。
如果命中（score > 0.5 且语义相关）则计为成功。

同时生成 queries.txt 作为测试用例库（首次运行时自动生成示例query）。
"""
import sys, io, os, json, urllib.request, datetime, random

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
QUERIES_FILE = os.path.join(ROOT, 'memory', '.hit_rate_queries.txt')
STATE_FILE = os.path.join(ROOT, 'memory', '.hit_rate_state.json')
SAMPLE_SIZE = 20

# 默认测试 query 集合（首次运行生成）
DEFAULT_QUERIES = [
    "记忆系统体检 session-auto-logger 修复",
    "向量库 ChromaDB API 格式 hits results",
    "心跳检查 向量DB健康 自愈重启",
    "OpenClaw Windows任务 开机启动顺序",
    "PowerShell 引号 编码 UTF-8 乱码",
    "技能索引 skill INDEX 自动维护",
    "project-rules-engine 上下文精简",
    "BGE embedding 768维 向量数据库",
    "unified-review 统一复盘 每日扫描",
    "memory-maintenance 去重 质量校验",
    "CODING_RULES 编码规则 脚本规范",
    "浏览器 profile user 登录态保持",
    "向量库分类 learning failure event skill decision",
    "子代理 sessions_spawn 架构师模式",
    "番茄草稿箱 豆包浏览器 启动脚本",
    "vector-db.py ChromaDB server",
    "memory_search 原生搜索 自动索引",
    "每日复盘 daily_review 精华提取",
    "向量库 metadata type subtype source date",
    "session-logs 会话日志 自动化"
]

def ensure_queries_file():
    """确保测试query文件存在"""
    if not os.path.exists(QUERIES_FILE):
        with open(QUERIES_FILE, 'w', encoding='utf-8') as f:
            for q in DEFAULT_QUERIES:
                f.write(q + '\n')
        print(f"  📝 已生成测试query库: {QUERIES_FILE}")
    with open(QUERIES_FILE, 'r', encoding='utf-8') as f:
        return [line.strip() for line in f if line.strip()]

def run_search(query, top_n=5):
    """执行搜索并返回结果"""
    data = json.dumps({'query': query, 'n_results': top_n}).encode()
    req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
    resp = urllib.request.urlopen(req, timeout=10)
    result = json.loads(resp.read())
    return result.get('hits', [])

def judge_hit(query, hits):
    """
    判断搜索是否命中。
    标准：至少有一个 hit 的 score > 0.5
    """
    if not hits:
        return False, 0, "无结果"
    
    top_score = hits[0].get('score', 0)
    if top_score >= 0.6:
        return True, top_score, "优秀命中"
    elif top_score >= 0.5:
        return True, top_score, "有效命中"
    elif top_score >= 0.4:
        return False, top_score, "弱相关"
    else:
        return False, top_score, "未命中"

def main():
    print()
    print("=" * 60)
    print("  D1: 记忆查询成功率（Hit Rate）测试")
    print("=" * 60)
    
    queries = ensure_queries_file()
    print(f"\n  测试query库: {len(queries)} 条")
    
    # 抽样
    sample = random.sample(queries, min(SAMPLE_SIZE, len(queries)))
    print(f"  本次抽样: {len(sample)} 条\n")
    
    hits_count = 0
    results = []
    
    for i, q in enumerate(sample, 1):
        try:
            hits = run_search(q)
            hit, score, verdict = judge_hit(q, hits)
            if hit:
                hits_count += 1
            results.append({'query': q, 'hit': hit, 'score': score, 'verdict': verdict})
            status = "✅" if hit else "❌"
            print(f"  {status} [{i:2d}] {q[:40]:<40} score={score:.3f} {verdict}")
        except Exception as e:
            results.append({'query': q, 'hit': False, 'score': 0, 'verdict': f'错误: {e}'})
            print(f"  ⚠️ [{i:2d}] {q[:40]:<40} 错误: {e}")
    
    hit_rate = hits_count / len(sample) if sample else 0
    
    print()
    print("=" * 60)
    print(f"  结果: {hits_count}/{len(sample)} = {hit_rate:.1%}")
    print("=" * 60)
    
    # 保存状态
    state = {
        'test_time': datetime.datetime.now().isoformat(),
        'sample_size': len(sample),
        'hits': hits_count,
        'hit_rate': hit_rate,
        'details': results
    }
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    print(f"\n  状态已保存: {STATE_FILE}")
    
    if hit_rate >= 0.8:
        print("  🎯 优秀：记忆系统搜索质量良好")
    elif hit_rate >= 0.6:
        print("  📊 合格：记忆系统搜索基本正常")
    else:
        print("  ⚠️ 需改进：记忆系统搜索命中率偏低")

if __name__ == '__main__':
    main()
