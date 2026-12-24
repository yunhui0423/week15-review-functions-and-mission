# =================================================================
#  第十五週 實作 2：系統體檢（要在容器裡，終端 1、2 開著）
#  六項依序檢查；不正常時說先看哪裡。後面的項目常常是被前面的害的 → 從第一個 ✗ 開始修
#  建議：先用六個指令自己看一次、填 worksheet，再用這支程式對答案
#  參數：item 1～6／all
#  ros2 run arm_review system_check
#  ros2 run arm_review system_check --ros-args -p item:=5
#  第 3 項會推一下方塊再還原：不要在手臂正在動的時候跑
# =================================================================
import time

from arm_embodied import cli
from arm_review import personal

BASE, HAND = 'panda_link0', 'panda_hand'
CONTROLLERS = ('panda_arm_controller', 'hand_controller', 'joint_state_broadcaster')
ACTIONS = ('/move_action', '/execute_trajectory', '/panda_arm_controller/follow_joint_trajectory')
T1, T2 = '終端 1（demo.launch.py）', '終端 2（embodied.launch.py）'


# ---- 判斷：只看資料，不碰 ROS → (正常嗎, 看到什麼, 先檢查哪裡)
def judge_nodes(names):
    lost = [n for n in ('move_group', 'wrist_camera') if n not in names]
    if not names:
        return False, '一個節點都沒有', '三個終端的 ROS_DOMAIN_ID 要相同，而且在同一個容器'
    if lost:
        return False, '找不到 ' + '、'.join('/' + n for n in lost), '；'.join(
            {'move_group': T1 + ' 沒開或已經當掉', 'wrist_camera': T2 + ' 沒開'}[n] for n in lost)
    return True, '%d 個節點，有 /move_group、/wrist_camera' % len(names), ''


def judge_rate(count, seconds):
    if count == 0:
        return False, '%.0f 秒內沒有收到 /joint_states' % seconds, '第 5 項：joint_state_broadcaster 有沒有 active'
    hz = count / seconds
    if hz < 1.0:
        return False, '/joint_states 只有 %.1f Hz' % hz, '電腦是不是太忙；關掉不用的程式再試'
    return True, '/joint_states 約 %.0f Hz（每 %.3f 秒一次）' % (hz, 1.0 / hz), ''


def judge_nudge(found, ok, message):
    if not found:
        return False, '找不到服務 /wrist_camera/nudge', T2 + '：不是第十三週的 tabletop.launch.py'
    if not ok:
        return False, 'success＝False（%s）' % message, '先呼叫 /wrist_camera/reset，再跑一次 item:=3'
    return True, 'success＝True（%s）；已經用 reset 還原' % message, ''


def judge_actions(names):
    lost = [a for a in ACTIONS if a not in names]
    if lost:
        return False, '找不到 ' + '、'.join(lost), (
            '控制器沒啟動：看第 5 項' if lost == [ACTIONS[2]] else 'move_group 沒起來：看%s的紅字' % T1)
    return True, '規劃、執行、控制器三個 Action 都在', ''


def judge_controllers(states):
    """states：{名字: 狀態}；None ＝ 問不到"""
    if states is None:
        return False, '問不到 /controller_manager', T1 + ' 的 ros2_control 沒啟動'
    bad = ['%s：%s' % (c, states.get(c, '沒有載入')) for c in CONTROLLERS if states.get(c) != 'active']
    if bad:
        return False, '、'.join(bad), '看%s的錯誤訊息，關掉重開' % T1
    return True, '三個控制器都是 active', ''


def judge_tf(xyz):
    if xyz is None:
        return False, '查不到 %s → %s' % (BASE, HAND), '先看第 2 項：沒有關節角就算不出 TF'
    return True, '手在 (%.3f, %.3f, %.3f) m' % tuple(xyz), ''


# ---- 量測：向 ROS 要資料
def spin(node, seconds, until=lambda: False):
    import rclpy
    end = time.time() + seconds
    while rclpy.ok() and time.time() < end and not until():
        rclpy.spin_once(node, timeout_sec=0.05)


def call(node, kind, name, wait=3.0):
    """→ 回應；沒有這個服務或沒回應是 None"""
    client = node.create_client(kind, name)
    if not client.wait_for_service(timeout_sec=wait):
        return None
    future = client.call_async(kind.Request())
    spin(node, 5.0, future.done)
    return future.result() if future.done() else None


