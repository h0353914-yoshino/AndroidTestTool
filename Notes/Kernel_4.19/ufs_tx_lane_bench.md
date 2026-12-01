# UFS 單 TX lane 改前改後測試（701SO / 4.19.325）

日期：2026-11-29。裝置：701SO（BH904YZF9A），螢幕關閉、wake lock、暫停 USB 充電輸入（`input_suspend=1`）。

## 改動

- `drivers/scsi/ufs/Kconfig`：新增 `SCSI_UFS_RESTRICT_TX_LANES`
- `drivers/scsi/ufs/ufs-qcom.h`：該選項開啟時 `UFS_QCOM_LIMIT_NUM_LANES_TX` 為 1
- `drivers/scsi/ufs/ufs-qcom.c`：該選項開啟時不取得、不啟用 `tx_lane1_sync_clk`（msm8998-v2 DT 本來就沒有這個時脈，實際只有 lane 數限制生效）
- `arch/arm64/configs/sony/yoshino.config`：`CONFIG_SCSI_UFS_RESTRICT_TX_LANES=y`

## 方法

腳本 `.tmp/ufs_bench.sh`，分析 `.tmp/ufs_analyze.py`，原始資料在 `.tmp/ufs_bench/`。
每輪：drop_caches → `dd` 寫 2 GB（bs=1M, conv=fsync）→ drop_caches → `dd` 讀 2 GB；共 5 輪。
每 0.2 秒取樣 `battery/current_now`、`voltage_now`，功率 = 電流 × 電壓。

## 結果（5 輪平均）

| 項目 | 改前 Lane[2,2] | 改後 Lane[2,1] |
|---|---|---|
| 連續寫入速度 | 197 MB/s | 202 MB/s |
| 寫入期間電流 | 369 ± 20 mA | 333 ± 13 mA |
| 寫入期間功率 | 1411 mW | 1277 mW（約 −9.5%） |
| 寫 2 GB 總能量 | 14.7 J | 12.9 J（約 −12%） |
| 連續讀取速度 | 513 MB/s | 514 MB/s |
| 讀取期間功率 | 1266 mW | 1327 mW（差異在雜訊內） |

`power_mode` 改前 `Lane[2,2]`，改後 `Lane[2,1]`，`err_count` 皆為 0。

## 限制

- 只各測一次開機、各 5 輪；兩次測試之間有重開機，背景負載與溫度不完全相同。
- 閒置基準不可用（改前讀到 −1 mA，改後 141 mA），所以只比較寫入／讀取期間的絕對值，沒有扣除閒置。
- 寫入電流差約 36 mA，標準差 13–20 mA，方向一致但不算大差距。
- 沒有測待機耗電（UFS 閒置時進 hibern8，預期無差別）、也沒測小檔隨機寫入。
