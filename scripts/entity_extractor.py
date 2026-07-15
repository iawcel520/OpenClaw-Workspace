# -*- coding: utf-8 -*-
"""
C2: 人物/项目/工具实体库 — 数据收集脚本
扫描向量库所有条目，提取出现的专有名词、项目名、工具名。
cron agentTurn（agnes）读取prompt并输出结构化的实体库。

用法：
  python entity_extractor.py              # 生成实体提取prompt
  python entity_extractor.py --dry-run    # 只输出数据
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
PROMPT_FILE = os.path.join(ROOT, 'memory', '.c2_prompt.txt')
ENTITY_DB = os.path.join(ROOT, 'memory', '.entity_db.json')

def collect_all_entries():
    """收集向量库全部条目"""
    try:
        data = json.dumps({'query': 'all memories complete list', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        return result.get('hits', [])
    except Exception as e:
        print(f"搜索失败: {e}")
        return []

def extract_potential_entities(hits):
    """
    预提取候选实体（正则+启发式）。
    精确的实体分类和理解留给 agnes agentTurn。
    """
    import re
    candidates = []
    
    for hit in hits:
        text = hit.get('text', '')
        if not text:
            continue
        
        # 匹配可能的中文专有名词（2-8字）
        # 工具名：包含英文+中文、或纯英文大写缩写
        english_names = re.findall(r'[A-Za-z][A-Za-z0-9_]{1,20}', text)
        # 中文项目/人名（2-8字的连续中文，排除常见词）
        chinese_names = re.findall(r'[\u4e00-\u9fa5]{2,8}', text)
        # 版本号/数字组合
        versions = re.findall(r'v?\d+\.\d+[\.\d]*', text)
        
        candidates.append({
            'id': hit['id'][:12],
            'text': text[:200],
            'date': hit.get('metadata', {}).get('date', ''),
            'english': list(set(english_names)),
            'chinese': list(set(chinese_names)),
            'versions': list(set(versions))
        })
    
    return candidates

def generate_prompt(candidates):
    """生成实体提取 prompt"""
    # 统计频率
    from collections import Counter
    eng_counter = Counter()
    chn_counter = Counter()
    
    for c in candidates:
        for e in c['english']:
            if len(e) >= 3:  # 过滤太短的
                eng_counter[e] += 1
        for e in c['chinese']:
            if 2 <= len(e) <= 6:
                chn_counter[e] += 1
    
    prompt_lines = [
        "# C2: 人物/项目/工具实体库构建任务",
        "",
        f"共扫描到 {len(candidates)} 条记忆，预提取候选实体如下：",
        "",
        f"英文/工具候选（去重后 {len(eng_counter)} 个，按频次排序）:",
    ]
    
    for name, count in eng_counter.most_common(50):
        prompt_lines.append(f"  {name}: {count}次")
    
    prompt_lines.append(f"\n中文候选（去重后 {len(chn_counter)} 个，按频次排序）:")
    for name, count in chn_counter.most_common(80):
        prompt_lines.append(f"  {name}: {count}次")
    
    prompt_lines.extend([
        "",
        "## 任务",
        "1. 分析上述候选词，识别真正的人物、项目名、工具名、产品名",
        "2. 为每个实体分类：person / project / tool / product / concept / other",
        "3. 合并同义词（如'豆包'和'豆包浏览器'可能是同一个）",
        "4. 建立实体关系（如'OpenClaw'-'使用'-'session-auto-logger'）",
        "5. 输出结构化实体库",
        "",
        "## 输出格式（严格遵循）",
        "```json",
        "{",
        '  "entities": [',
        '    {"name": "实体名", "type": "person|project|tool|product|concept", "frequency": 出现次数, "aliases": ["别名1", "别名2"]}',
        '  ],',
        '  "relations": [',
        '    {"from": "实体A", "to": "实体B", "type": "uses|part_of|related_to"}',
        '  ]',
        "}",
        "```",
    ])
    
    return '\n'.join(prompt_lines)

def main():
    dry_run = '--dry-run' in sys.argv
    
    print("扫描向量库全部条目...")
    hits = collect_all_entries()
    print(f"共 {len(hits)} 条")
    
    if not hits:
        print("无数据，跳过")
        return
    
    candidates = extract_potential_entities(hits)
    print(f"预处理完成，候选记忆: {len(candidates)} 条")
    
    if dry_run:
        print("\n[干跑模式] 不生成 prompt 文件")
        return
    
    prompt = generate_prompt(candidates)
    
    with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
        f.write(prompt)
    
    print(f"\nPrompt 已保存: {PROMPT_FILE}")
    print(f"Prompt 长度: {len(prompt)} 字符")
    print(f"\n前 300 字符预览:")
    print(prompt[:300])

if __name__ == '__main__':
    main()
