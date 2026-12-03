"""心理老师板块 + 放松调节方法库（需求3 + 心理自助）

数据按分类返回：每类包含若干调节方法。用户可选择/自定义。
"""

import time

# ── 假的心理医生/老师数据 ──
PRESET_DOCTORS = [
    {
        'id': 'dr_lin',
        'name': '林静怡',
        'title': '国家二级心理咨询师',
        'avatar': '👩‍⚕️',
        'phone': '400-123-4567',
        'intro': '专注大学生心理健康 10 年，擅长认知行为疗法和正念减压。曾任多所高校心理咨询中心顾问。',
        'specialty': '学业压力 · 人际关系 · 情绪管理',
    },
    {
        'id': 'dr_wang',
        'name': '王安之',
        'title': '注册心理治疗师',
        'avatar': '👨‍⚕️',
        'phone': '400-123-4568',
        'intro': '青少年心理发展专家，长期从事高校心理咨询工作。善于帮助来访者找到内在力量，建立积极应对模式。',
        'specialty': '焦虑抑郁 · 自我认知 · 睡眠问题',
    },
    {
        'id': 'dr_chen',
        'name': '陈晓月',
        'title': '应用心理学博士',
        'avatar': '👩‍🎓',
        'phone': '400-123-4569',
        'intro': '研究方向为积极心理学与韧性培养。相信每个人都有自我成长的潜能，咨询风格温暖、接纳、非评判。',
        'specialty': '低自尊 · 情绪调节 · 成长探索',
    },
]

PRESET_METHODS = {
    '压力大': [
        {'id': 'breathe', 'title': '深呼吸放松', 'emoji': '🌬️', 'description': '闭眼，用鼻子慢慢吸气 4 秒，屏住 4 秒，再用嘴巴缓缓呼气 6 秒。重复 3 次。', 'seconds': 120, 'theory': '深呼吸能激活副交感神经，降低心率和血压，缓解紧张感。'},
        {'id': 'nature', 'title': '拥抱大自然', 'emoji': '🌿', 'description': '走到窗边或户外，找一片绿色，安静地看着它 2 分钟。', 'seconds': 120, 'theory': '自然景观能在 5 分钟内降低皮质醇水平，减轻压力反应。'},
        {'id': 'shoulder', 'title': '肩颈放松', 'emoji': '💆', 'description': '双肩向上耸到最高，保持 3 秒，然后猛地放下。重复 5 次。', 'seconds': 60, 'theory': '压力会导致肩颈肌肉不自觉收紧，主动放松能打断这个循环。'},
    ],
    '心情低落': [
        {'id': 'gratitude', 'title': '写下三件好事', 'emoji': '📝', 'description': '拿出纸笔，写下今天发生的三件好事，无论多小。', 'seconds': 180, 'theory': '积极心理学研究表明，记录积极事件能显著提升情绪，效果持续数周。'},
        {'id': 'music', 'title': '听一首喜欢的歌', 'emoji': '🎵', 'description': '选一首让你感到温暖或振奋的歌，闭上眼睛完整听完。', 'seconds': 240, 'theory': '音乐能促进多巴胺分泌，是快速改善情绪的有效方式。'},
        {'id': 'move', 'title': '站起来走一走', 'emoji': '🚶', 'description': '离开座位，走一小段路。可以走到走廊尽头再回来。', 'seconds': 180, 'theory': '轻度运动能提升内啡肽水平，打破低落情绪的沉浸状态。'},
    ],
    '疲惫': [
        {'id': 'rest_eyes', 'title': '闭眼休息片刻', 'emoji': '😌', 'description': '放下手机和屏幕，闭上眼睛休息 3 分钟。什么也不想。', 'seconds': 180, 'theory': '大脑在安静休息时进入默认模式网络，有助于恢复认知资源。'},
        {'id': 'stretch', 'title': '全身拉伸', 'emoji': '🧘', 'description': '站起来，双手向上伸直，然后慢慢向前弯腰，放松脖子和背部。', 'seconds': 90, 'theory': '拉伸能促进血液循环，缓解久坐带来的身体僵硬和困倦感。'},
        {'id': 'cold_water', 'title': '用冷水洗把脸', 'emoji': '💧', 'description': '走到洗手间，用冷水轻拍面部和手腕内侧。', 'seconds': 60, 'theory': '冷水刺激迷走神经，能快速提升警觉度，对午后困倦尤其有效。'},
    ],
    '焦虑不安': [
        {'id': 'five_senses', 'title': '五感锚定', 'emoji': '🖐️', 'description': '找到 5 样看到的东西、4 样摸到的东西、3 样听到的声音、2 样闻到的气味、1 样尝到的味道。', 'seconds': 180, 'theory': '五感锚定（5-4-3-2-1 技巧）是认知行为疗法中常用的接地技术，能把注意力拉回当下一刻，打破焦虑的循环思维。'},
        {'id': 'safe_place', 'title': '想象安全之地', 'emoji': '🏖️', 'description': '闭上眼睛，想象一个让你感到安全、平静的地方。注意那里的光线、声音和气味。', 'seconds': 120, 'theory': '引导想象能激活大脑中与真实体验相同的区域，帮助身心进入放松状态。'},
        {'id': 'hum', 'title': '哼一段熟悉的旋律', 'emoji': '🎶', 'description': '轻轻哼唱一段你熟悉的旋律，感受胸腔的震动。', 'seconds': 60, 'theory': '哼唱能调节呼吸节奏，并通过迷走神经的振动刺激产生镇静效果。'},
    ],
    '睡不着': [
        {'id': 'body_scan', 'title': '身体扫描', 'emoji': '🛌', 'description': '躺下，从脚趾开始，逐步注意身体每个部位的感觉，慢慢向上到头顶。不评判，只观察。', 'seconds': 300, 'theory': '身体扫描冥想能降低交感神经活跃度，帮助进入睡眠状态。'},
        {'id': 'legs_up', 'title': '腿靠墙放松', 'emoji': '🦵', 'description': '躺下，把双腿竖起来靠在墙上，保持 5 分钟。', 'seconds': 300, 'theory': '这个瑜伽姿势能促进下肢血液回流，激活副交感神经，有助于入眠。'},
    ],
}

