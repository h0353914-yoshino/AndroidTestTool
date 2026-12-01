# Notes 索引

整理日期：2026-12-01。依主題分資料夾；已過期或已結案的移到 `archive/`，部分過期的檔案在開頭加了「【…】」狀態說明。
所有內容都沒有刪除，只有搬移、拆分與補充說明（a17 大檔拆分前後逐位元組比對一致）。

> **注意**：筆記內提到的 `.tmp/...`（log、腳本、映像）是搬移前 `SemcCameraUI/.tmp/` 的內容，目前這個倉庫裡沒有，引用時請先確認檔案是否還在。
> 專案已搬到 `AndroidTestTool/Camera`，暫存目錄改為 `AndroidTestTool/.tmp/`。

狀態圖例：**現行** = 可直接參考；**部分過期** = 檔首有說明哪些段落已過期；**歸檔** = 已結案，僅供回頭查。

## A17/（LineageOS 24.0 / Android 17 bring-up）

| 檔案 | 內容 | 狀態 |
|---|---|---|
| [a17_status.md](A17/a17_status.md) | 略過的項目、待驗證項目、2026-11-17 未完成事項與重開機指令、已解決清單 | 現行（早期字句有過期提醒） |
| [a17_workarounds_2026-11-12.md](A17/a17_workarounds_2026-11-12.md) | 所有暫時／繞過／手動推送解法總表與正式化順序 | 部分過期（2026-11-12 快照） |
| [a17_sched_experiment_2026-11-17.md](A17/a17_sched_experiment_2026-11-17.md) | PELT + uclamp 調度實驗與耗電量測 | 現行（尚無定案） |

## Kernel_4.19/（msm8998 4.19 核心移植與周邊）

| 檔案 | 內容 | 狀態 |
|---|---|---|
| [msm8998_4.4_to_4.19_sony_port_list_2026-10-25.md](Kernel_4.19/msm8998_4.4_to_4.19_sony_port_list_2026-10-25.md) | Sony 4.4 → 4.19 精確移植清單（靜態分析） | 現行（參考清單） |
| [msm8998_4.19_port_analysis_summary_2026-10-25.md](Kernel_4.19/msm8998_4.19_port_analysis_summary_2026-10-25.md) | 移植分析與上機進度（41 節時間線） | 歷史紀錄（檔首有說明） |
| [msm8998_4.19_slow_boot_2026-10-30.md](Kernel_4.19/msm8998_4.19_slow_boot_2026-10-30.md) | UART console 重播 log 導致開機慢，已改為編譯時關閉 | 已落實（映像名稱有矛盾，檔首有說明） |
| [g8342_wifi_4_19_test_log_2026-10-30.md](Kernel_4.19/g8342_wifi_4_19_test_log_2026-10-30.md) | 4.19 WiFi bring-up（ICNSS／WLFW／IPA／modem） | 部分過期（以 10-31 追加段為準） |
| [hotspot_investigation.md](Kernel_4.19/hotspot_investigation.md) | 熱點啟用 WLAN IPA uC 時 SMMU fault 重啟；候選修法為 `ipa_smmu_wlan` 改 bypass | 現行（2026-11-24，調查中） |
| [ufs_tx_lane_bench.md](Kernel_4.19/ufs_tx_lane_bench.md) | UFS 單 TX lane 改前改後功耗與速度 | 現行（2026-11-29） |

## Modem_VoLTE/（行動網路、VoLTE、modem 切換）

