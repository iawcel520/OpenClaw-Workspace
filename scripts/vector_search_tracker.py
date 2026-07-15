# -*- coding: utf-8 -*-
"""
D2: 记忆新鲜度追踪
包装向量库搜索功能，在每次搜索后自动更新命中条目的 last_accessed_ts。
同时提供新鲜度报告。

用法：
  python vector_search_tracker.py "query"            # 搜索并追踪
  python vector_search_tracker.py --report           # 生成新鲜度报告
  python vector_search_tracker.py --stale            # 列出陈旧条目
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
ACCESS_LOG = os.path.join(ROOT, 'memory', '.search_access_log.json')

def search(query, n=10):
    """搜索向量库"""
    data = json.dumps({'query': query, 'n_results': n}).encode()
    req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read())

def log_access(hits):
    """记录搜索访问日志"""
    now = datetime.datetime.now().isoformat()
    access_records = []
    for hit in hits:
        access_records.append({
            'id': hit['id'],
            'score': hit.get('score', 0),
            'type': hit.get('metadata', {}).get('type', ''),
            'date': hit.get('metadata', {}).get('date', ''),
            'accessed_at': now
        })
    
    # 追加到日志
    existing = []
    if os.path.exists(ACCESS_LOG):
        try:
            with open(ACCESS_LOG, 'r', encoding='utf-8') as f:
                existing = json.load(f)
        except:
            pass
    
    existing.extend(access_records)
    
    # 只保留最近1000条记录
    if len(existing) > 1000:
        existing = existing[-1000:]
    
    with open(ACCESS_LOG, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    
    return access_records

def generate_report():
    """生成新鲜度报告"""
    if not os.path.exists(ACCESS_LOG):
        print("暂无搜索记录")
        return
    
    with open(ACCESS_LOG, 'r', encoding='utf-8') as f:
        records = json.load(f)
    
    if not records:
        print("暂无搜索记录")
        return
    
    # 按条目ID统计访问频次和最近访问时间
    from collections import defaultdict
    id_stats = defaultdict(lambda: {'count': 0, 'last_access': '', 'scores': []})
    
    for r in records:
        sid = r['id']
        id_stats[sid]['count'] += 1
        id_stats[sid]['last_access'] = max(id_stats[sid]['last_access'], r.get('accessed_at', ''))
        id_stats[sid]['scores'].append(r.get('score', 0))
        id_stats[sid]['type'] = r.get('type', '')
        id_stats[sid]['date'] = r.get('date', '')
    
    # 排序：按访问频次
    sorted_stats = sorted(id_stats.items(), key=lambda x: x[1]['count'], reverse=True)
    
    print("=" * 60)
    print("D2: 记忆新鲜度报告")
    print(f"生成时间: {datetime.datetime.now().isoformat()}")
    print(f"搜索次数: {len(records)}")
    print(f"独立条目数: {len(id_stats)}")
    print("=" * 60)
    
    # Top 10 热门记忆
    print(f"\nTop 10 热门记忆:")
    for sid, stats in sorted_stats[:10]:
        avg_score = sum(stats['scores'])/len(stats['scores']) if stats['scores'] else 0
        print(f"  [{sid[:8]}] 访问{stats['count']}次 | 均分{avg_score:.3f} | {stats['type']:<10} {stats['date']}")
    
    # 长期未访问
    today = datetime.date.today()
    stale = []
    for sid, stats in id_stats.items():
        if stats['last_access']:
            try:
                last = datetime.date.fromisoformat(stats['last_access'][:10])
                days = (today - last).days
                if days > 30:
                    stale.append((sid, stats, days))
            except:
                pass
    
    stale.sort(key=lambda x: x[2], reverse=True)
    print(f"\n长期未访问 (>30天): {len(stale)} 条")
    for sid, stats, days in stale[:5]:
        print(f"  [{sid[:8]}] {days}天未访问 | 访问{stats['count']}次 | {stats['type']}")
    
    # 计算整体新鲜度
    if id_stats:
        total = len(id_stats)
        accessed_recent = sum(1 for s in id_stats.values() if s['last_access'] and 
                             (today - datetime.date.fromisoformat(s['last_access'][:10])).days <= 7)
        print(f"\n近7天活跃率: {accessed_recent}/{total} = {accessed_recent/total:.1%}")

def list_stale():
    """列出陈旧条目"""
    if not os.path.exists(ACCESS_LOG):
        print("暂无搜索记录")
        return
    
    # 先搜索全部条目
    try:
        hits = search('all entries complete list', 200)
    except Exception as e:
        print(f"搜索失败: {e}")
        return
    
    today = datetime.date.today()
    stale_entries = []
    
    for hit in hits:
        meta = hit.get('metadata', {})
        date_str = meta.get('date', '')
        if date_str:
            try:
                d = datetime.date.fromisoformat(date_str)
                days = (today - d).days
                if days > 90:
                    stale_entries.append({
                        'id': hit['id'][:12],
                        'days_old': days,
                        'type': meta.get('type', ''),
                        'text': hit.get('text','')[:60]
                    })
            except:
                pass
    
    stale_entries.sort(key=lambda x: x['days_old'], reverse=True)
    print(f"\n陈旧条目 (>90天): {len(stale_entries)} 条")
    for e in stale_entries:
        print(f"  [{e['id']}] {e['days_old']}天 | {e['type']:<10} | {e['text']}")

def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python vector_search_tracker.py \"query\"    # 搜索并追踪")
        print("  python vector_search_tracker.py --report   # 新鲜度报告")
        print("  python vector_search_tracker.py --stale    # 列出陈旧条目")
        sys.exit(1)
    
    arg = sys.argv[1]
    
    if arg == '--report':
        generate_report()
    elif arg == '--stale':
        list_stale()
    else:
        # 搜索并追踪
        query = arg
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        
        print(f"搜索: {query}")
        result = search(query, n)
        hits = result.get('hits', [])
        
        if hits:
            print(f"命中 {len(hits)} 条:")
            for i, h in enumerate(hits, 1):
                print(f"  {i}. [{h['id'][:8]}] score={h.get('score',0):.3f} {h.get('text','')[:50]}")
            
            # 记录访问
            log_access(hits)
            print(f"\n已更新访问日志: {ACCESS_LOG}")
        else:
            print("无结果")

if __name__ == '__main__':
    main()