def look_nodes(node):
    return judge_nodes([n for n, _ in node.get_node_names_and_namespaces() if n != node.get_name()])


def look_rate(node, seconds=3.0):
    from sensor_msgs.msg import JointState
    got = []
    sub = node.create_subscription(JointState, '/joint_states', got.append, 50)
    spin(node, 5.0, lambda: bool(got))                     # 等第一筆：連線要一點時間
    got.clear()
    t0 = time.time()
    spin(node, seconds)
    n, dt = len(got), time.time() - t0
    node.destroy_subscription(sub)
    return judge_rate(n, dt)


def look_nudge(node):
    from std_srvs.srv import Trigger
    r = call(node, Trigger, '/wrist_camera/nudge')
    if r is None:
        return judge_nudge(False, False, '')
    back = call(node, Trigger, '/wrist_camera/reset')
    if r.success and (back is None or not back.success):
        return False, '推開了，但是沒有還原', '手動呼叫 /wrist_camera/reset'
    return judge_nudge(True, r.success, r.message)


def look_actions(node):
    from rclpy.action import get_action_names_and_types
    return judge_actions([n for n, _ in get_action_names_and_types(node)])


def look_controllers(node):
    try:
        from controller_manager_msgs.srv import ListControllers
    except ImportError:
        return False, '這個容器沒有 controller_manager_msgs', '改用指令 ros2 control list_controllers 自己看'
    r = call(node, ListControllers, '/controller_manager/list_controllers')
    return judge_controllers(None if r is None else {c.name: c.state for c in r.controller})


def look_tf(node):
    from rclpy.time import Time
    from tf2_ros import Buffer, TransformListener
    buf = Buffer()
    listener = TransformListener(buf, node)                # 要留著：被回收就收不到 TF
    out = []

    def ready():
        try:
            p = buf.lookup_transform(BASE, HAND, Time()).transform.translation
            out[:] = [p.x, p.y, p.z]
        except Exception:                                  # 還沒收到：再等
            return False
        return True
    spin(node, 5.0, ready)
    del listener
    return judge_tf(out or None)


ITEMS = [('節點', 'ros2 node list', '第四週第 24 頁', look_nodes),
         ('關節角', 'ros2 topic hz /joint_states', '第四週第 26 頁', look_rate),
         ('推方塊', 'ros2 service call /wrist_camera/nudge …', '第五週第 31 頁', look_nudge),
         ('Action', 'ros2 action list -t', '第六週第 13 頁', look_actions),
         ('控制器', 'ros2 control list_controllers', '第六週第 63 頁', look_controllers),
         ('TF', 'ros2 run tf2_ros tf2_echo %s %s' % (BASE, HAND), '第五週第 56 頁', look_tf)]


def run(P):
    item = P.choice('item', 'all', ('all', '1', '2', '3', '4', '5', '6'))
    try:
        import rclpy
    except ImportError:
        raise RuntimeError('找不到 rclpy：要在容器裡跑，並先 source；沒有 ROS 的人和同學一組')
    if not rclpy.ok():
        rclpy.init()
    node = rclpy.create_node('week15_system_check')
    spin(node, 2.0)                                        # 等節點互相發現
    print('系統體檢（推方塊那一項會動一下，再還原）')
    bad = []
    todo = range(1, 7) if item == 'all' else [int(item)]
    for k in todo:
        name, cmd, page, look = ITEMS[k - 1]
        ok, seen, hint = look(node)
        print('  %s %d. %s：%s' % ('✓' if ok else '✗', k, name, seen))
        if not ok:
            bad.append(k)
            print('      先檢查：%s' % hint)
            print('      指令：%s' % cmd)
            print('      參考：%s' % page)
    print('  %d/%d 正常' % (len(todo) - len(bad), len(todo)))
    print('  下一步：%s' % ('先修第 %d 項，再跑 item:=%d' % (bad[0], bad[0]) if bad else 'worksheet 填好，開始實作 3'))
    cli.log_json(personal.path(P, 'check_log.jsonl'), part='system', bad=bad)
    node.destroy_node()
    return 1 if bad else 0


def main():
    cli.run_main(run)


if __name__ == '__main__':
    main()
