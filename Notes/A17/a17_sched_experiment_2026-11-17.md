# a17：調度策略實驗（PELT + uclamp，2026-11-17）

> **【進行中的實驗，尚無定案紀錄】** 是否採用 uclamp＋Pixel power HAL 方案待決定；此檔記錄到 2026-11-17 為止。

## 2026-11-17 調度策略實驗（PELT + uclamp，ederevx vendor_sched）— 進行中

- 核心實驗分支：`kernel/sony/msm8998` 的 `exp/vendor_sched`（本機，未推送），cherry-pick ederevx `msm8998-oneplus-sde` 的 28 個調度提交（`/proc/vendor_sched` 相容前端、util_est rampup、uclamp 修正、SCHED_QOS 等），無程式碼衝突；`yoshino.config` 關 `SCHED_WALT`/`SCHED_TUNE`，開 `UCLAMP_TASK`、`UCLAMP_TASK_GROUP`、`VENDOR_SCHED_SHIM`（尚未提交，與別人的 LTO/CFI 關閉混在同一檔）。
- device 端（未提交）：`init.qcom.rc` 的 stune 寫入改為等價的 `/proc/vendor_sched/*`；`vendor_init.te` 補 `proc_vendor_sched`；`yoshino.mk` 不再複製 `cgroups_28.json`/`task_profiles_28.json`（舊檔仍掛載 schedtune，會讓 init 起不來，錯誤現象為 `bootstrap-apexd-failed`）；`powerhint.json` 移除 `TASchedtuneBoost`。
- 實測（SO-01K，A/B 同腳本，`.tmp/bench_*.txt`）：Settings 冷啟動 393→396 ms（持平）；相機冷啟動 412→約 515 ms（慢約 25%）；500 MB md5 負載 3270→約 2430 ms（快約 26%）；`test_camera.py -c` 全部通過，各步驟耗時與 WALT 相當；無 tombstone、無 vendor_sched avc。
- 第二組（Pixel power HAL + ederevx 全套數值；`yoshino.mk` 換 `android.hardware.power-service.pixel-libperfmgr`、`powerhint.json`／`task_profiles.json` 取自 ederevx `c6486e8`、init 數值 ta=1/fg=0/sys=0 且 prefer_idle 全 0、ADPF 屬性、hal_power_default sepolicy）：Settings 415 ms、相機約 498 ms、md5 約 2470 ms，`test_camera.py -c` 全過、無 tombstone；與第一組（等價數值）無可見差異。已知小問題：HAL 連 PPS socket 被 avc 擋（`hal_power_default` 缺 `unix_socket_connect(…, pps, mm-pp-daemon)`），`Thermal HAL service not declared`（我們沒有該 HAL，不影響）。
- 流暢度與耗電代理量測（`.tmp/bench2.py`，結果在 `.tmp/bench2_W.txt`、`bench2_P.txt`；W＝WALT 基準、P＝uclamp＋Pixel HAL＋ederevx 數值；裝置充電中，只能量 CPU 頻率／cpuidle 代理，無法量真實電流）：
  - 流暢度（Settings 滑動 3 輪，約 700 幀/輪）：W 掉幀 1.11%／0%／1.16%，p50 19／13／19 ms；P 掉幀 0%／0%／0%，p50 13–14 ms、p99 15 ms。
  - 滑動負載的 CPU 頻率：W 大核平均 1864 MHz（82% 時間在高頻）、小核 1063 MHz；P 大核平均 1175 MHz（12.7%）、小核 1540 MHz（66.9%）——P 把工作留在小核。
  - 亮屏靜止／熄屏：兩者幾乎相同（亮屏 W 329/329 MHz、P 355/311 MHz；熄屏 W 326/328、P 348/310；深度睡眠比例皆約 99.8–99.9%）。
- 真實放電功率（`.tmp/bench3.py`：以 `battery/input_suspend=1` 暫停 USB 輸入、每秒讀 `current_now`×`voltage_now`；每個配置重新開機＋靜置 180 s 後量；螢幕狀態、前景視窗、相機客戶端皆驗證；結果 `.tmp/bench3_W4.txt`、`bench3_P2.txt`）：

  | 情境 | W（WALT） | P（uclamp＋Pixel HAL＋ederevx） | 差異 |
  |---|---|---|---|
  | 熄屏（最先） | 235 mW（中位數 178） | 205 mW（166） | −13%（雜訊內） |
  | 亮屏靜止（亮度 100） | 1088 mW | 1052 mW | −3% |
  | Settings 連續滑動 | 1903 mW | 1753 mW | **−8%** |
  | 熄屏（滑動後） | 230 mW | 219 mW | −5% |
  | 相機預覽（串流中） | 2879 mW | 2866 mW | 持平 |
  | 熄屏（相機後） | 220 mW | 211 mW | −4% |

  P 自身重複性約 1–2%（P：1066/1052、1769/1753）。先前 W 的「多 500 mW」是量測污染（第一次失敗後充電輸入卡在暫停、之後狀態改變），不是調度差異，已作廢；方法教訓：每個配置都要重新開機後量、情境要驗證螢幕與前景、熄屏要在相機之前與之後各量一次。
- 冷啟動變慢的原因與優化（`.tmp/bench_launch.py`、`launch_*.txt`）：P 的 App 冷啟動大多留在小核（Settings 啟動期間大核僅 69 cpu-ms，W 為 1605 cpu-ms @2192 MHz）；LAUNCH hint 有把頻率拉高（大核最低 2457.6、小核 1900.8 MHz，約 100–400 ms 後被框架取消），但 `ta_uclamp_min=1` 讓排程器認為小核夠用。執行期實驗（8 次平均，Settings／相機 ms）：base 415／490、`ta_uclamp_min=256` 416／494、`=512` 390／402、`=1024` 382／402、`prefer_idle=1` 413／494；W 為 393／402 → 需要 `ta_uclamp_min>=512`，prefer_idle 無效。
  - 優化：`configs/powerhint.json` 新增節點 `TAUclampMin`（`/proc/vendor_sched/ta_uclamp_min`，值 ["512","1"]、預設 1、ResetOnInit），並在 `LAUNCH` 動作加入 `TAUclampMin=512`（3000 ms；實際約 100–200 ms 即被取消）。結果：Settings 393 ms（＝W）、相機 426 ms（W 402；優化前 490–525）。
  - 優化後功率（`bench3_P3.txt`）：滑動 1795 mW（W 1903、P2 1753）、亮屏靜止 1088、熄屏約 206–213、相機預覽 2870 mW，省電優勢大致保留；`test_camera.py -c` 全過、無 tombstone／avc。
- 結論（暫時）：P 在 UI 滑動流暢度較好（無掉幀、幀時間穩定）、CPU 吞吐較好，且滑動時較省電約 8%（亮屏靜止、熄屏、相機預覽差異在雜訊內）；代價是相機冷啟動慢約 20–25%、Settings 冷啟動慢約 5%。相機功能與各步驟耗時相同。是否採用待決定（需把核心 28 個提交、device 端調度與 power HAL 改動正式化並提交）。可調參數（`ta_uclamp_min`、`prefer_idle`）尚未調校，ederevx 的 Pixel power HAL／task_profiles 也尚未測。
- 還原方式：核心切回 `lineage-24.0` 重編 boot，device 端 git checkout 上述四個檔案後重編 vendor。