| 檔案 | 內容 | 狀態 |
|---|---|---|
| [行動網路底層排查.md](Modem_VoLTE/行動網路底層排查.md) | DIAG／SSR／firmware／RIL 的排查順序總整 | 現行（入口，建議先讀） |
| [poplardcm_modem_diag_log_capture.md](Modem_VoLTE/poplardcm_modem_diag_log_capture.md) | 用 diag 取 modem 日誌與讀寫 EFS | 現行（參考） |
| [g8342_modem_qsr4_log_decode_2026-10-19.md](Modem_VoLTE/g8342_modem_qsr4_log_decode_2026-10-19.md) | QSR4 日誌解碼 | 現行（參考） |
| [701so_lineageos_volte_efs_app_2026-10-18.md](Modem_VoLTE/701so_lineageos_volte_efs_app_2026-10-18.md) | LineageOS 上用 CustomizationSelector 寫 12 個 EFS 啟用 VoLTE | 現行（VoLTE 最新做法） |
| [701so_volte_working_state_2026-10-17.md](Modem_VoLTE/701so_volte_working_state_2026-10-17.md) | A9 原廠系統上 VoLTE 成功時的確定狀態與還原後測試 | 現行 |
| [701so_volte_cht_fix.md](Modem_VoLTE/701so_volte_cht_fix.md) | A9 上啟用中華電信 VoLTE 的配方與二分法 | 部分過期（檔首有說明） |
| [carrier_andsf_comparison.md](Modem_VoLTE/carrier_andsf_comparison.md) | 39 組電信 mbn 的 ANDSF 比對 | 現行（參考） |
| [modem_switch_stock_vs_whatawurst_vs_ours.md](Modem_VoLTE/modem_switch_stock_vs_whatawurst_vs_ours.md) | 原廠 vs OpenCS vs 我們 tree 的 modem 切換比對 | 部分過期（§6–§7） |
| [whatawurst_opencs_analysis.md](Modem_VoLTE/whatawurst_opencs_analysis.md) | OpenCustomizationSelector 分析 | 現行（參考） |
| [g8342_libqdp_apn_type_mask_0xDD_2026-10-20.md](Modem_VoLTE/g8342_libqdp_apn_type_mask_0xDD_2026-10-20.md) | LTE 開機慢 24 秒真因與 libqdp 修補 | 現行（libqdp 原始碼以 `~/lineageos/vendor/sony/libqdp` 為準） |
| [ims_app_java_rebuild_plan.md](Modem_VoLTE/ims_app_java_rebuild_plan.md) | IMS app 從 Java 原始碼重編的交接計畫 | 部分過期（路徑是搬移前的位置） |

## Display/

| 檔案 | 內容 | 狀態 |
|---|---|---|
| [poplardcm_hdr_investigation.md](Display/poplardcm_hdr_investigation.md) | SO-01K HDR 顯示調查（hal_hdr 模式、Virtual PCC） | 部分過期（2026-10-06，後續新發現見檔首） |

## Device_701SO/

| 檔案 | 內容 | 狀態 |
|---|---|---|
| [701so_recovery_magisk_notes.md](Device_701SO/701so_recovery_magisk_notes.md) | recovery 分區（`FOTAKernel`）、Fox 內安裝 Magisk | 現行（§1 已把更正併入正文） |

## archive/（已結案或已過期）

| 檔案 | 為什麼歸檔 |
|---|---|
| [msm8998_4.19_stage1_port_notes_2026-10-25.md](archive/msm8998_4.19_stage1_port_notes_2026-10-25.md) | 「尚未編過」已不成立，4.19 已開到 Android |
| [g8342_red_screen_test_log_2026-10-29.md](archive/g8342_red_screen_test_log_2026-10-29.md) | 紅屏根因已查出（Gamut LUT 64 位元寫入被截斷）並修正 |
| [a17_bringup_diary_2026-11-12.md](archive/a17_bringup_diary_2026-11-12.md) | A17 開機排查日誌，已進到 Setup Wizard |
| [a17_camera_app_sepolicy_decisions_2026-11.md](archive/a17_camera_app_sepolicy_decisions_2026-11.md) | treble labeling 選項已定案（app 留 system、保留 `coredomain`） |
| [a17_libsdmextension_comparison_2026-11-12.md](archive/a17_libsdmextension_comparison_2026-11-12.md) | 結論已出：ederevx 版 libsdmextension 可配對 |
