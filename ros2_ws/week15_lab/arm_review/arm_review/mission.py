# =================================================================
#  第十五週 整合任務（不需要 ROS）：第十四週的技能庫＋代理，中間六個地方換成你的函式
#    看：框 ①→ 像素 ②→ 相機 ③→ 手臂座標（頂面的每一個點都經過你的三個函式）
#    靠近：動作模型 → ④ 你的關卡 → 第十四週關卡再檢查一次 → 走
#    決定：⑤ 選技能 → check_plan 再檢查一次；失敗：⑥ 再試或停
#  你的函式寫錯時程式會停下來，不會讓手臂照著走
# =================================================================
import cv2
import numpy as np

from arm_embodied import action_guard as ag
from arm_embodied import agent as am
from arm_embodied import layout as lo
from arm_embodied import skills as sk
from arm_embodied.world import ArmHalted
from arm_review.load import st
from arm_vision import camera_model as cm
from arm_vlm import grounding as gd
from arm_vlm import locate as lc
from arm_vlm import task as tk

LOCATE_TOL = 5.0            # 你的定位和第十三週的定位最多差 5 mm


class StudentError(RuntimeError):
    """學生函式的答案不能用：停下來，不送動作"""


def to_1000(box, shape):
    """模擬 Qwen3-VL 的輸出格式：像素 → 0～1000 的整數"""
    h, w = shape[:2]
    s = (1000 / w, 1000 / h, 1000 / w, 1000 / h)
    return [int(np.clip(round(b * k), 0, 1000)) for b, k in zip(box, s)]


