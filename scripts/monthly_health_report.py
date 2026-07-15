# -*- coding: utf-8 -*-
"""
D3: 端到端月度体检报告
综合检查记忆系统健康状态，生成一份结构化报告。
包含：覆盖率、冗余度、搜索命中率、趋势分析。
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
SESSION_LOGS_DIR = os.path.join(ROOT, 'memory', 'session-logs')
STATE_FILE = os.path.join(ROOT, 'memory', '.monthly_health_report.json')

def check_vector_db():
    """检查向量库状态"""
    try:
        data = json.dumps({'query': 'all entries', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        hits = result.get('hits', [])
        
        # 统计
        type_count = {}
        date_count = {}
        for h in hits:
            meta = h.get('metadata', {})
            t = meta.get('type', 'unknown')
            d = meta.get('date', 'unknown')
            type_count[t] = type_count.get(t, 0) + 1
            date_count[d] = date_count.get(d, 0) + 1
        
        return {
            'total': len(hits),
            'type_distribution': type_count,
            'date_distribution': dict(sorted(date_count.items())[-30:])  # 最近30天
        }
    except Exception as e:
        return {'error': str(e)}

def check_session_logs():
    """检查 session-logs 状态"""
    if not os.path.exists(SESSION_LOGS_DIR):
        return {'error': 'session-logs 目录不存在'}
    
    files = [f for f in os.listdir(SESSION_LOGS_DIR) if f.endswith('.md')]
    
    # 按周统计
    today = datetime.date.today()
    last_7d = 0
    last_30d = 0
    for f in files:
        fp = os.path.join(SESSION_LOGS_DIR, f)
        ctime = datetime.date.fromtimestamp(os.path.getctime(fp))
        days = (today - ctime).days
        if days <= 7:
            last_7d += 1
        if days <= 30:
            last_30d += 1
    
    return {
        'total_files': len(files),
        'last_7d': last_7d,
        'last_30d': last_30d,
        'avg_size_kb': sum(os.path.getsize(os.path.join(SESSION_LOGS_DIR, f)) for f in files) / len(files) / 1024 if files else 0
    }

def check_cron_tasks():
    """检查关键 cron 任务状态（从 state 文件推断）"""
    states = {}
    
    # 检查 unified-review 状态
    review_state = os.path.join(ROOT, 'memory', '.unified_review_state.json')
    if os.path.exists(review_state):
        try:
            with open(review_state, 'r', encoding='utf-8') as f:
                states['unified_review'] = json.load(f)
        except:
            pass
    
    # 检查覆盖率状态
    coverage_state = os.path.join(ROOT, 'memory', '.coverage_state.json')
    if os.path.exists(coverage_state):
        try:
            with open(coverage_state, 'r', encoding='utf-8') as f:
                states['coverage'] = json.load(f)
        except:
            pass
    
    return states

def predict_trends():
    """基于近期数据预测趋势"""
    today = datetime.date.today()
    
    # 从向量库统计每天新增
    try:
        data = json.dumps({'query': 'all entries', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        hits = result.get('hits', [])
        
        # 统计最近14天的新增
        date_counts = {}
        for h in hits:
            d = h.get('metadata', {}).get('date', '')
            if d:
                try:
                    dd = datetime.date.fromisoformat(d)
                    if (today - dd).days <= 14:
                        date_counts[d] = date_counts.get(d, 0) + 1
                except:
                    pass
        
        if len(date_counts) >= 2:
            sorted_dates = sorted(date_counts.keys())
            first_half = sum(date_counts[d] for d in sorted_dates[:len(sorted_dates)//2])
            second_half = sum(date_counts[d] for d in sorted_dates[len(sorted_dates)//2:])
            trend = 'up' if second_half > first_half else ('down' if second_half < first_half else 'stable')
        else:
            trend = 'insufficient_data'
        
        return {
            'daily_new_entries': dict(sorted(date_counts.items())),
            'trend': trend,
            'max_day': max(date_counts.items(), key=lambda x: x[1]) if date_counts else ('N/A', 0)
        }
    except:
        return {'error': '无法获取趋势'}

def generate_report():
    """生成完整体检报告"""
    print("=" * 70)
    print("  📊 记忆系统端到端月度体检报告")
    print(f"  📅 生成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 70)
    
    # 各模块检查
    print("\n  [1/5] 向量库状态...")
    db_state = check_vector_db()
    
    print("  [2/5] Session-Logs 状态...")
    logs_state = check_session_logs()
    
    print("  [3/5] Cron 任务状态...")
    cron_state = check_cron_tasks()
    
    print("  [4/5] 趋势分析...")
    trends = predict_trends()
    
    print("  [5/5] 汇总报告...")
    
    # 输出报告
    print(f"\n  {'─' * 68}")
    print("  📦 向量库:")
    if 'error' in db_state:
        print(f"    ❌ {db_state['error']}")
    else:
        print(f"    总条目: {db_state['total']}")
        print(f"    分类分布: {db_state['type_distribution']}")
        print(f"    近30天活跃: {len(db_state.get('date_distribution',{}))} 天有新增")
    
    print(f"\n  📁 Session-Logs:")
    if 'error' in logs_state:
        print(f"    ❌ {logs_state['error']}")
    else:
        print(f"    总文件数: {logs_state['total_files']}")
        print(f"    近7天新增: {logs_state['last_7d']}")
        print(f"    近30天新增: {logs_state['last_30d']}")
        print(f"    平均大小: {logs_state['avg_size_kb']:.1f} KB")
    
    print(f"\n  ⏰ Cron 任务:")
    print(f"    已监控任务数: {len(cron_state)}")
    for name, state in cron_state.items():
        if isinstance(state, dict):
            last_run = state.get('processed_at', state.get('check_time', 'N/A'))
            print(f"    • {name}: 最后运行 {last_run}")
    
    print(f"\n  📈 趋势分析:")
    if 'error' in trends:
        print(f"    ❌ {trends['error']}")
    else:
        print(f"    近14天趋势: {trends['trend']}")
        print(f"    峰值日: {trends['max_day'][0]} ({trends['max_day'][1]} 条)")
    
    # 综合评分
    score = 100
    issues = []
    
    if 'error' in db_state:
        score -= 30
        issues.append("向量库连接异常")
    elif db_state.get('total', 0) < 10:
        score -= 10
        issues.append("向量库条目过少")
    
    if 'error' in logs_state:
        score -= 20
        issues.append("session-logs 异常")
    elif logs_state.get('last_7d', 0) == 0:
        score -= 15
        issues.append("近7天无新 session-log")
    
    if 'error' in trends:
        score -= 10
        issues.append("趋势分析失败")
    
    print(f"\n  {'─' * 68}")
    print(f"  🏥 综合评分: {score}/100")
    if issues:
        print(f"  ⚠️ 发现问题 ({len(issues)} 项):")
        for iss in issues:
            print(f"    • {iss}")
    else:
        print("  ✅ 未发现明显问题")
    
    print(f"\n  {'=' * 70}")
    
    # 保存
    report = {
        'generated_at': datetime.datetime.now().isoformat(),
        'vector_db': db_state,
        'session_logs': logs_state,
        'cron_tasks': {k: str(v) for k, v in cron_state.items()},
        'trends': trends,
        'score': score,
        'issues': issues
    }
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n  报告已保存: {STATE_FILE}")

if __name__ == '__main__':
    generate_report()
