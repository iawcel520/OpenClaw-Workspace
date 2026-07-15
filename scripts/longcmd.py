# -*- coding: utf-8 -*-
"""
长耗时命令标准执行模板。
来源：Claude Code 的 nohup + exit 文件 + poll 模式。
用法：修改 command 内容后直接执行此脚本。

退出码规范：
  0  成功
  1  通用错误
  2  配置/权限错误
  3-9 保留
  124 timeout 超时
"""
import sys, io, os, time, subprocess, tempfile

# UTF-8 stdout（必须，防止中文乱码）
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ═══════════════════════════════════════
# 配置区 — 改了这儿就能复用
# ═══════════════════════════════════════
COMMAND = (
    'echo "starting"; '
    'sleep 5; '
    'echo $?'
)

# Windows-compatible shell detection
SHELL = 'cmd' if os.name == 'nt' else 'bash'
POLL_INTERVAL = 2          # 轮询间隔（秒）
TIMEOUT = 60               # 超时秒数
WORK_DIR = None            # 工作目录，None = 当前
OUTPUT_FILE = None         # None = 自动建临时文件
# ═══════════════════════════════════════

def main():
    # 准备输出文件
    if OUTPUT_FILE:
        out_path = OUTPUT_FILE
    else:
        fd, out_path = tempfile.mkstemp(suffix='.log', prefix='longcmd_')
        os.close(fd)

    print(f"[1/4] 输出文件: {out_path}")

    # 构造退出码文件和启动命令
    exit_file = out_path + '.exit'
    if os.name == 'nt':
        wrapped = f'cmd /c "{COMMAND} & echo %ERRORLEVEL% > {exit_file}"'
    else:
        wrapped = f"bash -c '{{COMMAND}}; echo $? > {exit_file}"

    # 启动进程（后台）
    try:
        proc = subprocess.Popen(
            wrapped,
            shell=True,
            cwd=WORK_DIR,
            stdout=open(out_path, 'w'),
            stderr=subprocess.STDOUT,
            start_new_session=True,   # 脱离终端，nohup 效果
        )
    except OSError as e:
        print(f"[ERROR] 启动失败 (exit 1): {e}")
        sys.exit(1)

    print(f"[2/4] 进程已启动 PID={proc.pid}")
    print(f"[3/4] 轮询中（间隔 {POLL_INTERVAL}s，超时 {TIMEOUT}s）...")

    # 轮询等待
    start = time.time()
    while time.time() - start < TIMEOUT:
        if os.path.exists(exit_file):
            break
        tail = _tail(out_path, 5)
        if tail:
            print(f"  ... {tail[-1]}", end='', flush=True)
        time.sleep(POLL_INTERVAL)
    else:
        print(f"\n[TIMEOUT] 超过 {TIMEOUT}s 未结束，杀进程")
        proc.kill()
        sys.exit(124)

    # 确保进程已退
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()

    # 读取退出码
    with open(exit_file) as f:
        code = int(f.read().strip())

    print(f"\n[4/4] 退出码: {code}")

    # 输出尾部日志
    tail = _tail(out_path, 30)
    if tail:
        print("─── 日志尾部 ───")
        for line in tail:
            print(f"  {line}")

    # 清理退出码文件
    os.remove(exit_file)
    sys.exit(code)


def _tail(path, n):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    return [l.rstrip() for l in lines[-n:]]


if __name__ == '__main__':
    main()
