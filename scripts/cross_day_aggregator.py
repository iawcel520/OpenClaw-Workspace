# -*- coding: utf-8 -*-
"""
B1: 跨日记忆聚合 — 数据收集脚本
扫描最近7天向量库条目，找出相似主题，生成聚合prompt。
cron agentTurn（agnes）读取prompt并输出聚合后的记忆。

用法：
  python cross_day_aggregator.py              # 扫描最近7天
  python cross_day_aggregator.py --days 14    # 扫描最近14天
  python cross_day_aggregator.py --dry-run    # 只输出数据，不生成prompt
"""
import sys, io, os, json, urllib.request, datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_DB = 'http://127.0.0.1:8989'
PROMPT_FILE = os.path.join(ROOT, 'memory', '.b1_prompt.txt')

def collect_recent_entries(days=7):
    """收集最近N天的向量库条目"""
    today = datetime.date.today()
    start_date = today - datetime.timedelta(days=days)
    
    try:
        data = json.dumps({'query': 'all memories complete list', 'n_results': 200}).encode()
        req = urllib.request.Request(f'{VECTOR_DB}/v1/memory/search', data=data, headers={'Content-Type': 'application/json'})
        resp = urllib.request.urlopen(req, timeout=10)
        result = json.loads(resp.read())
        hits = result.get('hits', [])
    except Exception as e:
        print(f"搜索失败: {e}")
        return []
    
    entries = []
    for hit in hits:
        meta = hit.get('metadata', {})
        date_str = meta.get('date', '')
        if not date_str:
            continue
        try:
            d = datetime.date.fromisoformat(date_str)
            if start_date <= d <= today:
                entries.append({
                    'id': hit['id'][:12],
                    'text': hit.get('text', ''),
                    'type': meta.get('type', ''),
                    'subtype': meta.get('subtype', ''),
                    'date': date_str,
                    'source': meta.get('source', '')
                })
        except:
            pass
    
    return sorted(entries, key=lambda x: x['date'])

def group_by_theme(entries):
    """
    简单主题分组：基于文本重合关键词。
    更高级的分组留给 agnes agentTurn 做语义理解。
    """
    from collections import defaultdict
    import re
    
    # 简单的关键词提取（去掉停用词）
    stopwords = {'的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这', '他', '她', '它', '吗', '什么', '那', '被', '从', '把', '让', '能', '可以', '用', '做', '对', '为', '以', '及', '与', '或', '但', '而', '又', '给', '还', '个', '等', '已', '未', '曾', '刚', '快', '再', '更', '最', '此', '那', '其', '这个', '那个', '这些', '那些', '一些', '其他', '如果', '因为', '所以', '虽然', '但是', '然后', '已经', '正在', '之后', '之前', '之间', '以上', '以下', '以内', '以外', '方面', '问题', '工作', '使用', '需要', '通过', '进行', '开始', '完成', '实现', '创建', '更新', '修改', '删除', '添加', '设置', '检查', '分析', '测试', '处理', '运行', '执行', '生成', '输出', '输入', '返回', '获取', '查找', '搜索', '显示', '打印', '写入', '读取', '保存', '加载', '导入', '导出', '转换', '计算', '判断', '比较', '排序', '过滤', '合并', '拆分', '复制', '移动', '重命名', '压缩', '解压', '上传', '下载', '安装', '卸载', '配置', '连接', '断开', '打开', '关闭', '启动', '停止', '重启', '暂停', '恢复', '继续', '取消', '确认', '提交', '审批', '发布', '部署', '监控', '报警', '通知', '记录', '跟踪', '管理', '维护', '优化', '升级', '扩展', '缩减', '增加', '减少', '调整', '修复', '解决', '避免', '防止', '确保', '保证', '支持', '包含', '涉及', '覆盖', '适合', '符合', '满足', '达到', '超过', '低于', '高于', '等于', '不等于', '属于', '不属于', '获得', '失去', '提供', '接受', '拒绝', '同意', '反对', '允许', '禁止', '限制', '控制', '操作', '利用', '应用', '采用', '选择', '决定', '建议', '要求', '希望', '期望', '目标', '目的', '原因', '结果', '影响', '作用', '意义', '价值', '效果', '效率', '质量', '数量', '大小', '高低', '快慢', '多少', '远近', '长短', '宽窄', '厚薄', '轻重', '强弱', '明暗', '冷热', '软硬', '干湿', '清浊', '香臭', '甜苦', '酸辣', '咸淡', '油腻', '干稀', '粗细', '大小', '方圆', '直弯', '平陡', '深浅', '浓淡', '疏密', '松紧', '忙闲', '好坏', '优劣', '成败', '输赢', '胜败', '真假', '对错', '是非', '黑白', '善恶', '美丑', '好坏', '大小', '高低', '多少', '长短', '宽窄', '厚薄', '轻重', '强弱', '明暗', '冷热', '软硬', '干湿'}
    
    groups = defaultdict(list)
    for entry in entries:
        text = entry['text']
        # 提取有意义的关键词（2字以上）
        words = [w for w in re.findall(r'[\u4e00-\u9fa5]{2,}', text) if w not in stopwords]
        # 取前3个关键词作为分组依据
        key = '_'.join(sorted(set(words))[:3]) if words else 'misc'
        groups[key].append(entry)
    
    return groups

