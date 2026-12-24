# =================================================================
#  第十五週 學號 → 自己的題目：桌面、兩個目標、干擾
#  同一個學號每次都一樣（可以重做、老師可以重現）；不同學號不一樣
# =================================================================
import hashlib
import os
import re
import sys

import numpy as np

from arm_embodied import layout as lo

WEEK15 = os.path.expanduser('~/ros2_ws/week15_lab/data')


def read_id(P):
    P('id', '')                                            # 登記：這個參數有用到
    raw = [a.split(':=', 1)[1] for a in sys.argv[1:] if a.startswith('id:=')]
    sid = raw[-1].strip().strip('"\'') if raw else ''        # 直接讀原文：0 開頭的學號不會被當成數字
    if sid and not re.fullmatch(r'[0-9A-Za-z]{3,12}', sid):
        raise ValueError('id 要是 3～12 個英數字，收到 %r' % sid)
    return sid


def path(P, name):
    """結果放在 week15_lab/data（data_dir 可以改）"""
    d = os.path.expanduser(P('data_dir', WEEK15))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def seed_of(sid):
    return int(hashlib.sha256((sid or 'demo').encode()).hexdigest()[:8], 16)


def mission(sid):
    """→ dict(seed, goals, disturb)"""
    seed = seed_of(sid)
    rng = np.random.default_rng([seed, 99])
    a, b = [str(c) for c in rng.permutation(lo.COLORS)[:2]]
    return dict(seed=seed, goals=[(a, 'fixture'), (b, 'tray')], disturb=('slip', 'nudge')[int(rng.integers(2))])


NUDGE = (0.05, 0.06)                     # 和第十四週 skill_run.set_disturb 相同


def blocks(m):
    """桌面：四個方塊隨機擺。推開以後也不能貼到別的方塊、跑到治具上，不然題目會不公平"""
    rng = np.random.default_rng([m['seed'], 7])
    first = m['goals'][0][0]
    while True:
        b = lo.random_blocks(rng, gap=0.115)
        xy = {x.name: np.array(x.center[:2]) for x in b}
        if m['disturb'] == 'nudge':
            new = xy.pop(first) + NUDGE
            others = [*xy.values(), np.array(lo.TRAY_XY)]
            if min(np.linalg.norm(new - o) for o in others) < 0.115 or new[0] > 0.64 or new[1] > 0.03:
                continue
        return b


def sentence(goals):
    return '把%s方塊放進%s，%s方塊放到%s' % tuple(lo.ZH[v] for g in goals for v in g)
