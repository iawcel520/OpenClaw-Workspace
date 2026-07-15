# -*- coding: utf-8 -*-
"""
A3: LLM 提取前去重
在写入向量库之前，先语义搜索检查是否已有相似度>0.85的条目。
如果有则跳过，避免重复存储。

用法（命令行）：
  python smart_vector_add.py "记忆文本" type subtype [date]
示例：
  python smart_vector_add.py "今天学了Python装饰器" learning python 2026-07-14
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

VECTOR_DB = 'http://127.0.0.1:8989'
SIMILARITY_THRESHOLD = 0.85

def search_similar(text, n=5):
    """语义搜索相似条目"""
    data = json.dumps({'query': text, 'n_results': n}).encode()
    req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
    resp = urllib.request.urlopen(req, timeout=10)
    result = json.loads(resp.read())
    return result.get('hits', [])

def add_to_vector(text, entry_type, subtype='', date='', source='smart_add'):
    """写入向量库"""
    body = {
        'texts': [text],
        'source': source,
        'metadatas': [{
            'type': entry_type,
            'subtype': subtype,
            'date': date or datetime.date.today().isoformat(),
            'source': source
        }]
    }
    data = json.dumps(body).encode()
    req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/add', data=data, headers={'Content-Type': 'application/json'})
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read())

def smart_add(text, entry_type, subtype='', date='', source='smart_add', threshold=SIMILARITY_THRESHOLD):
    """智能添加：先去重再写入"""
    similar = search_similar(text)
    
    if similar and similar[0].get('score', 0) >= threshold:
        return {
            'action': 'skipped',
            'reason': f'发现相似度 {similar[0]["score"]:.3f} 的现有条目（阈值 {threshold}）',
            'existing': similar[0]
        }
    
    result = add_to_vector(text, entry_type, subtype, date, source)
    return {
        'action': 'added',
        'result': result
    }

def main():
    if len(sys.argv) < 3:
        print("用法: python smart_vector_add.py \"文本\" type [subtype] [date] [source]")
        print("示例: python smart_vector_add.py \"学了Python装饰器\" learning python 2026-07-14 daily_review")
        sys.exit(1)
    
    text = sys.argv[1]
    entry_type = sys.argv[2]
    subtype = sys.argv[3] if len(sys.argv) > 3 else ''
    date = sys.argv[4] if len(sys.argv) > 4 else ''
    source = sys.argv[5] if len(sys.argv) > 5 else 'smart_add'
    
    print(f"输入: {text[:60]}")
    print(f"类型: {entry_type}/{subtype}")
    print(f"相似度阈值: {SIMILARITY_THRESHOLD}")
    print()
    
    result = smart_add(text, entry_type, subtype, date, source)
    
    if result['action'] == 'skipped':
        print(f"⏭️ 跳过: {result['reason']}")
        print(f"   现有条目: {result['existing'].get('text','')[:80]}")
        print(f"   ID: {result['existing']['id'][:12]}")
    else:
        print(f"✅ 已写入向量库")
        print(f"   返回: {result['result']}")

if __name__ == '__main__':
    main()