def generate_prompt(entries, groups):
    """生成聚合 prompt"""
    prompt_lines = [
        "# B1: 跨日记忆聚合任务",
        "",
        f"共扫描到 {len(entries)} 条近期记忆，初步分为 {len(groups)} 个主题组。",
        "",
        "请按以下步骤执行：",
        "",
        "## 任务",
        "1. 分析每个主题组内的记忆，判断是否描述的是同一件事/同一项目/同一问题",
        "2. 如果是，聚合成一条「长期模式」记忆（用一句话概括核心 + 关键细节）",
        "3. 如果只是表面相关但本质不同，保持独立",
        "4. 输出聚合后的记忆列表",
        "",
        "## 输出格式（严格遵循）",
        "```",
        "AGGREGATED: ",
        "1. [聚合记忆文本] (来源: 日期1, 日期2, 日期3)",
        "2. [聚合记忆文本] (来源: 日期4, 日期5)",
        "...",
        "",
        "KEPT_INDEPENDENT: ",
        "1. [记忆ID] [简短原因]",
        "...",
        "```",
        "",
        "## 近期记忆数据",
    ]
    
    # 把各主题组按大小降序排列
    sorted_groups = sorted(groups.items(), key=lambda x: -len(x[1]))
    has_multi_groups = False
    for key, group_entries in sorted_groups:
        if len(group_entries) >= 2:
            has_multi_groups = True
            prompt_lines.append(f"\n### 主题组 '{key}' ({len(group_entries)} 条):")
            for e in group_entries:
                prompt_lines.append(f"  [{e['id']}] {e['date']} {e['type']}/{e['subtype']}: {e['text'][:100]}")
    
    if not has_multi_groups:
        prompt_lines.append("\n*无多条目主题组*")
    
    # 附上所有单条记忆
    if groups:
        prompt_lines.append("\n### 单条记忆（未进入分组）:")
        single_entries = [e for group in groups.values() for e in group if len(group) < 2]
        if single_entries:
            for e in single_entries:
                prompt_lines.append(f"  [{e['id']}] {e['date']} {e['type']}/{e['subtype']}: {e['text'][:100]}")
        else:
            prompt_lines.append("*无*")
    
    return '\n'.join(prompt_lines)

def main():
    days = 7
    dry_run = False
    
    if '--days' in sys.argv:
        idx = sys.argv.index('--days')
        if idx + 1 < len(sys.argv):
            days = int(sys.argv[idx + 1])
    if '--dry-run' in sys.argv:
        dry_run = True
    
    print(f"扫描最近 {days} 天的记忆...")
    
    entries = collect_recent_entries(days)
    print(f"找到 {len(entries)} 条记忆")
    
    if not entries:
        print("无数据，跳过")
        return
    
    groups = group_by_theme(entries)
    print(f"初步分组: {len(groups)} 组")
    for key, items in sorted(groups.items(), key=lambda x: -len(x[1])):
        print(f"  {key}: {len(items)} 条")
    
    if dry_run:
        print("\n[干跑模式] 不生成 prompt 文件")
        return
    
    prompt = generate_prompt(entries, groups)
    
    with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
        f.write(prompt)
    
    print(f"\nPrompt 已保存: {PROMPT_FILE}")
    print(f"Prompt 长度: {len(prompt)} 字符")
    print(f"\n前 200 字符预览:")
    print(prompt[:200])

if __name__ == '__main__':
    main()
