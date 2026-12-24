# 第十五週實作：總複習與現場實作作業（week15_lab）

電動機控制理論與實作｜第 15 週
延續第 14 週：把上週「模型帶手臂走」收尾，再把第 8～14 週的六個關鍵動作自己寫一次，最後用自己的學號領一張桌面，現場完成整合任務。

適用環境：第三週的容器 `motor-week03`（ROS 2 Humble＋MoveIt 2）。不用 GPU、不用下載模型。沒有 ROS 的電腦可以用離線世界完成全部評分項目（實作 2 除外）。

> 這是教學模擬。關卡是軟體檢查，不是安全認證；本週的程式不可以直接接實體手臂。

## 1. 檔案

| 檔案 | 用途 |
|---|---|
| `arm_review/arm_review/student.py` | **你要寫的檔案**：六個函式 |
| `arm_review/arm_review/review_check.py` | 自動檢查：一次一個函式，錯了會說可能錯在哪、回去看第幾週 |
| `arm_review/arm_review/load.py` | 語法錯誤、執行錯誤的中文說明：第幾行、怎麼改 |
| `arm_review/arm_review/system_check.py` | 實作 2 的自動體檢：六項逐項顯示正常或異常 |
| `arm_review/arm_review/mission_run.py`、`mission.py` | 整合任務：第十四週的技能庫，中間六個地方換成你的函式 |
| `arm_review/arm_review/personal.py` | 學號 → 桌面、目標、干擾 |
| `check_week15.sh` | 課前檢查 |
| `run_offline.sh` | 沒有 ROS 的電腦用這個跑 |
| `cheatsheet.txt`、`worksheet.md` | 指令小抄、實作紀錄表 |
| `data/` | 結果：`result_學號_offline.json`、`mission_log.jsonl`、`check_log.jsonl` |

## 2. 準備

需要第 9、12、13、14 週的套件（`arm_vision`、`arm_frames`、`arm_vlm`、`arm_embodied`）與第 6 週的 `my_panda_moveit_config`。

```bash
# 主機
cp -r ~/Downloads/week15_lab ~/week03_lab/ros2_ws/
cd ~/week03_lab && bash run.sh
# 容器
cp -r ~/ros2_ws/week15_lab/arm_review ~/ros2_ws/src/     # 只做一次：再 cp 會蓋掉你寫的 student.py
cd ~/ros2_ws && colcon build --symlink-install --packages-select arm_review
source install/setup.bash
bash ~/ros2_ws/week15_lab/check_week15.sh moveit
```

`--symlink-install`：改 `student.py` 之後不用重新 build。改了卻沒有作用，多半是當初 build 沒加這個參數。

沒有 ROS：

```bash
cd ~/ros2_ws/week15_lab
bash check_week15.sh offline
bash run_offline.sh review_check -p part:=A
```

`run_offline.sh` 會優先用 `~/ros2_ws/src/arm_review`；沒有的話用這個資料夾裡的那一份。第一行會印出它用的是哪一個 `student.py`。

## 3. 時間配置（180 分鐘淨上課時間，休息另計）

| 節次 | 講解 | 實作 |
|---|---|---|
| 第一節 60 分 | 開場、01 上週收尾、02 環境與 ROS 2／MoveIt（25 分） | 實作 1（20 分）、實作 2（15 分） |
| 第二節 60 分 | 03 運動學與馬達、04 視覺與座標、05 多模態與具身（25 分） | 實作 3（20 分）、實作 4（15 分） |
| 第三節 60 分 | 06 作業說明、總結（10 分） | 現場實作作業（50 分） |

講解 60 分＋實作 120 分。

## 4. 六個函式

| | 函式 | 公式或規則 | 講義（右下角頁碼） | 可以參考的程式（`~/ros2_ws/src`） |
|---|---|---|---|---|
| ① | `box_to_pixel(box, width, height)` | u ＝ x × 寬 ÷ 1000；v ＝ y × 高 ÷ 1000 | 第 13 週 43、46 | `arm_vlm`：`grounding.py` 的 `from_relative()` |
| ② | `pixel_to_cam(u, v, Z, K)` | X ＝ (u − cx)·Z ÷ fx；Y ＝ (v − cy)·Z ÷ fy | 第 9 週 26、28 | `arm_vision`：`camera_model.py` 的 `deproject()` |
| ③ | `cam_to_base(p_cam, T_base_hand, T_hand_cam)` | p_base ＝ T_base_hand · T_hand_cam · p_cam | 第 12 週 80 | `arm_frames`：`frames_math.py` 的 `transform_points()` |
| ④ | `check_action(act, hand, n)` | 步長 ≤ 0.04；路徑點 ＝ hand ＋ 位移一路加上去 | 第 14 週 97 | `arm_embodied`：`action_guard.py` 的 `check_numbers()`、`waypoints()`、`check_box()` |
| ⑤ | `next_skill(goals, finished, holding)` | 手上有東西 → 放；沒有 → 夾下一個；都完成 → done | 第 14 週 41 | `arm_embodied`：`agent.py` 的 `rule_plan()` |
| ⑥ | `after_failure(code, fails)` | 四種不確定，或連續 3 次 → stop；其他 → retry | 第 14 週 32、46 | `arm_embodied`：`skills.py` 的 `FATAL` |