CATEGORY_ORDER = ['压力大', '心情低落', '疲惫', '焦虑不安', '睡不着']

CATEGORY_EMOJI = {
    '压力大': '😤',
    '心情低落': '🌧️',
    '疲惫': '😴',
    '焦虑不安': '😰',
    '睡不着': '🌙',
}


def init(db):
    """创建自定义方法表。预设数据在 Python 内存中，不写入 DB。"""
    db.executescript('''
    CREATE TABLE IF NOT EXISTS custom_methods(
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL,
        category TEXT NOT NULL DEFAULT '其他',
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        seconds INTEGER NOT NULL DEFAULT 120,
        at INTEGER NOT NULL,
        used_count INTEGER NOT NULL DEFAULT 0
    );
    ''')


def get_presets():
    """返回预设方法库（按分类排序）。"""
    categories = []
    for cat in CATEGORY_ORDER:
        categories.append({
            'category': cat,
            'emoji': CATEGORY_EMOJI.get(cat, '💡'),
            'methods': PRESET_METHODS.get(cat, []),
        })
    return categories


def get_custom_methods(db, user_id):
    """返回用户自定义的方法列表。"""
    rows = db.execute(
        'SELECT id, category, title, description, seconds, at, used_count '
        'FROM custom_methods WHERE user_id=? ORDER BY id DESC',
        (user_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def handle(db, user, method, path, data):
    if not path.startswith('/api/wellness/'):
        return NotImplemented
    if user is None or user['role'] != 'student':
        raise PermissionError('仅学生本人可访问')
    uid = user['id']
    op = path.removeprefix('/api/wellness/')

    if method == 'GET' and op == 'presets':
        return get_presets()

    if method == 'GET' and op == 'doctors':
        return PRESET_DOCTORS

    if method == 'GET' and op == 'custom':
        return get_custom_methods(db, uid)

    if method == 'POST' and op == 'custom':
        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        category = data.get('category', '其他').strip()
        seconds = int(data.get('seconds', 120))
        if not title or not description:
            raise ValueError('请填写名称和说明')
        if len(title) > 60:
            raise ValueError('名称最多 60 字')
        if len(description) > 200:
            raise ValueError('说明最多 200 字')
        if seconds < 30 or seconds > 900:
            raise ValueError('时长应在 30 秒到 15 分钟之间')
        now = int(time.time())
        db.execute(
            'INSERT INTO custom_methods(user_id, category, title, description, seconds, at) '
            'VALUES(?,?,?,?,?,?)',
            (uid, category, title, description, seconds, now)
        )
        db.commit()
        return {'ok': True}

    if method == 'POST' and op == 'use':
        # 记录使用了某个方法（预设或自定义）
        method_id = data.get('id', '').strip()
        category = data.get('category', '').strip()
        # 目前仅做埋点：后续可扩展统计
        return {'ok': True}

    if method == 'POST' and op == 'delete':
        method_id = int(data.get('id', 0))
        db.execute('DELETE FROM custom_methods WHERE id=? AND user_id=?', (method_id, uid))
        db.commit()
        return {'ok': True}

    return NotImplemented