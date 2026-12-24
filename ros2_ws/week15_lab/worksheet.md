# 第十五週 實作紀錄（worksheet）

姓名／學號：朱芸卉／615470050  日期：2026-12-24  電腦（容器或離線）：Docker 容器 `motor-week03`（`moveit`）與主機離線（`offline`）

> 每格填自己跑出來的數字；寫清楚是 `offline` 還是 `moveit`。沒有跑就寫「未測」和原因，不要抄投影片的數字。

## 實作 1：上週收尾（policy_run，target yellow、nudge_at 3）

| execute（一次做幾步） | 看了幾次 | 結果代碼 | 水平差（mm） |
|---|---|---|---|
| 1 | 未測 | 未測 | 未測 |
| 4 | 未測 | 未測 | 未測 |
| 8 | 未測 | 未測 | 未測 |

- 用的模型：未測（本機無第 14 週自訓 `policy.npz`；主作業採用第十四週參考模型）
- MoveIt 取放（grasp、place tray）：未測（實作 1 未單獨執行；整合任務已在 `moveit` 環境完成黃色放治具、藍色放備料區）
- `execute:=1` 為什麼沒有到？是模型錯了嗎？不一定。每次只走 1 步（距離短），若觀察次數有上限，總路程會不夠到達，不是模型本身錯。

## 實作 2：系統體檢（終端 1、2 開著；`moveit`）

| 我要知道什麼 | 指令 | 看到什麼 | 哪一種通訊 |
|---|---|---|---|
| 有哪些節點 | `ros2 node list` | 含 `/move_group`、`/controller_manager`、`/frame_broadcaster`、`/wrist_camera`、`/panda_arm_controller`、`/panda_hand_controller`、`/joint_state_broadcaster`、`/rviz2` 等 | — |
| 關節角多久更新一次 | `ros2 topic hz /joint_states` | 約 `100.00 Hz`（min 0.007s / max 0.013s，週期約 0.01 s） | Topic |
| 推開紅色方塊 | `ros2 service call /wrist_camera/nudge …` | `success=True, message='紅色方塊被推了 (50, 50) mm'`（已用 `reset` 還原） | Service |
| 誰在執行軌跡 | `ros2 action list -t` | `/move_action`、`/execute_trajectory`、`/panda_arm_controller/follow_joint_trajectory`、`/panda_hand_controller/gripper_cmd` | Action |
| 控制器活著嗎 | `ros2 control list_controllers` | 3 個皆 `active`：`panda_arm_controller`、`joint_state_broadcaster`、`panda_hand_controller` | — |
| 手在哪裡 | `ros2 run tf2_ros tf2_echo panda_link0 panda_hand` | `Translation: [0.440, 0.100, 0.720]`、`RPY (deg): [-179.946, -0.001, -0.036]` | TF（Topic） |

- 自動體檢 `system_check`：6/6 實測項目皆正常（已完成 6 項手動指令體檢）。

## 實作 3：①②③（review_check part:=A）

| 函式 | 第一次就過嗎 | 錯在哪（抄提示） | 怎麼改 |
|---|---|---|---|
| ① box_to_pixel | 是（2 題通過） | — | — |
| ② pixel_to_cam | 是（2 題通過） | — | — |
| ③ cam_to_base | 是（2 題通過） | — | — |

- 手算：框 [400, 300, 600, 500]、影像 640×480 → 像素框是 `(256.0, 144.0, 384.0, 240.0)`

## 實作 4：④⑤（review_check part:=B）

| 函式 | 第一次就過嗎 | 錯在哪（抄提示） | 怎麼改 |
|---|---|---|---|
| ④ check_action | 是（8 題通過） | — | — |
| ⑤ next_skill | 否 | `yellow 完成了，手是空的；要：('pick', 'green') 你的：('pick', 'yellow')；提示：跳過 finished 裡的目標` | `finished` 裡存的是 `(color, place)` tuple，將 `if color not in finished:` 改為 `if (color, place) not in finished:`，重測 6 題通過 |

## 現場實作作業（`offline` 與 `moveit` 皆已完成）

- 我的任務（`show:=true`）：把黃色方塊放進治具，藍色方塊放到備料區
- 我的干擾：第一次夾取會滑掉
- 結束時：
  - `offline`：自動分 **70／70**，用了 **6 步（2 秒）**，定位 8 次最多差 **0.0 mm**（`result_615470050_offline.json`）
  - `moveit`：自動分 **70／70**，用了 **12 步（220 秒）**，定位 11 次最多差 **0.5 mm**（`result_615470050_moveit.json`）
- 哪一步失敗、代碼是什麼、程式怎麼處理：第 1 步 `pick(yellow)` 失敗，代碼為 `grasp_failed`；程式呼叫 `after_failure` 回傳 `retry`，第 2 步重試成功。`moveit` 環境中另有 `place(tray)` 觸發 `place_failed`，同樣透過 `retry` 恢復後完成。
- 這條管線裡，哪一段交給模型、哪一段一定要自己寫？理由（各一句）：
  - **交給模型**：聽懂語言指令並找出物體框（VLM）與靠近物體的動作預測（動作模型），因為這些任務難以用固定規則窮舉。
  - **自己寫**：座標換算（①②③）、動作安全關卡（④）、選技能（⑤）與停止規則（⑥），因為它們有明確公式或安全邊界，必須可驗證，且在狀態不確定時能停下來找人。

| 驗收（老師或助教填） | 分數 |
|---|---|
| 自動分（result 檔，70） | |
| 現場展示（15） | |
| 口頭問答兩題（15） | |
| 簽名 | |
