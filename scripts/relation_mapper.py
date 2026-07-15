# -*- coding: utf-8 -*-
"""
C1: 记忆关系图谱 — 数据收集脚本
扫描向量库全部条目，为 agnes 生成关系分析 prompt。
agnes 输出条目间的因果/补充/矛盾/顺序关系。

用法：
  python relation_mapper.py              # 生成关系分析prompt
  python relation_mapper.py --sample 50  # 抽样50条（避免prompt过长）
  python relation_mapper.py --dry-run    # 只输出数据
"""
import sys, io, os, json, urllib.request, datetime, random

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
PROMPT_FILE = os.path.join(ROOT, 'memory', '.c1_prompt.txt')
RELATION_DB = os.path.join(ROOT, 'memory', '.relation_db.json')

def collect_entries(sample_size=0):
    """收集向量库条目"""
    try:
        data = json.dumps({'query': 'all memories complete list', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        hits = result.get('hits', [])
        
        entries = []
        for hit in hits:
            entries.append({
                'id': hit['id'][:12],
                'text': hit.get('text', ''),
                'type': hit.get('metadata', {}).get('type', ''),
                'subtype': hit.get('metadata', {}).get('subtype', ''),
                'date': hit.get('metadata', {}).get('date', ''),
            })
        
        if sample_size and len(entries) > sample_size:
            random.seed(42)  # 可复现抽样
            entries = random.sample(entries, sample_size)
        
        return entries
    except Exception as e:
        print(f"搜索失败: {e}")
        return []

def generate_prompt(entries):
    """生成关系分析 prompt"""
    prompt_lines = [
        "# C1: 记忆关系图谱构建任务",
        "",
        f"共分析 {len(entries)} 条记忆，请识别条目间的语义关系。",
        "",
        "## 关系类型定义",
        "- **causal**（因果）: A导致了B，或B是A的结果",
        "- **supplementary**（补充）: A和B描述同一事物的不同方面",
        "- **contradictory**（矛盾）: A和B存在冲突或对立",
        "- **sequential**（顺序）: A和B是同一段时间线的前后步骤",
        "- **related**（相关）: A和B有明确关联但不属于以上类型",
        "",
        "## 任务",
        "1. 通读所有记忆条目",
        "2. 找出存在上述关系的条目对",
        "3. 为每对关系标注类型和简要说明",
        "4. 输出关系图谱",
        "",
        "## 输出格式（严格遵循）",
        "```json",
        "{",
        '  "relations": [',
        '    {"from": "条目ID", "to": "条目ID", "type": "causal|supplementary|contradictory|sequential|related", "reason": "简要说明"}',
        '  ]',
        "}",
        "```",
        "",
        "## 记忆数据",
    ]
    
    for e in entries:
        prompt_lines.append(f"\n[{e['id']}] {e['date']} {e['type']}/{e['subtype']}:")
        prompt_lines.append(f"  {e['text'][:150]}")
    
    return '\n'.join(prompt_lines)

def main():
    dry_run = '--dry-run' in sys.argv
    sample_size = 0
    
    if '--sample' in sys.argv:
        idx = sys.argv.index('--sample')
        if idx + 1 < len(sys.argv):
            sample_size = int(sys.argv[idx + 1])
    
    print("扫描向量库...")
    entries = collect_entries(sample_size)
    print(f"共 {len(entries)} 条")
    
    if not entries:
        print("无数据，跳过")
        return
    
    if dry_run:
        print("\n[干跑模式] 不生成 prompt 文件")
        return
    
    prompt = generate_prompt(entries)
    
    with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
        f.write(prompt)
    
    print(f"\nPrompt 已保存: {PROMPT_FILE}")
    print(f"Prompt 长度: {len(prompt)} 字符")
    print(f"建议: 如果 agentTurn 超时，使用 --sample 30 减少数据量")

if __name__ == '__main__':
    main()
