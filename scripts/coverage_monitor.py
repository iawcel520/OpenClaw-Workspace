# -*- coding: utf-8 -*-
"""
A1: Session-Logs 覆盖率监控
检查今日是否有活跃会话但没有生成 session-log，有则告警。
同时检查向量库当日新增条目数是否为 0（可能复盘未执行）。
"""
import sys, io, os, json, urllib.request, datetime, glob

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION_LOGS_DIR = os.path.join(ROOT, 'memory', 'session-logs')
VECTOR_DB = 'http://127.0.0.1:8989'
STATE_FILE = os.path.join(ROOT, 'memory', '.coverage_state.json')

def check_session_logs_coverage():
    """检查今日 session-log 文件数量是否合理"""
    today = datetime.date.today().isoformat()
    # 检查今天创建的文件
    today_logs = []
    for f in os.listdir(SESSION_LOGS_DIR):
        fp = os.path.join(SESSION_LOGS_DIR, f)
        if os.path.isfile(fp):
            ctime = datetime.date.fromtimestamp(os.path.getctime(fp)).isoformat()
            if ctime == today:
                today_logs.append(f)
    
    return {
        'today': today,
        'today_logs_count': len(today_logs),
        'total_logs': len([f for f in os.listdir(SESSION_LOGS_DIR) if f.endswith('.md')]),
        'today_files': today_logs
    }

def check_vector_db_today():
    """检查向量库今日新增条目数"""
    try:
        today = datetime.date.today().isoformat()
        data = json.dumps({'query': 'all entries', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        
        today_count = 0
        for hit in result.get('hits', []):
            meta = hit.get('metadata', {})
            if meta.get('date') == today:
                today_count += 1
        
        return {'date': today, 'today_new_entries': today_count, 'total': result.get('total', 0)}
    except Exception as e:
        return {'error': str(e)}

def main():
    print("=" * 60)
    print("A1: Session-Logs 覆盖率监控")
    print("=" * 60)
    
    log_info = check_session_logs_coverage()
    print(f"\nSession-Logs:")
    print(f"  今日: {log_info['today_logs_count']} 个新文件")
    print(f"  总计: {log_info['total_logs']} 个文件")
    
    db_info = check_vector_db_today()
    print(f"\n向量库:")
    if 'error' in db_info:
        print(f"  检查失败: {db_info['error']}")
    else:
        print(f"  今日新增: {db_info['today_new_entries']} 条")
        print(f"  总计: {db_info['total']} 条")
    
    # 简单告警
    alerts = []
    if log_info['today_logs_count'] == 0:
        alerts.append("⚠️ 今日无 session-log 新文件（可能会话未启动或插件未写入）")
    if 'error' not in db_info and db_info['today_new_entries'] == 0:
        alerts.append("⚠️ 今日向量库无新增条目（可能统一复盘未执行）")
    
    if alerts:
        print(f"\n🔔 告警:")
        for a in alerts:
            print(f"  {a}")
    else:
        print(f"\n✅ 覆盖率正常")
    
    # 保存状态
    state = {
        'check_time': datetime.datetime.now().isoformat(),
        'session_logs': log_info,
        'vector_db': db_info,
        'alerts': alerts
    }
    # 确保目录存在
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    print(f"\n状态已保存: {STATE_FILE}")

if __name__ == '__main__':
    main()
