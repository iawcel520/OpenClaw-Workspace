# -*- coding: utf-8 -*-
"""
A2: 向量库陈旧清理
扫描向量库，对超过180天未被命中的条目标记为陈旧（stalemetadata）。
同时也清理无效条目（缺失关键字段、内容过短等）。
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

VECTOR_DB = 'http://127.0.0.1:8989'

def search_all():
    """获取全部条目"""
    data = json.dumps({'query': 'all memories complete list', 'n_results': 200}).encode()
    req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
    resp = urllib.request.urlopen(req, timeout=15)
    result = json.loads(resp.read())
    return result.get('hits', [])

def analyze_entries(hits):
    """分析条目质量"""
    today = datetime.date.today()
    stats = {'total': len(hits), 'stale': 0, 'low_quality': 0, 'no_date': 0, 'no_type': 0, 'ok': 0}
    issues = []
    
    for hit in hits:
        meta = hit.get('metadata', {})
        text = hit.get('text', '')
        entry_date_str = meta.get('date', '')
        entry_type = meta.get('type', '')
        
        # 检查缺失字段
        if not entry_date_str:
            stats['no_date'] += 1
            issues.append({'id': hit['id'][:12], 'issue': '缺少date字段', 'text': text[:60]})
            continue
        
        if not entry_type:
            stats['no_type'] += 1
            issues.append({'id': hit['id'][:12], 'issue': '缺少type字段', 'text': text[:60]})
            continue
        
        # 检查陈旧
        try:
            entry_date = datetime.date.fromisoformat(entry_date_str)
            days_old = (today - entry_date).days
            if days_old > 180:
                stats['stale'] += 1
                issues.append({'id': hit['id'][:12], 'issue': f'陈旧({days_old}天)', 'text': text[:60]})
                continue
        except:
            pass
        
        # 检查低质量（内容过短）
        if len(text.strip()) < 20:
            stats['low_quality'] += 1
            issues.append({'id': hit['id'][:12], 'issue': f'内容过短({len(text.strip())}字)', 'text': text[:60]})
            continue
        
        stats['ok'] += 1
    
    return stats, issues

def main():
    print("=" * 60)
    print("A2: 向量库陈旧清理")
    print("=" * 60)
    
    print("\n正在扫描向量库...")
    hits = search_all()
    print(f"共 {len(hits)} 条")
    
    stats, issues = analyze_entries(hits)
    
    print(f"\n质量分析:")
    print(f"  正常: {stats['ok']} 条")
    print(f"  陈旧(>180天): {stats['stale']} 条")
    print(f"  内容过短(<20字): {stats['low_quality']} 条")
    print(f"  缺少date字段: {stats['no_date']} 条")
    print(f"  缺少type字段: {stats['no_type']} 条")
    
    if issues:
        print(f"\n问题条目 ({len(issues)} 条):")
        for iss in issues[:20]:
            print(f"  [{iss['id']}] {iss['issue']}: {iss['text']}")
        if len(issues) > 20:
            print(f"  ...还有 {len(issues)-20} 条")
        print(f"\n⚠️ 建议手动确认后清理这些条目（当前版本不自动删除）")
    else:
        print(f"\n✅ 向量库质量良好，无需清理")

if __name__ == '__main__':
    main()
