#!/usr/bin/env bash
# =================================================================
#  沒有 ROS 的電腦：bash run_offline.sh 節點 [-p 名稱:=值 ...]
#    bash run_offline.sh review_check -p part:=A
#    bash run_offline.sh mission_run -p id:=612345678
#  需要 numpy、opencv、pyyaml，以及第 9、12、13、14 週的套件（預設 ~/ros2_ws/src）
#  放在別的地方：SRC=/path/to/src bash run_offline.sh ...
#  arm_embodied 也可以留在 week14_lab 裡：W14=/path/to/week14_lab
# =================================================================
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${SRC:-$HOME/ros2_ws/src}"
node="${1:?用法：bash run_offline.sh review_check|mission_run [-p 名稱:=值]}"; shift
EMB="$SRC/arm_embodied"
[ -d "$EMB" ] || EMB="${W14:-$HERE/../week14_lab}/arm_embodied"
for p in "$SRC/arm_vision" "$SRC/arm_frames" "$SRC/arm_vlm" "$EMB"; do
    [ -d "$p" ] || { echo "找不到 $p：把第 9、12、13、14 週的套件放進去，或設定 SRC"; exit 1; }
done
# 學生改的是 src 那一份；沒有的話用這個資料夾裡的
REV="$SRC/arm_review"; [ -d "$REV" ] || REV="$HERE/arm_review"
[ -f "$REV/arm_review/$node.py" ] || { echo "沒有這個節點：$node"; exit 1; }
echo "（程式：$REV/arm_review/student.py）"
export PYTHONPATH="$REV:$EMB:$SRC/arm_vlm:$SRC/arm_frames:$SRC/arm_vision:$PYTHONPATH"
exec python3 -m "arm_review.$node" --ros-args -p "data_dir:=$HERE/data" "$@"
