# =================================================================
#  第十五週 自動檢查：六個函式各考幾題，錯了告訴你可能錯在哪、回去看第幾週
#  參數：part 1～6（一次一個函式）／A（①②③）／B（④⑤）／C（⑥）／all    id 學號（題目的數字跟著學號變）
#  ros2 run arm_review review_check --ros-args -p part:=1
#  ros2 run arm_review review_check --ros-args -p part:=A -p id:=612345678
#  結束碼：0＝這一段全部通過
# =================================================================
import numpy as np

from arm_embodied import cli
from arm_embodied import layout as lo
from arm_embodied import skills as sk
from arm_frames import handeye as he
from arm_review import personal
from arm_review.load import explain_runtime, st

PARTS = {'1': (1,), '2': (2,), '3': (3,), '4': (4,), '5': (5,), '6': (6,),
         'A': (1, 2, 3), 'B': (4, 5), 'C': (6,), 'all': (1, 2, 3, 4, 5, 6)}
NAMES = {1: 'box_to_pixel', 2: 'pixel_to_cam', 3: 'cam_to_base',
         4: 'check_action', 5: 'next_skill', 6: 'after_failure'}
WEEK = {1: '第十三週', 2: '第九週', 3: '第十二週', 4: '第十四週', 5: '第十四週', 6: '第十四週'}
MARK = '①②③④⑤⑥'
# 沒過的時候印出來：公式（或規則）、講義頁碼（投影片右下角的數字）、可以參考的程式
REF = {1: ('u ＝ x × 寬 ÷ 1000，v ＝ y × 高 ÷ 1000', '第十三週第 43、46 頁', 'arm_vlm/grounding.py：from_relative()'),
       2: ('X ＝ (u − cx)·Z ÷ fx，Y ＝ (v − cy)·Z ÷ fy', '第九週第 26、28 頁', 'arm_vision/camera_model.py：deproject()'),
       3: ('p_base ＝ T_base_hand · T_hand_cam · p_cam', '第十二週第 80 頁', 'arm_frames/frames_math.py：transform_points()'),
       4: ('步長 ≤ 0.04；路徑點 ＝ hand ＋ 位移一路加上去', '第十四週第 97 頁', 'arm_embodied/action_guard.py：check_numbers()、waypoints()、check_box()'),
       5: ('手上有東西 → 放；沒有 → 夾下一個；都完成 → done', '第十四週第 41 頁', 'arm_embodied/agent.py：rule_plan()'),
       6: ('四種不確定，或連續 3 次 → stop；其他 → retry', '第十四週第 32、46 頁', 'arm_embodied/skills.py：FATAL')}


def near(a, b, tol=1e-6):
    try:
        a = np.asarray(a, dtype=float)
    except (TypeError, ValueError):
        return False
    b = np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.isfinite(a).all()) and bool(np.abs(a - b).max() < tol)


def guess(out, wrong):
    """常見錯法：答案剛好等於某一種 → 直接說是哪一種"""
    for value, hint in wrong:
        if near(out, value, 1e-6):
            return hint
    return ''


# ---- 每一題：(題目, 函式要回傳的, 收到的, 提示)
def q1(rng):
    for w, h in ((640, 480), (320, 240)):
        x1, y1 = rng.integers(50, 500, 2)
        b = [int(x1), int(y1), int(x1 + rng.integers(60, 200)), int(y1 + rng.integers(60, 200))]
        want = (b[0] * w / 1000, b[1] * h / 1000, b[2] * w / 1000, b[3] * h / 1000)
        out = st.box_to_pixel(list(b), w, h)
        yield '%s，%d×%d' % (b, w, h), want, out, near(out, want), guess(out, [
            (b, '沒有換算：Qwen3-VL 是 0～1000，不是像素'),
            ((b[0] * h / 1000, b[1] * w / 1000, b[2] * h / 1000, b[3] * w / 1000), 'x 要乘寬、y 要乘高')])


