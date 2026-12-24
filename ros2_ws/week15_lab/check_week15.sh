#!/usr/bin/env bash
# =================================================================
#  第十五週課前檢查：bash check_week15.sh offline ／ moveit（預設 moveit）
#  [FAIL]＝這個模式跑不起來   [WARN]＝可以跑，但要知道差在哪裡
# =================================================================
mode="${1:-moveit}"
case "$mode" in offline | moveit) ;; *) echo "用法：bash check_week15.sh [offline|moveit]"; exit 2 ;; esac
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${SRC:-$HOME/ros2_ws/src}"
fail=0
ok() { echo "  [OK]   $1"; }
warn() { echo "  [WARN] $1"; }
bad() { echo "  [FAIL] $1"; fail=1; }
echo "檢查模式：$mode"
if [ "$mode" = offline ]; then
    EMB="$SRC/arm_embodied"; [ -d "$EMB" ] || EMB="${W14:-$HERE/../week14_lab}/arm_embodied"
    REV="$SRC/arm_review"; [ -d "$REV" ] || REV="$HERE/arm_review"
    export PYTHONPATH="$REV:$EMB:$SRC/arm_vlm:$SRC/arm_frames:$SRC/arm_vision:$PYTHONPATH"
else
    [ -f /etc/ros_env.sh ] && source /etc/ros_env.sh
    [ -f "$HOME/ros2_ws/install/setup.bash" ] && source "$HOME/ros2_ws/install/setup.bash"
fi
echo "== 套件（程式）=="
for m in "numpy:numpy" "cv2:opencv" "yaml:pyyaml" "arm_vision.sim_world:arm_vision（第九週）" \
         "arm_frames.panda_model:arm_frames（第十二週）" "arm_vlm.locate:arm_vlm（第十三週）" \
         "arm_embodied.policy_run:arm_embodied（第十四週）" "arm_review.mission_run:arm_review（本週）"; do
    if python3 -c "import ${m%%:*}" > /dev/null 2>&1; then ok "${m#*:}"; else bad "${m#*:}"; fi
done
echo "== 上週的成果 =="
if [ -f "$HOME/ros2_ws/week14_lab/data/policy.npz" ]; then ok "week14_lab/data/policy.npz（自己訓練的模型）"
else warn "沒有 policy.npz：實作 1 會補做；沒補也可以用參考模型"; fi
if [ "$mode" = moveit ]; then
    echo "== ROS 2、MoveIt =="
    if command -v ros2 > /dev/null; then
        ok "ros2（ROS_DISTRO=$ROS_DISTRO，ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}；三個終端要相同）"
        for p in my_panda_moveit_config arm_embodied arm_review; do
            if ros2 pkg prefix "$p" > /dev/null 2>&1; then ok "$p"; else bad "$p：還沒 build，或沒有 source"; fi
        done
    else
        bad "找不到 ros2：要在容器裡跑；沒有 ROS 請用 offline"
    fi
fi
echo
if [ "$fail" = 0 ]; then echo "「$mode」模式需要的東西都在（只檢查有沒有裝，不代表手臂動作已經驗證）"
else echo "有 FAIL：先處理再開始"; fi
exit $fail
