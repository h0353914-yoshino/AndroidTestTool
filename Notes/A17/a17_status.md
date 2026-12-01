# a17 代辦事項

> **整理說明（2026-12-01）**：原「a17代辦事項.md」（875 行）已依主題拆分，內文未改動。本檔包含原檔開頭的「略過了什麼／可能有什麼問題要驗證」、2026-11-17 的未完成事項與重開機指令，以及「已解決」。
> 其他部分：[非正規解法總表](a17_workarounds_2026-11-12.md)、[調度策略實驗](a17_sched_experiment_2026-11-17.md)、[開機排查日誌](../archive/a17_bringup_diary_2026-11-12.md)、[相機 app sepolicy 決策](../archive/a17_camera_app_sepolicy_decisions_2026-11.md)、[libsdmextension 比對](../archive/a17_libsdmextension_comparison_2026-11-12.md)。
>
> **過期提醒**：下方「尚未編譯驗證」一類字句是最早期（編譯成功前）寫的。2026-11-17 整包 `m` 已成功、刷入 vendor 後後鏡頭 `test_camera.py -c` 全部通過（見檔尾「已解決」）。前鏡頭未測試等項目則是 2026-11-17 當時的狀態。

## 略過了什麼

- **`vendor/lineage/config/device_framework_matrix.xml`**：從 `DEVICE_FRAMEWORK_COMPATIBILITY_MATRIX_FILE` 移除（A17 的 vendor/lineage 中不存在）。LineageOS 的 HAL 宣告不再被檢查。
- **`disable_configstore`**：從 `yoshino.mk` 的 PRODUCT_PACKAGES 移除（A17 樹中沒有此模組）。
- **Sony 預編譯 `libsdmcore`、`libsdmutils`**：移除，改由原始碼版提供。`libsdm-color`、`libsdm-diag`、`libsdm-disp-vndapis`、`libsdmextension` 仍是 Sony blob（樹中沒有原始碼）。
- **`libcammw_util` 的 `private_handle_t` 呼叫**：改為 commonsys-intf 的 11 參數建構子，producer/consumer usage 合併為單一 `usage`（0x3b），consumer usage 被丟棄。

## 可能有什麼問題要驗證

- **相機**：
  - **前鏡頭尚未測試。**
  - `private_handle_t` 的 usage 欄位位置與 A15 不同，可能再次出現全綠或畫面錯位；若相機崩潰或預覽／拍照異常，先檢查 `shmem.cpp` 這一段。
- **Light / HDR**：
  - Sony 的 HDR、Sunlight、boost 功能會失效。
  - 通用 AIDL light HAL 只處理 LED 與背光，不含 IExtLight 的功能。
- **顯示**：
  - 原本 Sony blob 的 HDR、亮度相關行為，改用原始碼版 `libsdmcore` / `libsdmutils` 後可能改變。
  - `display_intf_headers` 只來自 commonsys-intf（QSSI），`lineage-24.0-caf-msm8998` 內容為 sdm660 display + 兩個提交（HWC 2.3、libion）。
  - 這兩個提交有手動解衝突，尚未編譯驗證。
- **音訊**：`sdm660/audio`（fork `lineage-24.0-msm8998-4.19`）已取代 msm8998 audio 的排除，需實機確認音訊。
- **QSSI**：`TARGET_ENFORCES_QSSI` 會改變 display、audio、data-ipa 的 Soong 設定，尚未驗證對其他模組的影響。
- **HAL 宣告**：移除 `device_framework_matrix.xml` 後，LineageOS 提供的 HAL 宣告不再被檢查，可能有缺漏。
- 顯示、音訊、NFC、閃光燈的完整流程仍未驗證。


## 2026-11-17 未完成事項

- 前鏡頭未測試（測試腳本沒有切換前鏡頭的流程）。
- `vendor/sony/yoshino-common` 與 `vendor/sony/poplar` 的提取結果尚未與 device 端一起提交（依指示，最後一起提交）。
- `device/sony/yoshino-common` 仍有別人未提交的 `BoardConfigCommon.mk`、`overlay/.../config.xml`、`yoshino.mk`，不在本次提交範圍。
- `system.img` 未刷：`framework_compatibility_matrix.xml` 的 light 條目移除只存在於 system，目前是可選條目，不影響開機；若要完全一致，需另外刷 system。
- `init.qcom.rc` 的 allocator 行狀態不明（見 2026-11-12 段落的註記）；`yoshino.mk` 的 libperfmgr 命名空間尚未提交。

## 2026-11-17 重開機指令（刷機用）

- 系統（Android 已開機）：`adb reboot bootloader`
- Recovery 中：`adb reboot fastboot`（`adb reboot bootloader` 會被覆寫成 FOTA 又回到 recovery，不要用）
- 第一次進 fastboot 約需 20–90 秒，輪詢時要耐心。

## 已解決

### 2026-11-17

- AIDL 通用 light HAL（`android.hardware.light-service.lineage`）：已在 `yoshino.mk`，裝置上存在 `/vendor/bin/hw/android.hardware.light-service.lineage`。
- Sony light@1.0 HAL（`vendor.semc.hardware.light@1.0` / `IExtLight`）移除：模組、PRODUCT_PACKAGES、manifest、framework compatibility matrix 宣告、提取條目與 blob 檔案（提交 `c8240952`；`vendor/sony/yoshino-common` 的模組與檔案待與 vendor 一起提交）。刷入後 logcat 無 `CANNOT LINK`。
- `libcameralight` 的 ELF 檢查：`proprietary-files.txt` 加 `;DISABLE_CHECKELF`（提交 `c8240952`），產生 `check_elf_files: false`；手加的 `allow_undefined_symbols: true` 已移除。`DT_NEEDED` 不含 light 函式庫；`IExtLight::getService` 的 JUMP_SLOT 已由 `binary_regex_replace` 清除，載入不受影響。
- `camera.msm8998.so` 移除（提交 `45709904`）：監控確認只載入 `camera.qcom.so`；原本的 `android.frameworks.displayservice@1.0` 依賴問題一併消失。
- secd SIGABRT（stack corruption，HMAC_CTX ABI 不符）：改連 `libcrypto-v33.so`（提交 `d0f7f501`），刷入後 0 tombstone。
- camera provider `CANNOT LINK … vendor.semc.hardware.light@1.0`：隨 light HAL 移除解決。
- provider Scudo 崩潰（handle 雙重釋放）：cacao `3dcdd04`，連跑 10 輪驗證（6/6、6/6 通過）。
- 整包 `m` 成功（`BUILD_EXIT=0`，log：`.tmp/full_build5.log`）。
- 刷入 vendor（只刷 vendor，`fastboot flash vendor`）後：開機正常，後鏡頭 `test_camera.py -c` 全部通過（`.tmp/flash_test.log`）。
- 提交歷史整理：`3d09210c` 併入 `25109bb2`，現為 `c8240952`（主旨改為 Drop light HAL and record libcameralight.so sha1）；備份分支 `backup/before-fold-3d09210c` 可在確認後刪除。
- 除錯用的 `init.debug_logcat.rc` 已不在 repo；product.prop 的 `persist.sys.usb.config=adb` 已移除。