def q2(rng):
    K = np.array([[554.26, 0, 320.0], [0, 554.26, 240.0], [0, 0, 1.0]])
    K2 = np.array([[300.0, 0, 160.0], [0, 280.0, 120.0], [0, 0, 1.0]])
    for K in (K, K2):
        u, v = float(rng.integers(20, 300)), float(rng.integers(20, 220))
        Z = round(float(rng.uniform(0.4, 0.9)), 3)
        fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        want = [(u - cx) * Z / fx, (v - cy) * Z / fy, Z]
        out = st.pixel_to_cam(u, v, Z, K.copy())
        yield '(%.0f, %.0f)、Z ＝ %.3f' % (u, v, Z), want, out, near(out, want), guess(out, [
            ([u * Z / fx, v * Z / fy, Z], '忘了先減 cx、cy'),
            ([(u - cx) / fx, (v - cy) / fy, 1.0], '忘了乘深度 Z'),
            ([(u - cx) * Z / fx, (v - cy) * Z / fx, Z], 'v 要用 fy'),
            ([(u - cx) * Z / fx, (v - cy) * Z / fy, 1.0], '第三個數字是深度 Z')])


def q3(rng):
    X = he.T_HAND_CAM_TRUE
    for _ in range(2):
        hand = np.array([rng.uniform(0.35, 0.60), rng.uniform(-0.2, 0.2), rng.uniform(0.5, 0.75)])
        T = lo.T_hand(hand)
        p = np.append(rng.uniform(-0.1, 0.1, 2), rng.uniform(0.4, 0.7))
        h = np.append(p, 1.0)
        want = (T @ X @ h)[:3]
        out = st.cam_to_base(p.copy(), T.copy(), X.copy())
        yield 'p_cam ＝ (%.3f, %.3f, %.3f)' % tuple(p), want, out, near(out, want), guess(out, [
            ((X @ T @ h)[:3], '順序反了：下標要接得起來 base←hand←cam'),
            ((T @ h)[:3], '少乘手眼外參 T_hand_cam'),
            ((X @ h)[:3], '少乘 T_base_hand：這是手座標，不是手臂座標'),
            (T[:3, :3] @ X[:3, :3] @ p, '只有旋轉、沒有平移：要先補 1（齊次座標）')])


def q4(rng):
    hand = np.array([0.50, 0.0, 0.60])
    ok = np.tile([0.0, -0.01, -0.02], (8, 1))
    nan = ok.copy()
    nan[6, 1] = np.nan
    inf = ok.copy()
    inf[2, 0] = np.inf
    late = ok.copy()
    late[7] = [0.0, 0.0, 0.05]
    down = np.tile([0.0, 0.0, -0.03], (8, 1))
    diag = np.tile([0.03, 0.03, 0.0], (8, 1))
    side = np.zeros((8, 3))
    side[1], side[2] = [0.0, 0.03, 0.0], [0.0, -0.03, 0.0]
    cases = [
        ('正常的 8 步，做 4 步', ok, hand, 4, 'ok', ''),
        ('第 7 步有 nan', nan, hand, 4, 'not_finite', '8 步都要檢查；nan 用 np.isfinite'),
        ('第 3 步是無限大', inf, hand, 4, 'not_finite', '先檢查 isfinite，再算長度'),
        ('第 8 步走 5 cm', late, hand, 4, 'big_step', '8 步都要檢查長度，不是只看前 n 步'),
        ('每步 (3, 3, 0) cm', diag, hand, 4, 'big_step', '長度是 √(dx²＋dy²＋dz²)，不是看每一軸'),
        ('從 z ＝ 0.42 往下 4 步', down, np.array([0.50, 0.0, 0.42]), 4, 'out_of_box',
         '路徑點要累加：hand ＋ np.cumsum(act[:n], axis=0)'),
        ('同一段動作，只做 2 步', down, np.array([0.50, 0.0, 0.42]), 2, 'ok', '只看前 n 個路徑點'),
        ('中間出界、最後又回來', side, np.array([0.50, 0.34, 0.60]), 4, 'out_of_box', '每個路徑點都要檢查，不是只看終點'),
    ]
    for name, act, h, n, want, hint in cases:
        out = st.check_action(act.copy(), h.copy(), n)
        yield name, want, out, out == want, hint