def my_locate(box, obs, table_z=0.0, most=400):
    """框（像素）→ 你的 ②③ 算出來的頂面中心 (x, y)、頂面高度"""
    mask = lc.above_table_mask(obs.depth, obs.intr.K, obs.T, box, table_z)
    inner = cv2.erode(mask, np.ones((3, 3), np.uint8))        # 邊緣的深度不可靠（第九週頂面法）
    vs, us = np.nonzero(inner if (inner > 0).sum() >= 15 else mask)
    if len(us) == 0:
        return None
    X = cm.inv_T(obs.T_base_hand) @ obs.T                     # 手眼外參：第十二週校正的 T_hand_cam
    pick = np.arange(0, len(us), max(1, len(us) // most))
    P = np.array([st.cam_to_base(st.pixel_to_cam(float(us[i]), float(vs[i]), float(obs.depth[vs[i], us[i]]),
                                                 obs.intr.K), obs.T_base_hand, X) for i in pick], dtype=float)
    top = np.percentile(P[:, 2], 95)
    upper = P[P[:, 2] > top - 0.006]
    (cx, cy), _, _ = cv2.minAreaRect((upper[:, :2] * 1000.0).astype(np.float32))
    return np.array([cx / 1000.0, cy / 1000.0, top])


class ReviewSkills(sk.Skills):
    """第十四週的技能庫：find 改用你的 ①②③，夾之前先讓動作模型帶手靠近（④）"""

    def __init__(self, world, client, net=None, say=print):
        super().__init__(world, client, say)
        self.net = net
        self.locate_mm = []                                   # 每次定位和參考差多少
        self.approach = []                                    # 每次靠近的結果代碼

    def find(self, color, obs=None, table_z=0.0):
        obs = obs or self.observe()
        if self.client.name == 'oracle':
            self.client.truth_boxes = self.w.truth_boxes(obs)
        dets, _ = self.client.ground(obs.rgb, color + ' cube')
        dets = [d for d in gd.dedupe(dets) if d.box is not None]
        code = tk.check_count(dets)
        if code != 'ok':
            return code, None
        box = st.box_to_pixel(to_1000(dets[0].box, obs.rgb.shape), obs.rgb.shape[1], obs.rgb.shape[0])   # ①
        loc = lc.locate_in_box(box, obs.depth, obs.intr.K, obs.T, table_z=table_z, min_points=15)
        mine = my_locate(box, obs, table_z) if loc is not None else None                                   # ②③
        code = tk.check_target(loc, table_z=table_z)
        if mine is not None and code == 'ok':
            err = float(np.linalg.norm(mine - [loc.center[0], loc.center[1], loc.top_z]) * 1000)
            if not err < LOCATE_TOL:
                raise StudentError('你的定位和參考差 %.1f mm：先回去跑 review_check part:=A' % err)
            self.locate_mm.append(err)
            loc.center[:2] = mine[:2]                         # 後面真的用你的答案
        return code, loc

    def grasp(self, color, loc):
        if self.net is not None:
            code = self.go_near(color, loc)
            self.approach.append(code)
            if code == 'halted':
                return sk.Result(False, 'halted')
            if code != 'ok':                                  # 模型帶不到：改用幾何位置（自己寫的備援）
                self.say('      模型沒有帶到（%s）→ 改用 ①②③ 算出來的位置' % code)
        return super().grasp(color, loc)

    def go_near(self, color, loc, n=4):
        """第十四週 run_policy 的縮小版：每次都先過你的 ④"""
        w = self.w
        for k in range(1, ag.MAX_LOOKS + 1):
            obs = self.observe()
            hand = obs.hand.copy()
            act = self.net.predict(obs.rgb, color, hand)
            if ag.arrived(act):
                code = ag.confirm(w.hand, loc.center)
                self.say('      靠近：看 %d 次，水平差 %.1f mm → %s' % (k, ag.hover_error(w.hand, loc.center)[0], code))
                return code
            mine = st.check_action(np.array(act, dtype=float), hand.copy(), n)                             # ④
            code, _, plan = ag.check(act, hand, n, w)
            if mine != (code if code != 'no_path' else 'ok'):
                raise StudentError('④ 你說 %s，參考說 %s：先回去跑 review_check part:=B' % (mine, code))
            if code != 'ok':
                return code
            try:
                ok, msg = w.execute(plan)
            except ArmHalted:
                return 'halted'
            if not ok and msg != 'stale':
                return 'motion_failed'
            w.settle(0.3)
        return 'no_progress'


class Mission:
    """第十四週 Agent.run 的縮小版：⑤ 選技能、⑥ 失敗怎麼辦，都問你"""

    def __init__(self, skills, max_steps=12, say=print, log=None):
        self.sk, self.max_steps, self.say, self.log = skills, max_steps, say, log or (lambda **k: None)

    def recheck(self, goals):
        obs = self.sk.observe()
        return [g for g in goals if self.sk.placed_error(g[0], g[1], obs) is None]

    def choose(self, goals, finished):
        s, arg = st.next_skill(list(goals), list(finished), self.sk.holding)                               # ⑤
        d = {'skill': s, 'object' if s == 'pick' else 'place': arg}
        code, why = am.check_plan(d, goals, finished, self.sk.holding)
        if code != 'ok':
            raise StudentError('⑤ 你選 %s(%s)，被 check_plan 退回：%s' % (s, arg or '', code))
        return s, arg

    def run(self, goals):
        """→ (完成與否, 結束原因, 用了幾步)"""
        finished, fails = [], 0
        r = self.sk.look()
        if not r.ok:
            return False, r.code, 0
        for step in range(1, self.max_steps + 1):
            s, arg = self.choose(goals, finished)
            self.say('  %2d. %s' % (step, s + ('(%s)' % arg if arg else '')))
            if s == 'done':
                bad = self.recheck(goals)
                if not bad:
                    return True, 'done', step
                self.say('      再看一次：%s 不在位置上' % bad)
                finished = [g for g in finished if g not in bad]
                continue
            try:
                r = self.sk.run(s, arg)
            except ArmHalted as e:
                r = sk.Result(False, 'halted', str(e))
            self.say('      %s' % r)
            self.log(step=step, skill=s, arg=arg, ok=r.ok, code=r.code, hand=self.sk.state)
            if r.ok:
                fails = 0
                if s == 'place':
                    finished += [g for g in goals if g[1] == arg]
                continue
            fails += 1
            act = st.after_failure(r.code, fails)                                                          # ⑥
            unsure = r.code in sk.FATAL or self.sk.state == sk.UNKNOWN
            if act not in ('retry', 'stop'):
                raise StudentError('⑥ 要回傳 retry 或 stop，收到 %r' % (act,))
            if act == 'retry' and (unsure or fails >= 3):
                raise StudentError('⑥ %s 第 %d 次不可以重試：狀態不確定或次數到了' % (r.code, fails))
            self.say('      失敗後：%s' % act)
            if act == 'stop':
                return False, r.code, step
        return False, 'max_steps', self.max_steps
