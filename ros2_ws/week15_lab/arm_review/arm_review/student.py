import numpy as np

STEP_LIMIT = 0.04                              # 每步最多 4 cm
BOX_LO = np.array([0.28, -0.36, 0.34])         # 工作盒子（手的位置，m）
BOX_HI = np.array([0.72, 0.36, 0.78])


def box_to_pixel(box, width, height):
    x1, y1, x2, y2 = box
    return (
        x1 * width / 1000.0,
        y1 * height / 1000.0,
        x2 * width / 1000.0,
        y2 * height / 1000.0,
    )


def pixel_to_cam(u, v, Z, K):
    fx = K[0, 0]
    fy = K[1, 1]
    cx = K[0, 2]
    cy = K[1, 2]
    X = (u - cx) * Z / fx
    Y = (v - cy) * Z / fy
    return np.array([X, Y, Z], dtype=float)


def cam_to_base(p_cam, T_base_hand, T_hand_cam):
    p = np.append(p_cam, 1.0)
    p_base = T_base_hand @ T_hand_cam @ p
    return p_base[:3]


def check_action(act, hand, n):
    act = np.asarray(act, dtype=float)
    hand = np.asarray(hand, dtype=float)

    if not np.isfinite(act).all():
        return 'not_finite'
    if (np.linalg.norm(act, axis=1) > STEP_LIMIT).any():
        return 'big_step'
    pts = hand + np.cumsum(act[:n], axis=0)
    if (pts < BOX_LO).any() or (pts > BOX_HI).any():
        return 'out_of_box'
    return 'ok'


def next_skill(goals, finished, holding):
    if holding is not None:
        return ('place', dict(goals)[holding])
    for color, place in goals:
        if (color, place) not in finished:
            return ('pick', color)
    return ('done', None)


def after_failure(code, fails):
    fatal = ('grasp_unknown', 'hand_unknown', 'scene_failed', 'halted')
    if code in fatal or fails >= 3:
        return 'stop'
    return 'retry'
