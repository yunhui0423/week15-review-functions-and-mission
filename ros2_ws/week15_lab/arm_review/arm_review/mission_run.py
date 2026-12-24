# =================================================================
#  第十五週 現場實作作業：你的桌面、你的目標、你的干擾（都由學號決定）
#  第一段：六個函式自動檢查，沒有 6/6 就不動手臂      第二段：整合任務
#  參數：id 學號（一定要給）   world offline／moveit   show true＝只看題目
#        policy_model（沒給：week14_lab/data/policy.npz，再沒有就用參考模型）   model true
#  ros2 run arm_review mission_run --ros-args -p id:=612345678 -p show:=true
#  ros2 run arm_review mission_run --ros-args -p id:=612345678
#  ros2 run arm_review mission_run --ros-args -p id:=612345678 -p world:=moveit
#  moveit 模式的桌面是固定的（終端 2 決定），目標與干擾仍然由學號決定
# =================================================================
import json
import os
import time

from arm_embodied import cli
from arm_embodied import layout as lo
from arm_embodied import policy as po
from arm_embodied import policy_run as pr
from arm_embodied import skill_run as sr
from arm_embodied import world as wd
from arm_review import mission as ms
from arm_review import personal
from arm_review import review_check as rk


def load_net(P):
    if not P.flag('model', True):
        return None
    given = os.path.expanduser(P('policy_model', ''))
    own = os.path.join(cli.WEEK14, 'policy.npz')
    if given and not os.path.exists(given):
        raise RuntimeError('找不到 policy_model：%s' % given)
    path = given or (own if os.path.exists(own) else pr.reference_model())
    print('動作模型：%s' % ('自己訓練的 ' + os.path.basename(path) if path != pr.reference_model() else '第十四週的參考模型'))
    return po.Policy.load(path)


def make_world(P, m):
    if P.choice('world', 'offline', cli.WORLDS) == 'offline':
        return wd.OfflineWorld(seed=m['seed'], scene=lo.make_scene(personal.blocks(m)))
    w = cli.make_world(P)
    w.reset()
    return w


def score(funcs, skills, ok, retried):
    """自動分 70：函式 30、定位 10、靠近 10、任務 20；另外 30 分老師現場看"""
    mm = skills.locate_mm
    return {'函式': 5 * sum(funcs.values()),
            '定位': 10 if mm and max(mm) < ms.LOCATE_TOL else 0,
            '靠近': 10 if skills.approach and all(c not in ('halted', 'motion_failed') for c in skills.approach) else 0,
            '任務': 20 if ok and retried else 0}


def save(P, sid, m, points, **more):
    world = P('world', 'offline')
    path = personal.path(P, 'result_%s_%s.json' % (sid, world))
    row = dict(id=sid, time=time.strftime('%Y-%m-%d %H:%M:%S'), world=world, goals=m['goals'], disturb=m['disturb'],
               **more, points=points, total=sum(points.values()))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(cli.clean(row), f, ensure_ascii=False, indent=1)
    print('  結果：%s' % path)


def run(P):
    sid = personal.read_id(P)
    if not sid:
        raise ValueError('要給學號：-p id:=612345678')
    m = personal.mission(sid)
    print('學號 %s 的任務：「%s」' % (sid, personal.sentence(m['goals'])))
    print('干擾：%s' % {'slip': '第一次夾取會滑掉', 'nudge': '看完以後方塊被推開'}[m['disturb']])
    if P.flag('show', False):
        return 0
    print('【第一段】六個函式')
    funcs = rk.check('all', m['seed'])
    if not all(funcs.values()):
        print('  %d/6 通過：寫完再跑任務（手臂沒有動）' % sum(funcs.values()))
        save(P, sid, m, done=False, why='functions', functions=funcs, points={'函式': 5 * sum(funcs.values())})
        return 1
    print('  6/6 通過')
    net, world = load_net(P), make_world(P, m)
    s = ms.ReviewSkills(world, cli.make_client(P), net)
    sr.set_disturb(world, s, m['disturb'], m['goals'][0][0])
    codes = []

    def log(**k):
        codes.append(k['code'])
        cli.log_json(personal.path(P, 'mission_log.jsonl'), id=sid, world=world.name, **k)

    print('【第二段】整合任務（%s）' % world.name)
    t0 = time.time()
    ok, why, n = ms.Mission(s, log=log).run(m['goals'])
    points = score(funcs, s, ok, any(c != 'ok' for c in codes))
    print('%s：%s，用了 %d 步、%.0f 秒' % ('完成' if ok else '沒有完成', why, n, time.time() - t0))
    if s.locate_mm:
        print('  你的定位：%d 次，和參考最多差 %.1f mm' % (len(s.locate_mm), max(s.locate_mm)))
    print('  自動分：%s ＝ %d／70（另外 30 分現場驗收）' % ('＋'.join('%s %d' % kv for kv in points.items()), sum(points.values())))
    save(P, sid, m, done=ok, why=why, steps=n, functions=funcs, codes=codes, approach=s.approach,
         locate_mm=s.locate_mm, points=points)
    return 0 if ok else 1


def main():
    cli.run_main(run)


if __name__ == '__main__':
    main()