def q5(rng):
    a, b = [str(c) for c in rng.permutation(lo.COLORS)[:2]]
    g = [(a, 'fixture'), (b, 'tray')]
    cases = [
        ('一開始，手是空的', [], None, ('pick', a), '沒拿東西 → 夾第一個還沒完成的'),
        ('拿著 %s' % a, [], a, ('place', 'fixture'), '手上有東西 → 去放：dict(goals)[holding]'),
        ('%s 完成了，手是空的' % a, g[:1], None, ('pick', b), '跳過 finished 裡的目標'),
        ('先拿到第二個目標 %s' % b, [], b, ('place', 'tray'), '放哪裡要看「手上是什麼」，不是看順序'),
        ('%s 先完成，手是空的' % b, g[1:], None, ('pick', a), '不能用「完成幾個」當索引'),
        ('兩個都完成', g, None, ('done', None), '沒有剩下的目標 → done'),
    ]
    for name, fin, hold, want, hint in cases:
        out = st.next_skill(list(g), list(fin), hold)
        yield name, want, out, isinstance(out, (tuple, list)) and tuple(out) == want, hint


def q6(rng):
    cases = [('grasp_failed', 1, 'retry', '確定沒夾到 → 可以再試'), ('grasp_failed', 2, 'retry', '還沒到 3 次'),
             ('grasp_failed', 3, 'stop', '連續 3 次 → 停')]
    cases += [(c, 1, 'stop', '狀態不確定：第一次就要停') for c in sk.FATAL]
    cases += [('not_found', 1, 'retry', '沒看到 → 可以再看一次')]
    for code, n, want, hint in cases:
        out = st.after_failure(code, n)
        yield '%s，連續第 %d 次' % (code, n), want, out, out == want, hint


QUESTIONS = {1: q1, 2: q2, 3: q3, 4: q4, 5: q5, 6: q6}


def show(v):
    if v is None:
        return 'None（忘了 return？）'
    if isinstance(v, np.ndarray) or (isinstance(v, (list, tuple)) and v and not isinstance(v[0], str)):
        try:
            return '(' + ', '.join('%.4g' % float(a) for a in np.ravel(np.asarray(v, float))[:6]) + ')'
        except (TypeError, ValueError):
            return str(v)
    return str(v)


def check_one(k, seed, say=print):
    """→ 通過與否。只印第一個錯的：改完再跑一次"""
    head = '%s %s' % (MARK[k - 1], NAMES[k])
    n = 0
    with np.errstate(all='ignore'):
        try:
            for name, want, out, ok, hint in QUESTIONS[k](np.random.default_rng([seed, k])):
                if not ok:
                    say('  ✗ %s（%s）' % (head, WEEK[k]))
                    say('      題目：%s' % name)
                    say('      要：%s   你的：%s' % (show(want), show(out)))
                    if hint:
                        say('      提示：%s' % hint)
                    return False
                n += 1
        except NotImplementedError:
            say('  … %s 還沒寫（%s）' % (head, WEEK[k]))
            return False
        except Exception as e:                       # 學生的程式什麼錯都可能有：說清楚、不要整支停掉
            say('  ✗ %s 執行到一半出錯（%s）' % (head, WEEK[k]))
            explain_runtime(e, st.__file__, say)
            return False
    say('  ✓ %s（%d 題）' % (head, n))
    return True


def check(part, seed, say=print):
    out = {}
    for k in PARTS[part]:
        out[k] = check_one(k, seed, say)
        if not out[k]:
            formula, page, code = REF[k]
            say('      公式：%s' % formula)
            say('      參考：%s；%s' % (page, code))
    return out


def next_step(part, r):
    """接下來做什麼：沒過先改第一個；過了就往下"""
    bad = [k for k in r if not r[k]]
    if bad:
        k = bad[0]
        return '下一步：改 %s %s，再跑 part:=%d' % (MARK[k - 1], NAMES[k], k)
    if part == 'all':
        return '下一步：六個都過了 → mission_run -p id:=你的學號'
    last = max(r)
    if last == 6:
        return '下一步：跑 part:=all，確認 6/6'
    return '下一步：寫 %s %s，再跑 part:=%d' % (MARK[last], NAMES[last + 1], last + 1)


def run(P):
    part, sid = P.choice('part', 'all', tuple(PARTS)), personal.read_id(P)
    print('自動檢查 part %s（學號 %s）' % (part, sid or '沒有給：用範例題目'))
    r = check(part, personal.seed_of(sid))
    good = sum(r.values())
    print('  %d/%d 通過' % (good, len(r)))
    print('  ' + next_step(part, r))
    cli.log_json(personal.path(P, 'check_log.jsonl'), id=sid, part=part, passed=[k for k in r if r[k]])
    return 0 if good == len(r) else 1


def main():
    cli.run_main(run)


if __name__ == '__main__':
    main()