`student.py` 每個函式的說明裡也有【公式】【步驟】【參考】；`review_check` 沒過時會再印一次。

可以翻講義、可以看前幾週的程式、可以討論觀念；程式碼要自己打。只用 NumPy，不要 import 前幾週的套件。

實作 1、2 的參考：

| 步驟 | 講義（右下角頁碼） |
|---|---|
| 訓練模型、帶手臂走 | 第 14 週 88、100 |
| 節點、Topic 頻率 | 第 4 週 24、26 |
| 呼叫服務 | 第 5 週 31 |
| Action、控制器 | 第 6 週 13、63 |
| tf2_echo | 第 5 週 56 |

### 一步一步驗證

```bash
ros2 run arm_review review_check --ros-args -p part:=1      # 只檢查 ①；2～6 相同
ros2 run arm_review review_check --ros-args -p part:=all    # 六個一起
```

- `part` 可以是 `1`～`6`、`A`（①②③）、`B`（④⑤）、`C`（⑥）、`all`。最後一行會說下一步做什麼。
- 語法錯誤（少冒號、縮排、括號、全形符號）：用中文說第幾行、在哪一個函式、怎麼改。改好以前六個函式都不能檢查。
- 執行到一半出錯：印出 `student.py` 第幾行和可能的原因。
- 每個函式一次只印第一個錯的題目，改完再跑一次。

### 實作 2 的自動體檢

```bash
ros2 run arm_review system_check                            # 六項都看
ros2 run arm_review system_check --ros-args -p item:=5      # 只看第 5 項
```

先用六個指令自己看、填好 worksheet，再用它對答案。後面的項目常常是被前面害的，從第一個 ✗ 開始修。第 3 項會推一下方塊再還原，手臂正在動的時候不要跑。

## 5. 現場實作作業

```bash
ros2 run arm_review mission_run --ros-args -p id:=你的學號 -p show:=true     # 看自己的題目
ros2 run arm_review mission_run --ros-args -p id:=你的學號                   # 離線：評分用這個
ros2 run arm_review mission_run --ros-args -p id:=你的學號 -p world:=moveit  # RViz：展示用
```

- 學號決定方塊位置、兩個目標顏色、干擾（第一次夾取滑掉，或看完以後方塊被推開）。同一個學號每次都一樣。
- `world:=moveit` 的桌面由終端 2 決定，是固定的；目標與干擾仍然由學號決定。
- 第一段沒有 6/6 就不會動手臂，但會存下目前的函式分數。
- 你的函式在任務中寫錯時，程式會印「停止：…」並說是哪一個，不會照著走。

| 評分 | 分數 | 怎麼得 |
|---|---|---|
| 函式 | 30 | ①～⑥ 每個 5 分 |
| 定位 | 10 | 每次定位和參考差 < 5 mm |
| 靠近 | 10 | 動作模型的每次輸出都先過 ④；模型沒帶到時有改用幾何位置 |
| 任務 | 20 | 遇到干擾後恢復，兩個目標都完成 |
| 現場展示 | 15 | MoveIt＋RViz 跑完（沒有 ROS：離線跑完並逐行說明輸出）|
| 口頭問答 | 15 | 老師抽兩題 |

> 動作模型不是每一次都會到。沒到時程式改用 ①②③ 算的位置，不扣分：會退回自己寫的備援，也是設計的一部分。

## 6. 常見問題

| 狀況 | 原因與處理 |
|---|---|
| `… 還沒寫` | 函式裡還是 `raise NotImplementedError`：整行換掉 |
| 改了 `student.py` 沒有反應 | 改到 `week15_lab` 裡的那一份：要改 `~/ros2_ws/src/arm_review/…`；或 build 沒加 `--symlink-install` |
| 寫好的程式不見了 | 又執行了一次 `cp -r … arm_review`；先用 git commit 再動檔案 |
| `student.py 第 N 行有語法錯誤` | 看箭頭指的那一行和上一行；照提示改 |
| `你的：None（忘了 return？）` | 函式最後沒有 return |
| `要給學號` | 加 `-p id:=你的學號` |
| `④ 你說 ok，參考說 out_of_box` | 先跑 `review_check part:=B` |
| `找不到 /wrist_camera/nudge` | 終端 2 要開 `embodied.launch.py`，不是第十三週的 `tabletop.launch.py` |
| `Package 'arm_review' not found` | 沒 build，或這個終端沒有 `source install/setup.bash` |

## 7. 驗證狀態

| 項目 | 狀態 |
|---|---|
| 六個函式的檢查、14 種常見錯誤的提示與參考、7 種語法錯誤、3 種執行錯誤、4 個學號的離線任務 | 通過（教師測試，離線，Python 3.10 與 3.13） |
| 300 個學號的離線任務 | 全部完成任務（離線、參考解答、參考模型；300 個假學號，每個跑一次） |
| `world:=moveit` 的流程（假 ROS，3 個學號） | 通過；只證明流程，不證明真的 MoveIt 沒問題 |
| `system_check` 的六項體檢（假 ROS） | 通過；只證明流程，真的容器**未驗證** |
| 真的 ROS 2 容器、RViz、MoveIt | **未驗證**：照教師版檢查表，課前跑一次 |
