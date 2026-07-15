# -*- coding: utf-8 -*-
"""
B3: Session-Logs 增量标记
记录哪些 session-log 文件已被统一复盘扫描过。
下次复盘时只扫描新文件，避免重复处理。

用法：
  python session_log_marker.py --list          # 列出所有文件及其标记状态
  python session_log_marker.py --mark          # 标记所有未标记的文件为已扫描
  python session_log_marker.py --mark FILE     # 标记特定文件
  python session_log_marker.py --unmark FILE   # 取消标记
  python session_log_marker.py --pending       # 列出待扫描的文件
"""
import sys, io, os, json, hashlib, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION_LOGS_DIR = os.path.join(ROOT, 'memory', 'session-logs')
STATE_FILE = os.path.join(ROOT, 'memory', '.session_logs_reviewed.json')

def load_state():
    """加载标记状态"""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {'files': {}, 'last_run': ''}

def save_state(state):
    """保存标记状态"""
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def compute_fingerprint(filepath):
    """计算文件指纹（mtime + size）"""
    stat = os.stat(filepath)
    return f"{stat.st_mtime:.6f}:{stat.st_size}"

def get_all_log_files():
    """获取所有 session-log 文件"""
    files = []
    for f in os.listdir(SESSION_LOGS_DIR):
        if f.endswith('.md'):
            fp = os.path.join(SESSION_LOGS_DIR, f)
            files.append({
                'name': f,
                'path': fp,
                'mtime': os.path.getmtime(fp),
                'size': os.path.getsize(fp),
                'date': datetime.date.fromtimestamp(os.path.getctime(fp)).isoformat()
            })
    return sorted(files, key=lambda x: x['mtime'], reverse=True)

def list_files():
    """列出所有文件及状态"""
    state = load_state()
    files = get_all_log_files()
    
    print(f"共 {len(files)} 个 session-log 文件")
    print(f"已标记: {sum(1 for f in files if f['name'] in state['files'])}")
    print(f"待扫描: {sum(1 for f in files if f['name'] not in state['files'])}")
    print()
    
    for f in files:
        marked = '✅' if f['name'] in state['files'] else '⬜'
        print(f"  {marked} {f['name'][:40]:<40} {f['date']}  {f['size']/1024:.1f}KB")

def mark_all():
    """标记所有文件为已扫描"""
    state = load_state()
    files = get_all_log_files()
    
    count = 0
    for f in files:
        if f['name'] not in state['files']:
            state['files'][f['name']] = {
                'marked_at': datetime.datetime.now().isoformat(),
                'mtime': f['mtime'],
                'size': f['size'],
                'date': f['date']
            }
            count += 1
    
    state['last_run'] = datetime.datetime.now().isoformat()
    save_state(state)
    
    print(f"已标记 {count} 个文件为已扫描")
    print(f"标记文件总数: {len(state['files'])}")

def mark_file(filename):
    """标记特定文件"""
    state = load_state()
    fp = os.path.join(SESSION_LOGS_DIR, filename)
    
    if not os.path.exists(fp):
        print(f"文件不存在: {filename}")
        return
    
    stat = os.stat(fp)
    state['files'][filename] = {
        'marked_at': datetime.datetime.now().isoformat(),
        'mtime': stat.st_mtime,
        'size': stat.st_size,
        'date': datetime.date.fromtimestamp(os.path.getctime(fp)).isoformat()
    }
    
    state['last_run'] = datetime.datetime.now().isoformat()
    save_state(state)
    print(f"已标记: {filename}")

def unmark_file(filename):
    """取消标记"""
    state = load_state()
    if filename in state['files']:
        del state['files'][filename]
        state['last_run'] = datetime.datetime.now().isoformat()
        save_state(state)
        print(f"已取消标记: {filename}")
    else:
        print(f"文件未标记: {filename}")

def pending_files():
    """列出待扫描的文件"""
    state = load_state()
    files = get_all_log_files()
    
    pending = [f for f in files if f['name'] not in state['files']]
    
    if not pending:
        print("✅ 没有待扫描的文件")
        return
    
    print(f"待扫描文件 ({len(pending)} 个):")
    for f in pending:
        print(f"  ⬜ {f['name'][:40]:<40} {f['date']}  {f['size']/1024:.1f}KB")

def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python session_log_marker.py --list          # 列出所有文件")
        print("  python session_log_marker.py --mark          # 标记全部")
        print("  python session_log_marker.py --mark FILE     # 标记特定文件")
        print("  python session_log_marker.py --unmark FILE   # 取消标记")
        print("  python session_log_marker.py --pending       # 列出待扫描")
        sys.exit(1)
    
    arg = sys.argv[1]
    
    if arg == '--list':
        list_files()
    elif arg == '--mark':
        if len(sys.argv) > 2:
            mark_file(sys.argv[2])
        else:
            mark_all()
    elif arg == '--unmark':
        if len(sys.argv) < 3:
            print("请指定文件名")
            sys.exit(1)
        unmark_file(sys.argv[2])
    elif arg == '--pending':
        pending_files()
    else:
        print(f"未知参数: {arg}")
        sys.exit(1)

if __name__ == '__main__':
    main()
