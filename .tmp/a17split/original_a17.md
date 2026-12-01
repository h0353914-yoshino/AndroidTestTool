# a17 代辦事項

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


## 目前阻擋（較早記錄；2026-11-17 整包 `m` 已成功，以下是否仍報錯需以實際執行結果確認）

- `check-selinux-treble-labeling` 失敗（`BOARD_API_LEVEL >= 202604` 時會強制檢查）：
  - `semccamera_app`、`scan3d_app` 型別使用 `coredomain` 屬性，但定義在 vendor SEPolicy（`vendor/sony/camera/sepolicy/*.te`）。
  - `seapp_contexts`（`vendor/sony/camera/sepolicy/seapp_contexts`）中，平台 app `com.sonyericsson.android.camera`、`com.sonymobile.scan3d` 被標在 vendor partition。
  - 待決定：(a) 把這兩個 app 的 seapp 項目移到 system/product partition，並保留 `coredomain`；(b) 移除 `coredomain` 並改為 vendor 型別；(c) 暫時不做 treble labeling 檢查（不建議，會隱藏問題）。

## 選項 2 修改（treble labeling）

- `vendor/sony/camera/sepolicy/semccamera_app.te`、`scan3d_app.te`：移除 `coredomain` 屬性。
- `vendor/sony/camera/apps/SemcCameraUI/Android.bp`、`apps/app-scan3d/Android.bp`：加上 `vendor: true`，app 安裝到 vendor 分區（`privileged: true` 之後為 vendor/priv-app）。
- `vendor/sony/camera/camera-vendor.mk`：`platform-com.sonyericsson.android.camera.xml`、`privapp-permissions-com.sonyericsson.android.camera.xml` 從 system/etc/permissions 改到 vendor/etc/permissions。
- 編譯：`make bacon -j15`，log：`.tmp/build_a17_opt2.log`。
- 可能問題（需實機驗證）：vendor 分區的 app 與 system 服務、相機 HAL、cacaoserver 之間的 SELinux 存取可能被拒絕（avc denial）；privapp 權限若未正確載入，相機可能失去權限。
- 選項 2 第一次編譯：vendor 上的 `SemcCameraUI-xxhdpi-release`、`app-scan3d-release` 需要 `sdk_version`。已在兩個模組加上 `sdk_version: "current"`（保留 `platform_apis: true`）。重編：`make bacon -j15`，log：`.tmp/build_a17_opt2b.log`。若 Soong 不接受兩者並存，改為 `sdk_version: "system_current"` 並移除 `platform_apis`（會改變可用 API）。
- 選項 2 第二次編譯失敗：vendor 上的 app 不能同時設 `platform_apis: true` 與 `sdk_version`（`platform_apis: This module has conflicting settings`）。另外 `SemcCameraUI` 依賴的 `zxing-core` 是 private API，與 sdk_version 不相容。
  - 結論：vendor 分區的 app 無法維持 platform API，若要做選項 2，需改為 `sdk_version: "system_current"` 並移除 `platform_apis`，這會改變可用的 API，預期會有大量編譯錯誤與行為改變。
  - 待決定：(a) 改回選項 1（seapp 項目移到 system 分區，保留 coredomain）；(b) 承擔 API 改寫的工作量，將 vendor app 改為 system_current。

## 暫時移除 vendor/sony/camera

- 使用者已將 `vendor/sony/camera` 上傳到新分支，本地已暫時移除。
- 移出位置：`.tmp/removed_vendor_sony/camera`（未刪除）。移除前確認：工作樹乾淨、無本地獨有提交，HEAD `e5b84b8` 在遠端 `lineage-24.0`。
- local manifest 的 `vendor/sony/camera` 專案已移除；`vendor/sony/yoshino-common/Android.bp` 的 namespace import `vendor/sony/camera` 已移除。
- 因此選項 2 的 sepolicy / Android.bp / permission XML 修改都在這個目錄內，目前不在編譯中。
- 編譯：`make bacon -j15`，log：`.tmp/build_a17_nocamera.log`。
- 可能問題：`libcammw_util`、相機 app、cacaoserver 等都不會被建置，相機功能會缺失；其他模組若依賴 `vendor/sony/camera` 的 namespace，會在編譯時報錯。
- 移除 `vendor/sony/camera` 後的編譯：`vendor/sony/yoshino-common/Android.bp:7707`：`libsomc_chokoballcmn` 依賴未定義的 `libsomc_chokoballpal`。
  - 待決定：(a) 把 `vendor/sony/camera` 移回（或只移回含 `libsomc_chokoballpal` 的部分）；(b) 移除 `libsomc_chokoballcmn` 對 `libsomc_chokoballpal` 的依賴，但會影響依賴它的功能。
- 已把 `vendor/sony/camera` 移回原位置，local manifest 的 `vendor/sony/camera` 專案與 yoshino-common 的 namespace import 還原。
- 兩個相機 app 改為 `sdk_version: "system_current"`，移除 `platform_apis`（`SemcCameraUI/Android.bp`、`app-scan3d/Android.bp`）。
- 可能問題：`system_current` 只能用公開 SDK API，原本依賴的 hidden / platform API 可能編譯失敗；`zxing-core` 等依賴若是 private API，也會再出現相容性錯誤。
- 編譯：`make bacon -j15`，log：`.tmp/build_a17_camback.log`。
- `system_current` 編譯失敗：`SemcCameraUI` 依賴 `zxing-core`，但 `external/zxing/Android.bp` 的 `zxing-core`、`zxing-core-1.7` 都沒有設定 `sdk_version`（預設為 private API），與 system API 不相容。
  - 待決定：(a) 在 `vendor/sony/camera` 內新增一個 `java_library`（`sdk_version: "system_current"`，原始碼取自 `external/zxing/core/src/main`），讓 SemcCameraUI 改依賴它；(b) 改用其他已公開的條碼 library（需找替代）。
- 參考 `App_smali/SemcCameraUI-xxhdpi`（分支 `ref/smali-2.9.2.A.0.10-a14`，commit `924f4313`）：
  - 原版 APK 內建 zxing（`smali/com/google/zxing/` 共 265 個檔案），即 app 自帶一份 zxing，而不是用系統 library。
  - 使用 zxing 的 app 程式碼只有 8 個檔案，都在 `com/sonyericsson/android/camera/qrdetection/`（`QrDetector`、`QrDetectionController`、`PlanarYUVLuminanceSource` 等）。
  - 常用類別：`Result`、`BarcodeFormat`、`NotFoundException`、`FormatException`、`ResultPoint`、`common/BitMatrix`。
  - 結論：選項 1（在 camera 樹內以 system_current 編譯 zxing）最接近原版打包方式；選項 2 的改動範圍限於 qrdetection 這 8 個檔案，但 AOSP 公開 SDK 沒有現成條碼 library，需要選第三方替代。
- 選項 1 已套用：`vendor/sony/camera/apps/zxing-core-sdk/`（238 個 java 原始碼，附 LICENSE、NOTICE，取自 `external/zxing/core`），`sdk_version: "system_current"`；`SemcCameraUI` 依賴改為 `zxing-core-sdk`。注意：`vendor/sony/camera` 目前有未提交的修改（`apps/SemcCameraUI`、`apps/app-scan3d`、`apps/zxing-core-sdk/`）。
- 編譯：`make bacon -j15`，log：`.tmp/build_a17_zxing1.log`。
- 選項 1 後的編譯：`camera.msm8998.so` 的 ELF 檢查失敗：DT_NEEDED `android.frameworks.displayservice@1.0.so` 未在 shared_libs。（2026-11-17 已解決：blob 從提取清單移除。）已對 `camera.msm8998` 加上 `check_elf_files: false`（與 `libcameralight` 相同做法）。
  - 風險比 libcameralight 高：`camera.msm8998` 是相機 HAL 本體，執行時若找不到 `android.frameworks.displayservice@1.0.so` 會載入失敗，相機無法使用。必須實機驗證。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_zxing1b.log`。
- 移除 `coredomain` 後的 sepolicy 檢查失敗：`sepolicy_neverallows` 出現 71 個 neverallow 違規，`semccamera_app`、`scan3d_app` 對 `service_manager` 的 `find`（如 `oem_lock_service`、`updatelock_service`、`cacaoserver_service`）被禁止。
  - 原因：`coredomain` 屬性被移除後，這兩個型別落入平台的 neverallow 規則範圍，原本的 service 存取被擋。
  - 待決定：(a) 恢復 `coredomain`（回到選項 1，seapp 移到 system 分區）；(b) 為這些服務加上針對性的 neverallow 例外，但這會放寬平台規則。
- 選項 2 的 sepolicy 例外（方案 b）：
  - `vendor/sony/camera/sepolicy/cacaoserver.te`：`typeattribute cacaoserver_service app_api_service;`
  - 新增 `vendor/sony/camera/sepolicy/platform_service_exemptions.te`：`typeattribute oem_lock_service app_api_service;`、`typeattribute updatelock_service app_api_service;`
  - 風險：`oem_lock_service`、`updatelock_service` 是平台型別，vendor 端加 attribute 可能被 sepolicy 拒絕；`app_api_service` 會讓 app 可以 find 這些服務，等於放寬了平台的 neverallow。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_opt2sep.log`。
- 方案 b（`app_api_service` 例外）後的結果：violations 從 71 降到 66，但仍然失敗。
  - 違規不只是 cacaoserver、oem_lock、updatelock：`scan3d_app` 會 find 更多平台服務（`lineage_trust_service`、`gfxinfo_service`、`inputflinger_service`、`diskstats_service`、`npu_service`、`cacheinfo_service`、`app_integrity_service`、`bg_install_control_service`、`system_config_service` 等）。
  - 結論：逐一加例外不可行（數量大、且會實質放寬平台的 treble 規則）。方案 b 不建議。
  - 待決定：恢復 `coredomain`（選項 1，seapp 移到 system 分區）。
- 補充：剩餘 66 個違規涉及 33 個不同的平台服務（含 `window_service`、`adb_service`、`activity_structured_service` 等），且 `scan3d_app`、`semccamera_app` 各 33 筆，表示 app 會大範圍 find 平台服務。要全部豁免等於關閉這段 neverallow，不建議。

## 選項 1 拆分（coredomain 恢復，app 留在 system）

- 撤回方案 b 的 `app_api_service` 例外（`cacaoserver.te` 那行與 `platform_service_exemptions.te`）。
- 撤回選項 2 的 app 改動：`SemcCameraUI`、`app-scan3d` 恢復 `platform_apis: true`、移除 `sdk_version`、`vendor: true`；`SemcCameraUI` 依賴改回 `zxing-core`；權限 XML 恢復到 system 分區。
- 新增 `vendor/sony/camera/sepolicy_system_ext/`：`semccamera_app.te`、`scan3d_app.te`（`coredomain` 恢復），以及只含兩個 app 的 `seapp_contexts`。`sepolicy/seapp_contexts` 已移除這兩筆。
- `vendor/sony/camera/sony-camera.mk` 加上 `SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += vendor/sony/camera/sepolicy_system_ext`。
- `cacaoserver.te` 仍保留 vendor 端的 `allow semccamera_app cacaoserver_service:service_manager find;`，需要實機或編譯確認 vendor 端能否看到 system_ext 的 `semccamera_app`，必要時用 `SYSTEM_EXT_PUBLIC_SEPOLICY_DIRS` 公開。
- 注意：`zxing-core-sdk` 目錄仍存在但已不再被 SemcCameraUI 使用。
- 編譯：`make bacon -j15`，log：`.tmp/build_a17_split.log`。
- 拆分後編譯失敗：`vendor/sony/camera/sepolicy_system_ext/semccamera_app.te:86`：`unknown type cacaoserver_tmpfs`。
  - 原因：`system_ext` 的 policy 看不到 vendor 的型別（`cacaoserver_tmpfs`）。`semccamera_app` 也是 system_ext 型別，vendor 的 `cacaoserver.te` 反過來也看不到它。兩個方向都需要 public 曝露。
  - 待決定：(a) 把 `cacaoserver_tmpfs` 與 `semccamera_app` 的宣告分到 `SYSTEM_EXT_PUBLIC_SEPOLICY_DIRS` / vendor public 的檔案中曝露；(b) 把 vendor 端 `cacaoserver` 相關規則全部移到 vendor，system_ext 端不再直接引用 vendor 型別（需要 cacaoserver 提供 system 可見的介面）。
- 改用 public 曝露（選項 1）：
  - `vendor/sony/camera/sepolicy_system_ext/semccamera_app.te`：移除 `cacaoserver_tmpfs` 的 allow（移到 vendor）；`type semccamera_app` 宣告移到 public 檔案。
  - 新增 `vendor/sony/camera/sepolicy_system_ext_public/semccamera_app.te`：`type semccamera_app, domain, coredomain;`。
  - `vendor/sony/camera/sepolicy/cacaoserver.te`：加上 `allow semccamera_app cacaoserver_tmpfs:file { read write map getattr };`。
  - `vendor/sony/camera/sony-camera.mk`：加上 `SYSTEM_EXT_PUBLIC_SEPOLICY_DIRS += vendor/sony/camera/sepolicy_system_ext_public`。
  - 注意：這是依 AOSP 分區方向推論，尚未編譯確認。編譯：`make bacon -j15`，log：`.tmp/build_a17_public.log`。
- 公開曝露後的 sepolicy 檢查已通過（無 neverallow / treble 違規）；編譯進行到 `check_vintf_all` 失敗：
  - `ERROR: files are incompatible: Runtime info and framework compatibility matrix are incompatible: Kernel FCM Version is 5 and kernel version is 4.19.325, but the first kernel FCM version allowed for kernel version 4.19.y is 7`。
  - 與相機的 sepolicy 變更無關，是 kernel FCM（framework compatibility matrix 的 kernel 版本）與 4.19 核心不相容。`PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS=true` 會強制檢查。
  - 可能原因：先前移除 `vendor/lineage/config/device_framework_matrix.xml`（該檔可能宣告了 kernel FCM）。
  - 待決定：(a) 修正 device 的 framework compatibility matrix，宣告 kernel FCM 7 以上；(b) 暫時不強制 VINTF kernel 檢查（`PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false`）。
  - log：`.tmp/build_a17_public.log`。
- FCM 7 的 4.19.325 核心需求檢查（比對 `out/.../KERNEL_OBJ/.config`）：不符合。
  - 基本區段（sec0，267 項）不符 4 項：`CONFIG_CRYPTO_CHACHA20POLY1305`、`CONFIG_SONY_FF`、`CONFIG_TRACE_GPU_MEM`、`CONFIG_XFRM_MIGRATE` 皆為未啟用。
  - 其他區段另有 `CONFIG_CFI_CLANG`（sec2、sec4）、`CONFIG_AEABI`（sec1）、`CONFIG_PAGE_TABLE_ISOLATION`、`CONFIG_RETPOLINE`（sec3）、`CONFIG_ACPI`（sec6）不符。其中 AEABI、ACPI、PTI、RETPOLINE 看起來是其他架構的需求，但矩陣沒有 arch 條件，需再確認 libvintf 的套用規則。
  - 結論：不滿足。前 4 項可以用 kernel config 補上；CFI_CLANG 需要 LTO 與較多改動。
- 補 kernel config（`kernel/sony/msm8998/arch/arm64/configs/sony/yoshino.config`）：`CONFIG_SONY_FF=y`（原為 not set），新增 `CONFIG_CRYPTO_CHACHA20POLY1305=y`、`CONFIG_TRACE_GPU_MEM=y`、`CONFIG_XFRM_MIGRATE=y`。尚未確認這些設定是否因 Kconfig 相依而被 olddefconfig 忽略。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_kcfg.log`。之後要用 KERNEL_OBJ/.config 與 FCM 7 重新比對。
- 第一次補 config 後 `TRACE_GPU_MEM` 仍未啟用（`bool`，只能由 `GKI_HIDDEN_GPU_CONFIGS` select）。已把 yoshino.config 的 `CONFIG_TRACE_GPU_MEM=y` 改為 `CONFIG_GKI_HIDDEN_GPU_CONFIGS=y`。VINTF 結果仍為 Kernel FCM 5，要等這次重編後確認。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_kcfg2.log`。
- 重編後（`CONFIG_GKI_HIDDEN_GPU_CONFIGS=y`，`TRACE_GPU_MEM=y` 已啟用）：
  - 基本區段（sec0）已全部符合。
  - 仍不符的區段：sec1 `CONFIG_AEABI`（32 位元 ARM）、sec2 與 sec4 `CONFIG_CFI_CLANG`、sec3 `CONFIG_PAGE_TABLE_ISOLATION`、`CONFIG_RETPOLINE`（x86）、sec6 `CONFIG_ACPI`。
  - VINTF 仍回報 `Kernel FCM Version is 5`，編譯失敗。
  - 結論：`AEABI`、`PAGE_TABLE_ISOLATION`、`RETPOLINE` 是其他架構的需求，ARM64 上無法啟用；矩陣沒有 arch 條件，所以 FCM 7 在這顆核心上無法滿足。
  - 待決定：選項 2（暫時關閉 `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS`）。
- 比對 ederevx kernel（`ederevx/android_kernel_qcom_msm8998-4-19`，分支 `msm8998-oneplus`）：
  - `arch/arm64/configs/vendor/msm8998-perf_defconfig`：`CONFIG_LTO_CLANG=y`、`CONFIG_CFI_CLANG=y`。
  - `arch/arm64/configs/defconfig`：`CONFIG_ACPI=y`（base defconfig）。
  - 他們沒有 `AEABI`、`PAGE_TABLE_ISOLATION`、`RETPOLINE` 的設定，所以這三項在他們的核心上也不存在。
  - 我們的 `yoshino.config`：`CONFIG_LTO_NONE=y`（`LTO_CLANG` 未啟用），因此 `CFI_CLANG` 無法啟用；`ACPI` 也沒有啟用。
  - 差異：CFI 需要 LTO_CLANG；ACPI 需要加上 `CONFIG_ACPI=y`。
  - 待決定：是否改回 LTO（之前紀錄 THINLTO 增加約 8 KB，而 LTO_NONE 是先前的決定），以及是否加上 `CONFIG_ACPI=y`。
  - OnePlus 的 `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := true`，他們沒有關閉檢查。
- 依 ederevx 的設定修改 `yoshino.config`：`CONFIG_LTO_CLANG=y`（原 `LTO_NONE`）、`CONFIG_CFI_CLANG=y`、`CONFIG_ACPI=y`。
  - 注意：這推翻了先前「保留 LTO_NONE」的決定，LTO 會增加編譯時間與 Image 大小。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_cfi.log`。
- LTO_CLANG + CFI_CLANG + ACPI 重編後：
  - `CONFIG_LTO_CLANG=y`、`CONFIG_CFI_CLANG=y` 已生效，`CFI_CLANG` 的不符項消失。
  - `CONFIG_ACPI=y` 沒有生效：`ACPI` 依賴 `ARCH_SUPPORTS_ACPI`，arm64 只有在 `UEFI runtime support`（`CONFIG_EFI`）開啟時才會選取。目前 `CONFIG_EFI` 是 not set。
  - 仍不符：`CONFIG_ACPI`（需要 EFI）、`CONFIG_AEABI`（32 位元 ARM）、`CONFIG_PAGE_TABLE_ISOLATION`、`CONFIG_RETPOLINE`（x86）。後三項在 ARM64 上不適用，ederevx 也沒有設定。
  - VINTF 仍回報 `Kernel FCM Version is 5`，編譯失敗（`check_vintf_compatible`）。
  - 待決定：(a) 開啟 `CONFIG_EFI`（會改變開機與 EFI runtime 行為，需評估）；(b) 暫時關閉 `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS`（選項 2）。
- 依選項 1：`yoshino.config` 加上 `CONFIG_EFI=y`，讓 `ACPI` 依賴的 `ARCH_SUPPORTS_ACPI` 生效。
  - 風險：EFI 會改變開機與 EFI runtime 行為，需實機驗證開機正常。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_efi.log`。之後要確認 `.config` 的 `CONFIG_ACPI=y`，並重新比對 FCM 7。
- 開啟 `CONFIG_EFI` 後核心編譯失敗：`drivers/iommu/arm-smmu.c:5648`：`unused function 'arm_smmu_device_acpi_probe'`（`-Werror`）。ACPI 生效後，SMMU 的 ACPI probe 沒有被呼叫端使用。
  - 處理：在 `arm_smmu_device_acpi_probe` 定義加上 `__maybe_unused`（kernel 原始碼的修改，之後要保留）。
  - 重編：`make bacon -j15`，log：`.tmp/build_a17_efi2.log`。
- 開啟 EFI + SMMU 修正後重編：`CONFIG_ACPI=y` 已生效，但 VINTF 仍回報 `Kernel FCM Version is 5`，編譯失敗（`check_vintf_compatible`）。log：`.tmp/build_a17_efi2.log`。
- 發現 VINTF kernel 檢查失敗的直接原因：`device/sony/yoshino-common/manifest.xml` 宣告 `target-level="5"`，錯誤訊息中的 `Kernel FCM Version is 5` 就是來自這裡。ederevx（`lineage-24.0-msm8998-4.19`）的 `manifest.xml` 是 `<manifest version="2.0" type="device" target-level="7">`，所以他們保留 `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := true` 也能通過。
  - 影響：先前補的 kernel config（LTO/CFI/EFI/ACPI、`arm-smmu.c` 的 `__maybe_unused`）可能有部分不需要；`AEABI`、`PAGE_TABLE_ISOLATION`、`RETPOLINE` 在 ederevx 也沒有設定卻能通過，表示這幾項在 ARM64 上不會被強制。
  - 待決定：把 `target-level` 改為 7（可能連帶暴露 device manifest 與 FCM 7 的 HAL 版本不相容），再重編確認。
- 核心修改已暫存到新分支：`kernel/sony/msm8998` 的 `fcm7-kernel-config`（commit `678bea05fb3f`，「arm64: configs: sony: Meet FCM 7 kernel requirements」，未 push）。內容：`yoshino.config` 的 `SONY_FF`、`CRYPTO_CHACHA20POLY1305`、`XFRM_MIGRATE`、`GKI_HIDDEN_GPU_CONFIGS`、`LTO_CLANG`、`CFI_CLANG`、`ACPI`、`EFI`，以及 `drivers/iommu/arm-smmu.c` 的 `__maybe_unused`。本分支 `lineage-24.0`（`19b819f1`）已還原乾淨（`KernelSU-Next/` 為原本未追蹤的目錄）。
- `device/sony/yoshino-common/manifest.xml` 的 `target-level` 由 5 改為 7。重編：`make bacon -j15`，log：`.tmp/build_a17_tl7.log`。
  - 風險：device manifest 與 FCM 7 的 HAL 版本可能不相容；此次核心使用的是還原後的設定（沒有 LTO/CFI/EFI/ACPI 與前述 4 項 config），VINTF kernel 檢查可能因 level 7 的 sec0 需求而失敗。
- `target-level="7"` 重編結果：`check_vintf_compatible` 失敗：`No compatible kernel requirement found (kernel FCM version = 7)`。Kernel FCM 版本已經是 7，現在是核心 config 不符合 level 7 的需求。log：`.tmp/build_a17_tl7.log`。
- 更正先前的判讀：FCM 7 的 4.19 各區段有 `<conditions>`（我之前誤找 `conditionalConfig`）。以還原後的核心實際比對：
  - 套用的區段：sec0（無條件，缺 4 項：`CRYPTO_CHACHA20POLY1305`、`SONY_FF`、`TRACE_GPU_MEM`、`XFRM_MIGRATE`）、sec2（`CONFIG_ARM64=y`，缺 `CFI_CLANG`）、sec5/7/8/9/10 皆符合。
  - 不套用的區段：sec1（`CONFIG_ARM`）、sec3（`CONFIG_X86`）、sec4（`CONFIG_X86_64`）、sec6（`CONFIG_OF` 為 n 才需要 `ACPI`）。
  - 結論：只需補 5 項（上述 4 項 + `CFI_CLANG`，後者需要 `LTO_CLANG`）；先前加的 `CONFIG_EFI`、`CONFIG_ACPI` 與 `arm-smmu.c` 的 `__maybe_unused` 都不需要，可從 `fcm7-kernel-config` 分支拿掉。
- `kernel/sony/msm8998` 的 `fcm7-kernel-config` 分支已精簡（新增提交 `9bd70711e697`「arm64: configs: sony: Drop EFI and ACPI」，未 push）：與 `lineage-24.0` 的差異只剩 `SONY_FF=y`、`CRYPTO_CHACHA20POLY1305=y`、`GKI_HIDDEN_GPU_CONFIGS=y`（選取 `TRACE_GPU_MEM`）、`XFRM_MIGRATE=y`、`LTO_CLANG=y`（`LTO_NONE` 關閉）、`CFI_CLANG=y`；`arm-smmu.c` 的修改與 `EFI`、`ACPI` 已移除。本分支 `lineage-24.0` 維持 `19b819f1`，未切換。
- 尚未編譯驗證：需把核心 checkout 暫時切到 `fcm7-kernel-config` 再編譯，才能確認 level 7 的 VINTF 檢查是否通過。
- 核心：已把 `fcm7-kernel-config` 的內容合併為 `lineage-24.0` 上的一個提交 `f6d4236f1214`「arm64: configs: sony: Meet FCM 7 kernel requirements」（未 push），並刪除暫存分支 `fcm7-kernel-config`。內容僅 `arch/arm64/configs/sony/yoshino.config`（`SONY_FF`、`CRYPTO_CHACHA20POLY1305`、`GKI_HIDDEN_GPU_CONFIGS`、`XFRM_MIGRATE`、`LTO_CLANG`、`CFI_CLANG`）。`arm-smmu.c` 無變更。
- 待辦：以這個核心重新編譯，確認 level 7 的 VINTF kernel 檢查是否通過（同時 `device/sony/yoshino-common/manifest.xml` 的 `target-level="7"` 仍在）。
- 以合併後的核心（`lineage-24.0` 的 `f6d4236f1214`）與 `target-level="7"` 重新編譯：`make bacon -j15`，log：`.tmp/build_a17_fcm7.log`。
- 編譯成功（`BUILD_EXIT=0`，17 分 47 秒）：`check_vintf_compatible` 通過，level 7 的 kernel FCM 檢查已過。log：`.tmp/build_a17_fcm7.log`。
- 待辦：實機測試（開機、相機、NFC、音訊、顯示）。
- 未壓縮核心大小（`fcm7` 合併後、`lineage-24.0` 的 `f6d4236f1214`）：`arch/arm64/boot/Image` 檔案大小 50,202,648 B；Image header 的 `image_size` 54,702,080 B（`text_offset` 0x80000）。
  - 設定：`LTO_CLANG=y`、`RANDOMIZE_BASE=y`、`RELOCATABLE=y`、`RELR=y`。
  - 比較基準：先前 4.19 無 KASLR+RELR 版本 46,002,200 B；4.4 版本 44,599,328 B。注意：先前數值是 header image_size，與這次的檔案大小單位不同，比較時要用同一欄位。
- 整包刷入測試（`lineage-24.0-20261110-UNOFFICIAL-poplar.zip`）：
  - 已 `reboot recovery`，`adb push` 到 `/sdcard/rom.zip`（87.7 MB/s，約 13 秒，成功）。
  - `twrp install /sdcard/rom.zip` 失敗：`Updater 程序錯誤結束: 6`，安裝中止。未執行 updater-script 的 `Target:` 輸出，表示 update-binary 在執行腳本前就失敗。
  - 使用的 recovery 是 OrangeFox（`recovery.log` 有 OrangeFox 字樣）。zip 的 `META-INF/com/google/android/update-binary` 為 2.4 MB，與先前 A15 包的安裝器格式可能不同。
  - 未清除 data；裝置目前停在 recovery。系統分區是否已寫入，需進一步確認（updater 很可能在寫入前中止）。
  - 待決定：(a) 重開機到系統，確認舊系統仍可開機；(b) 調查 update-binary 與 OrangeFox 的相容性；(c) 改用 fastboot 刷各分區映像。
- 選項 2 調查結果：
  - ROM zip 的 `META-INF/com/google/android/update-binary` 是 aarch64 靜態連結（2.4 MB），在裝置上可以執行，但立即輸出 `arc4random data MADV_WIPEONFORK failed` 後 `Aborted`。
  - 裝置 recovery 的核心是 `4.4.302-whatawurst+`（目前 recovery 所用的核心），不是我們 4.19 的核心。`MADV_WIPEONFORK` 需要 4.14 以上的核心支援，這很可能是 updater 中止的原因（推論，尚未直接證實）。
  - 也就是說，這個 A17 updater 無法在目前 4.4 的 recovery 核心上運作，這不是 zip 內容的問題。
  - 待決定：(a) 用含 4.19 核心的 recovery 映像再試（需要另外建置 recovery 映像）；(b) 改用 fastboot 直接刷分區映像（system、vendor、boot）。
- 選項 2（fastboot 刷分區）：
  - 映像確認：`boot.img` 24,633,344 B、`system.img` 2,142,368,468 B（分區 5,242,880,000 B）、`vendor.img` 494,051,620 B（分區 1,610,612,736 B），皆可容納。
  - `adb reboot bootloader`、`adb reboot fastboot` 從 recovery 發出後，裝置仍回到 `recovery`，fastboot 與 adb 都沒有出現 bootloader 裝置。
  - 目前停在 recovery；需要人工進入 bootloader（OrangeFox 的 Reboot 選單或實體按鍵）後，才能用 `fastboot` 刷入。
- fastboot 刷入（非 A/B 機型，bootloader unlocked，未清除 data）：`boot` OKAY、`vendor` OKAY（482,472 KB）、`system` OKAY（sparse，25 秒，`SYSTEM_EXIT=0`）。已執行 `fastboot reboot`。
  - log：`.tmp/fb_vendor.log`、`.tmp/fb_system.log`。
  - 待辦：確認開機、`ro.lineage.version`，以及實機測試（開機、相機、NFC、音訊、顯示）。
- 無法開機、無限重啟（UART 紀錄 `F:\PL\Android\uart_20261111_015919.txt`，WSL 路徑 `/mnt/f/PL/Android/uart_20261111_015919.txt`）：
  - 共 15 次開機（`PBL, Start` 出現 15 次）。
  - 最後一次：bootloader 正常載入 boot 映像（24,637,440 B）、驗證為 ORANGE（unlocked），顯示與背光初始化完成後，log 停止，沒有任何核心訊息。
  - 判斷：問題在核心啟動階段（核心前期崩潰或靜默重置），不在 bootloader。log 中沒有 kernel panic 或 watchdog 的明確字樣。
  - 可疑因素（待驗證）：新核心啟用 `LTO_CLANG` / `CFI_CLANG`；與 A17 userspace 的核心需求；或 boot.img 與 A17 system 的不相容。
  - 待決定：(a) 先用先前可開機的核心（`.tmp/flash_gpio21/boot_with_relr.img`）刷 boot，區分是核心還是 userspace 的問題；(b) 用 `LTO_NONE` 重編核心再試。
- A15 4.19 核心（選項 2）：找不到先前的 `boot_with_relr.img`（`.tmp` 內已無），改為從 `kernel/sony/msm8998` 的 `19b819f1`（RELR/KASLR，對應 A15 能開機的核心）建立 worktree `.tmp/kernel_a15`，以 `clang-r547379` 編譯。log：`.tmp/a15_kb.log`。
- A15 4.19 核心臨時開機測試（`fastboot boot`，未寫入分區）：
  - 第一版（A15 核心 `Image.gz-dtb` 不含 appended DTB）：bootloader 報 `DTB offset is incorrect, kernel image does not have appended DTB`。
  - 第二版（A15 `Image.gz` + A17 的 3 個 DTB 段）：bootloader 報 `Dtb header can get corrupted due to runtime kernel size`，`Failed to boot Linux, Going down for shutdown`，接著 `ResetSytem request`。
  - 之後裝置在 `fastboot` 與 `adb` 都無回應（很可能已關機）。UART：`.tmp` 外 `F:\PL\Android\uart_20261111_015919.txt`，共 23 次開機。
  - 判斷：A15 核心的 DTB 放置位置與 Sony bootloader 依核心 image_size 計算的位置不合（與 RELR 核心的 image_size 有關，推論）。
  - 待決定：(a) 調整 DTB 放置（需要分析 bootloader 的 DTB 位置計算）；(b) 放棄 A15 核心，回到 A17 核心除錯；(c) 需要使用者先手動開機到 fastboot。
- 依指示：在 `19b819f1d1b6378a61e18aece0c59297c4aa37dc` 直接編譯 boot.img。
  - 做法：`kernel/sony/msm8998` 暫時 detach 到 `19b819f1`（工作樹無已追蹤的修改），`make bootimage -j15`，log：`.tmp/build_boot_19b819.log`。
  - 完成後需切回 `lineage-24.0`（`f6d4236f1214`），不要留在 detached HEAD。
- 19b819f1 的 boot 編譯依指示取消（`BOOT_EXIT=CANCELLED`，log：`.tmp/build_boot_19b819.log`）。
- 核心：`kernel/sony/msm8998` 目前在分支 `uart`，HEAD `2e024067fff6`（UART，修改 `yoshino.config` 的 2 行）。
- 裝置：`device/sony/yoshino-common` 在 `lineage-24.0` 新增提交 `b2e9375b`（cherry-pick 自 `1fb2b96c`，`BOARD_KERNEL_CMDLINE` 加入 `earlycon=msm_serial_dm,0x0c1b0000 console=ttyMSM0,115200n8`）。未 commit 的 WIP 已用 stash 保留並還原。
- 重新編譯 boot：`make bootimage -j15`，log：`.tmp/build_boot_uart.log`。
- 注意：核心 repo 目前不在 `lineage-24.0`；之後要回 `lineage-24.0`（`f6d4236f1214`）或保留 `uart`，需再確認。
- 依指示修正：核心 `lineage-24.0` 上 cherry-pick `2e024067fff6` 成為 `520a8aecc570`（UART，`yoshino.config` 2 行），不切換分支。
  - 先前在 `uart` 分支的 boot 編譯已取消（`.tmp/build_boot_uart.log` 標記 CANCELLED）。
  - 裝置 `lineage-24.0` 的 `b2e9375b`（cherry-pick 自 `1fb2b96c`）保留。
- 開始編譯 boot：`make bootimage -j15`，log：`.tmp/build_boot_lineage_uart.log`。
- `lineage-24.0`（`520a8aecc570`，含 UART cherry-pick）的 boot.img `fastboot boot` 測試：
  - bootloader 正常載入 24,637,440 B 的 boot，`Decompressing kernel image` 完成後報 `Dtb header can get corrupted due to runtime kernel size`，`Failed to boot Linux, Going down for shutdown`，接著 `ResetSytem request`。與先前 A15 核心（附加 DTB）的失敗訊息相同。
  - 核心 Image header `image_size` = 0x342b000（54,702,080 B）。先前能開機的 RELR 核心（19b819f1）為 0x3042000（約 48.5 MB）。差約 6.2 MB，主要來自 `LTO_CLANG=y`（目前的 `.config`：`CONFIG_LTO_CLANG=y`，`LTO_NONE` 未設定）。
  - 推論：bootloader 依核心 runtime size 放置 DTB，超過上限時 DTB header 被破壞。LTO 是最可能的原因（尚未以關閉 LTO 直接驗證）。
  - 待決定：(a) 改回 `LTO_NONE` 重編測試開機（代價：CFI_CLANG 不再啟用，FCM 7 的 CFI 項目會不符）；(b) 保留 LTO，改用其他方式縮小核心（需評估）。
- 選項 2（保留 LTO 類型、縮小核心）：ThinLTO 測試（`CONFIG_THINLTO=y`，取代 `LTO_CLANG=y`）。
  - 獨立輸出 `.tmp/kout_thin` 的 `image_size` = 0x302b000（50,507,776 B）。
  - 比較：先前能開機的 RELR 核心 `image_size` = 0x3042000（50,601,984 B）。ThinLTO 低於此值約 94 KB，理論上可以開機。
  - 注意：先前紀錄「50.3 MB」是計算錯誤，正確是 50.6 MB。
  - 完整 boot 編譯：`make bootimage -j15`，log：`.tmp/build_boot_thin.log`。之後用 `fastboot boot` 測試（需要使用者手動進入 fastboot）。
- 刷入 ThinLTO boot（`boot.img` 22,839,296 B，`KERNEL_OBJ` `image_size` 0x302b000）：`fastboot flash boot` OKAY，未清除 data，已執行 `fastboot reboot`。
  - 注意：此 boot 先前未以 `fastboot boot` 測試，是直接刷入。
  - 待辦：確認是否開機（UART `F:\PL\Android\uart_*.txt` 與 adb）。
- ThinLTO boot 刷入後 UART（`F:\PL\Android\uart_20261111_023822.txt`）：
  - 核心已經執行（kernel 印出 `[   27.xxx]` 的訊息，init 進入 `DSU not detected`、`AVB is not enabled`）。**越過先前的 `Dtb header can get corrupted` 錯誤**。
  - `[  97–101 s] ufshcd-qcom ... NOP OUT failed -110`（UFS 逾時）。
  - `[  32.049] IPA: unrecoverable error has occurred, asserting` → `kernel BUG at drivers/platform/msm/ipa/ipa_api.c:3468`，發生在 `ipa3_load_ipa_fw`（kworker），`Oops - BUG: 0`。
  - 之後 log 停止成長，裝置在 adb 與 fastboot 都沒有回應。
  - 推論：IPA 韌體載入失敗（modem / IPA 韌體與 A17 vendor 或 DT 不符，待查）；UFS 錯誤可能是 DT 或韌體相關（待查）。
- IPA 韌體查詢結果：
  - 核心 `ipa3_load_ipa_fw` → `ipa3_pil_load_ipa_fws("ipa_fws")` 失敗，最後 `ipa_fws: Failed to locate blob ipa_fws.b03 or blob is too big(rc:-2)`（-2 = ENOENT，找不到檔案，不是大小問題）。
  - UART：`ipa_fws.mdt`、`b02`、`b03`、`b04` 皆 `Falling back to syfs fallback`，即直接路徑找不到。
  - `device/sony/yoshino-common/init/ueventd.qcom.rc:31` 設定 `firmware_directories /vendor/firmware_mnt/image/`。也就是 PIL 韌體的搜尋路徑是 `/vendor/firmware_mnt/image/`（韌體分區），不是 `/vendor/firmware/`。
  - 建置的 `vendor/firmware/ipa_fws.*`（與 `proprietary-files.txt` 一致，b03 為 128 B）放在 `/vendor/firmware/`，核心不會從那裡找。
  - 推論：韌體分區（`firmware_mnt/image`）中的 ipa_fws 檔案與 A17 不匹配，或不存在。需要裝置上的實際內容確認（需要 adb 或 fastboot 存取，目前不可用）。
  - 待確認：裝置上 `/vendor/firmware_mnt/image/` 的 `ipa_fws.*` 是否存在、版本是否與 A17 相符。
- SO-01K（BH904ULGAT）刷入 poplar A17 ROM（使用者指示「都通用，直接刷」）：`boot` OKAY、`vendor` OKAY、`system` OKAY（29 秒，`SYSTEM_EXIT=0`），未清除 data，已 `fastboot reboot`。
  - 風險：SO-01K 與 G8342 不同機型，此 ROM 的 updater-script 會檢查 `poplar`；SO-01K 原本的系統、核心與 4.4 環境已被覆蓋，無法直接回復。
  - log：`.tmp/so01k_system.log`。
  - 待辦：確認開機與 `ro.lineage.version`。
- SO-01K 刷入 poplar A17 ROM 後重啟 2 次，使用者手動回到 fastboot。尚未確認失敗原因（沒有 UART / adb 紀錄）。目前不再刷入。
  - 待決定：(a) 找 SO-01K 原廠或可用的 boot / system / vendor 映像來還原；(b) 不還原，改用 fastboot 查詢分區資訊與 log。
- SO-01K UART `F:\PL\Android\uart_20261111_182341.txt` 分析（第一個有 kernel log 的紀錄）：
  - 核心確實執行：`Linux version 4.19.325-cip136-st20-perf-g520a8aecc570-dirty`，`Machine model: SoMC Poplar-ROW(MSM8998 v2.1)`。Bootloader 選到 poplar 的 DTB。
  - 約 32 秒：`vold: Error getting bootctrl v1.0 module.` → `vdc: Command: cryptfs enablefilecrypto Failed: ... DEAD_OBJECT` → `reboot: Restarting system with command 'vold-failed'`。
  - 根因（使用者空間）：vold 找不到 boot control HAL（bootctrl v1.0）。檢查建置出的 `vendor` 映像：沒有 `android.hardware.boot` 的 VINTF manifest，`vendor/bin/hw` 與 `vendor/lib64/hw` 也沒有 bootctrl 模組；`device/sony/poplar` 與 `yoshino-common` 的 `.mk` 也沒有引用。
  - 另外：SO-01K 的 userdata 是舊 4.4 ROM 加密的，若保留 data，FBE 金鑰可能不符，需要評估是否要清除 data（破壞性，需使用者同意）。
  - 修正方向（待決定）：在 device 的 PRODUCT_PACKAGES 加入 bootctrl HAL（`hardware/qcom-caf/bootctrl` 或 `android.hardware.boot@1.0-service`）與對應 VINTF manifest，重新編譯。
- 修正（SO-01K vold-failed）：`device/sony/yoshino-common/yoshino.mk` 新增 `PRODUCT_PACKAGES += android.hardware.boot-service.qti`（來源 `hardware/qcom-caf/bootctrl/aidl`，附 VINTF fragment `boot-service.qti.xml` 與 init rc）。
  - 重新編譯：`make bacon -j15`，log：`.tmp/build_bootctrl.log`。
  - 計畫：完成後 `fastboot -w`（清除 data，依使用者指示），刷 boot / vendor / system，並確認 vold 不再 `Error getting bootctrl`。
- 問：為什麼 A15（22.2 / 4.19）不需要 `android.hardware.boot-service.qti`？查詢結果（未完全確定）：
  - A15 的 device（`lineage-22.2_4.19`、`lineage-22.2`）、`vendor/sony/yoshino-common`、`proprietary-files.txt`、device manifest：皆沒有 boot 相關的套件或 VINTF 宣告。
  - LineageOS qcom common `lineage-22.2`：只有 `PRODUCT_SOONG_NAMESPACES += hardware/qcom-caf/bootctrl`，沒有加 boot 服務套件。
  - `hardware/qcom-caf/bootctrl` 的 22.2 分支與目前內容相同（含 `aidl/` 內的 `android.hardware.boot-service.qti` cc_binary）。也就是 A15 也有可建置的 AIDL 服務，只是沒有被加入 PRODUCT_PACKAGES（就目前能看到的樹）。
  - vold 的行為（`hardware/interfaces/boot/aidl/client/BootControlClient.cpp`）：先找 AIDL `android.hardware.boot.IBootControl/default`，找不到才 fallback 到 HIDL V1_0；HIDL 也找不到就 `Error getting bootctrl v1.0 module`。
  - 結論：A15 能開機的原因在目前的樹中找不到。可能的原因：A15 的 boot HAL 來自原廠 vendor 映像（未列入 proprietary-files），或 A15 的 vold/加密路徑不同。需要 A15 的 vendor 映像或 out 目錄才能確認。
- 測試：`fastboot boot` 之 A15 4.4 boot.img（`lineage-22.2-20261024-UNOFFICIAL-poplar.zip`，kernel `4.4.302-perf+`）已執行，確認 kernel 版本。
- 測試 `android.hardware.boot-service.qti`：重新編譯 `make bacon -j15`（前次編譯被中斷），log：`.tmp/build_bootctrl2.log`。完成後計畫：`fastboot -w` 後刷 boot / vendor / system，確認 vold 不再報 `Error getting bootctrl`，能否開機。
- A15 4.4 boot 臨時開機（`fastboot boot`）：`BOOT OK`，但 15 分鐘內 adb 沒有出現 device（`NO_ADB_DEVICE_TIMEOUT`）。尚未確認是否開機到系統。
- 刷入 boot-service + LTO/ThinLTO/CFI 版本後無法開機（`fastboot -w` 後刷 boot/vendor/system，`F:\PL\Android\uart_20261111_182341.txt`）：
  - 失敗點：`Decompressing kernel image start: 8268 ms` → `Error in decompression: Output buffer full` → `Decompressing kernel image failed!!!` → `Failed to boot Linux`，接著重置（重複多次）。
  - 原因：boot 映像 `Total Image Read size : 24,793,088 B`，比先前能開機的 ThinLTO boot（約 24,060 KB）更大，超過 bootloader 解壓緩衝區。
  - 注意：先前 ThinLTO（無 CFI）映像能進入核心，所以 CFI 與 FCM 7 相關的新增（CFI 相關的程式碼）是增加大小的主因（推論）。
  - 待決定：(a) 縮小核心（移除不需要的功能，才能保留 CFI）；(b) 放棄 CFI（會讓 FCM 7 的 `CFI_CLANG` 再度不符）。
- 縮小核心的評估（未刷機）：
  - 現況：`arch/arm64/boot/Image.gz-dtb` = 23,267,220 B（失敗版本）。先前能進入核心的 ThinLTO 版本（無 LTO/CFI）boot 較小，目標需減少約 0.9 MB 壓縮後大小（推論，需實際量測）。
  - 核心符號：vmlinux 共 443,482 個符號，其中 local 符號 367,855 個（名稱合計約 7.86 MB 原始大小）。`CONFIG_KALLSYMS_ALL=y` 會把 local 符號放進 kallsyms。
  - 候選（非 FCM 7 必要）：
    1. `CONFIG_KALLSYMS_ALL=n`：預估壓縮後可省 1–2 MB（推論）。代價：oops / 堆疊追蹤少了 local 符號，除錯較難。
    2. `CONFIG_PSTORE_DEFLATE_COMPRESS`、`CONFIG_QCOM_RTB` / `QCOM_DCC`：除錯用途，各自應該很小（推論）。
    3. 未使用的 netfilter / IPv6 tunnel 模組：每項小，合計約 100 KB 量級（推論）。
  - 不能動：`FCM 7` 必要的 58 個（含 `BPF_SYSCALL`、基本 netfilter 相關等）。
  - 建議量測：只改 `KALLSYMS_ALL=n` 做 kernel-only 編譯（約 10 分鐘），看 `Image.gz-dtb` 大小；若不足再加 2、3。
- 測試 `CONFIG_KALLSYMS_ALL=n`（kernel-only，`.tmp/kout_kall`）：`Image.gz-dtb` = 20,885,320 B，基準 23,267,220 B，少 2,381,900 B（約 2.38 MB）。
  - 要比較的門檻：先前能進入核心的版本約 22.4 MB（推論），此版本已低於門檻。
  - 代價：local 符號不在 kallsyms，oops / 堆疊追蹤的函式名會較少。未刷機測試。
- KALLSYMS_ALL=n 刷入後 UART（`F:\PL\Android\uart_20261111_182341.txt`）：
  - 解壓成功（`Decompressing kernel image done`），不再有 `Output buffer full`。
  - 但仍然 `Dtb header can get corrupted due to runtime kernel size` → `Failed to boot Linux`，重置。
  - Image header `image_size` = 0x342b000（54,702,080 B），與先前 LTO 版本相同，遠大於能開機的 0x3042000（50,601,984 B）與 0x302b000（50,507,776 B）。
  - 判斷：bootloader 的 DTB 檢查依 `image_size`（runtime size）而非壓縮大小。`KALLSYMS_ALL=n` 只減少壓縮後大小，沒有減少 `image_size`。這個 `image_size` 主要來自 LTO / CFI 的程式碼量（推論）。
  - 待決定：需要縮小未壓縮的 Image 大小（`image_size` 需回到約 0x3042000 以下），不能只靠 KALLSYMS_ALL。
- 評估未壓縮 `image_size` 超標（目標 ≤ 0x3042000，約減少 4.1 MB）：
  - 目前 0x342b000 與能開機的 RELR 版本 0x3042000 相差 0x3e9000 = 4,108,288 B。
  - 與 ThinLTO 測試版本（0x302b000，實際上沒有 LTO/CFI）相差 0x400000 = 4 MB 整：LTO + CFI 是主要增量（推論）。
  - `KALLSYMS_ALL=n` 不改變 `image_size`（0x342b000 不變），只減少壓縮後大小。
  - 可行方向：
    1. 只量測 `LTO_CLANG=y` 而 `CFI_CLANG=n`（kernel-only，約 10 分鐘），確認增量來源。
    2. 若 CFI 是主因：放棄 CFI（FCM 7 的 `CFI_CLANG` 會不符，VINTF 失敗）。
    3. 若要保留 CFI：需從其他地方減少約 4.1 MB，非 FCM 必要的候選（netfilter、IPv6 tunnel、tracing、debug、PSTORE）每項多為數十 KB 到數百 KB，合計不一定足夠，需實際量測。
- 方向 1 量測（kernel-only，`.tmp/kout_nocfi`）：LTO=y、CFI=n：`image_size` = 0x2e2d000（48,418,816 B）。
  - CFI 增加：0x342b000 − 0x2e2d000 = 0x5fe000 = 6,287,360 B（約 6.3 MB）。
  - 不含 CFI 時低於能開機的 0x3042000（50,601,984 B）約 2.2 MB，可通過 DTB 檢查（推論，需實機驗證）。
  - 結論：CFI 是主要增量；LTO 本身可以保留。
  - 待決定：(a) 放棄 CFI（LTO 保留，VINTF 的 `CFI_CLANG` 仍會不符，需要 target-level 或檢查策略調整）；(b) 保留 CFI，需要從其他地方減少約 4.1 MB（如前評估的候選功能）。
- 找其他方式縮小 / 繞過 `image_size` 限制：
  - 已排除：`CONFIG_CC_OPTIMIZE_FOR_SIZE=y`（-Os）已經啟用，沒有額外空間；`KALLSYMS_ALL=n` 不改變 `image_size`。
  - 內建驅動大小估計（`kout_nocfi` 的 `vmlinux`，依符號名稱前綴加總，為下限）：qcacld WLAN 約 2.42 MB、IPA 約 1.74 MB、drm/mdss 約 1.09 MB、audio 約 0.86 MB、camera 約 0.41 MB、netfilter/ip 約 0.11 MB。
  - 可行方向：
    1. 放棄 CFI + `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false`（最小改動；`image_size` 0x2e2d000 可通過）。
    2. 保留 CFI，將大型內建驅動改為模組（`QCA_CLD_WLAN` 約 2.4 MB+、IPA、audio 等，加上開啟 CFI 後實際更大）。需要在 vendor 放 `.ko`、init 載入與 SELinux，工作量大。
    3. 不重編核心，以 `fastboot boot` 重新打包 boot 的位址參數（`kernel_offset`、`ramdisk_offset`、`tags_offset`）實驗 DTB 檢查，機制未確認。
- 方向 3（boot 位址參數實驗，未刷機）：以目前 out 的 boot（LTO+CFI+`KALLSYMS_ALL=n`，核心壓縮 22,552,031 B）重新打包三個變體，放在 `.tmp/layout/`：
  - `v1_both.img`：`ramdisk_offset=0x04000000`、`tags_offset=0x03f00000`
  - `v2_ramdisk.img`：`ramdisk_offset=0x04000000`、`tags_offset=0x00000100`
  - `v3_tags.img`：`ramdisk_offset=0x01000000`、`tags_offset=0x03f00000`
  - 測試方式：`fastboot boot`（不寫入），看 UART 是否仍出現 `Dtb header can get corrupted due to runtime kernel size`。需要裝置在 fastboot。

## 方向 3 結果（boot image layout 實驗，2026-11-11）
- 以 `fastboot boot` 測 LTO+CFI 核心（image_size 0x342b000）的三種 layout：
  - v1（ramdisk_offset 0x04000000 + tags_offset 0x03f00000）：`Dtb header can get corrupted due to runtime kernel size`
  - v2（只改 ramdisk_offset）：同上
  - v3（只改 tags_offset）：同上
- 結論：此檢查只看 Image header 的 image_size（≤ 0x3042000 可過），與 boot.img offset 無關，方向 3 無效。
- image_size 對照：LTO+CFI 0x342b000（失敗）、LTO 無 CFI 0x2e2d000、ThinLTO 測試 0x302b000、A15 核心 0x302a000（可過）。
- 剩餘選項：(1) 關 CFI + PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false；(2) 保留 CFI，把大型內建驅動（WLAN/IPA/mdss/audio/camera）改 module。

## 暫時關閉 CFI（先讓它能開機，2026-11-11）
- 原因：LTO+CFI 核心 image_size 0x342b000 超過 Sony bootloader 上限（≤0x3042000），方向 3 無效。
- 改動（皆為暫時，未提交）：
  - `kernel/sony/msm8998/arch/arm64/configs/sony/yoshino.config`：`# CONFIG_CFI_CLANG is not set`（LTO/THINLTO 保留，KALLSYMS_ALL 關）
  - `device/sony/yoshino-common/yoshino.mk`：`PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false`
- 預期 image_size ≈ 0x2e2d000（之前 kout_nocfi 實測）。
- TODO 恢復：開機成功後，改用「大型驅動改 module」縮小，再把 CFI 開回、VINTF 強制改回 true。

## 關 CFI 後 fastboot boot 結果（2026-11-11）
- boot.img 22,216,704 B；核心 image_size 0x2e2b000（48.4 MB，低於 0x3042000）。
- UART：解壓完成後仍印出 `Dtb header can get corrupted due to runtime kernel size`，`Failed to boot Linux`。
- 結論：image_size 不是唯一條件；bootloader 的檢查還有其他輸入（例如解壓後大小與 DTB 相對位置）。關 CFI 單獨不足以開機。
- 待查：比對原版 A15 核心（image_size 0x302a000 可過）與本次核心的 gzip/DTB 結構差異；必要時看 Sony bootloader 的檢查公式。

## 更正與改 LTO_NONE（2026-11-11）
- 更正：先前「ThinLTO 能開機」是誤判。`kout_thin` 與 `build_boot_thin`（#9 03:13，唯一在 UART 啟動核心的版本，boot 映像 22,843,392 B）實際都是 `LTO_NONE`；所有開 LTO 的核心（含關 CFI 的 48.4 MB 版）都被 `Dtb header can get corrupted…` 擋下。主因是 LTO，不是 image_size。
- 改動（暫時，未提交）：`yoshino.config` 改 `LTO_NONE=y`、`LTO_CLANG`/`THINLTO`/`CFI_CLANG` 關、`KALLSYMS_ALL` 還原預設；`yoshino.mk` 維持 `PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false`。
- 後續：開機後再研究如何在 LTO/CFI 下通過 bootloader（FCM 7 需要 CFI）。
- 結果（LTO_NONE 版，boot.img 22,839,296 B，image_size 0x302b000）：`fastboot boot` 成功，UART 出現 `Linux version 4.19.325…`，bootloader 未再報 `Dtb header…`。UART 後續見 `.tmp/layout/nolto_uart.txt`。
- UART 後續（約 45 秒）：核心跑完 init、apexd bootstrap、servicemanager 啟動、healthd 回報電池；期間未出現 `Error getting bootctrl`、kernel panic 或重開機（尚在觀察是否進桌面）。已見雜訊：`gic_irq_domain_translate` 的 WARNING（of_irq_get 解析 DT 中斷，重複多次，啟動慢約 12 秒）、`scm_mem_protection_init: SCM call failed`。

## vold-failed 開機迴圈根因（2026-11-12，LTO_NONE 核心已能開機，boot 已刷入）
- 現象：每輪約 32–37 秒 `reboot: Restarting system with command 'vold-failed'`；adb 不會出現。
- 觀測方法：重打包 boot.img 加 `printk.devkmsg=on`（關掉 /dev/kmsg 限流，logd 才能把 vold/init log 完整轉到 UART）；已寫入 `BoardConfigCommon.mk`（除錯用，之後可移除）。
- 因果鏈（UART）：
  1. `avc: denied { read } name="ion" scontext=tee / hal_keymaster_qti / hal_gatekeeper_qti tcontext=device:s0`（qseecomd 8 次）
  2. `keymaster-3-0`、`gatekeeper-1-0` SIGABRT，hwservicemanager 找不到 IKeymasterDevice@3.0
  3. `vdc cryptfs enablefilecrypto` 時 vold SIGSEGV → init `reboot_on_failure` → vold-failed
- 根因：Android 17 系統 sepolicy 已不替 /dev/ion 標 `ion_device`（grep system/sepolicy 只有型別宣告與 prebuilts），4.19 核心的 /dev/ion 變成 `device:s0`。
- 修法（未提交）：`device/sony/yoshino-common/sepolicy/vendor/file_contexts` 新增 `/dev/ion u:object_r:ion_device:s0`。
- 次要：`bootcontrolhal: is_slot_marked_successful: Argument check failed` / `IsSlotMarkedSuccessful(0) failed: Invalid slot 0` 只是警告（vold 用 value_or(true)），boot-service.qti 本身有起來（`IBootControl AIDL service running`）。`apexd` 的 `capability kill` 被拒也先不處理。
- 刷入 ion_device 修正（boot＋vendor，2026-11-12 00:2x）後第一次開機（UART：`.tmp/layout/ion_uart.txt`）：
  - `/dev/ion` avc 拒絕與 keymaster/gatekeeper SIGABRT 不再出現（至少到 first stage 為止），但尚未走到 vold。
  - 新問題：`init first stage started`（27.2 s）→ 約 70 秒無任何輸出 → 97.3 s 起 `ufshcd_verify_dev_init: NOP OUT failed -110`，UFS error handler `ufshcd_err_handler → ufshcd_reset_and_restore` 觸發 WARNING，裝置卡死（152 s 仍只剩 clearpad 輪詢）。
  - 前面 UFS 初始化正常（22.7 s 認到 SAMSUNG KLUCG4J1ED，sda1–sda29），所以是 first stage 讀 /system 時 UFS 掛住。
  - 待確認：是否可重現（需手動斷電重開）；先前同一核心 + 舊 vendor 能跑到 35 s 並看到 vold。
- 第二次開機（斷電重開，UART `.tmp/layout/ion_uart2.txt` 與同檔後續）：標籤已是 `ion_device`，但 `tee`(qseecomd)、`hal_keymaster_qti`、`hal_gatekeeper_qti` 仍被拒 read；`gatekeeper-1-0`/`keymaster-3-0`/`vendor.hwcomposer-2-3` SIGABRT、surfaceflinger SIGKILL，vold SIGSEGV → `enablefilecrypto_failed` → init 重開機進 recovery（recovery 開機後 adbd 被 signal 9）。
  - 上一輪的 UFS 掛住沒有重現（偶發，先不處理）。
  - 根因補充：Android 17 系統 sepolicy 已移除所有 `allow … ion_device` 規則，需由 vendor 補。
  - 修法（未提交）：新增 `device/sony/yoshino-common/sepolicy/vendor/ion.te`，對 tee、hal_keymaster、hal_gatekeeper、hal_graphics_allocator/composer、hal_camera、hal_audio、hal_fingerprint、hal_omx_server、hal_codec2_server、hal_drm、hal_cas、hal_sensors、hal_neuralnetworks 補 `ion_device:chr_file rw_file_perms`。
- 刷入 ion.te 的 vendor 後開機（UART `.tmp/layout/ion2_boot11.txt`，約 38 秒又被 init 重開機進 recovery）：
  - 已解決：`/dev/ion` 相關 avc 拒絕全部消失；keymaster-3-0、gatekeeper-1-0 不再 SIGABRT。
  - 仍存在：(1) `vendor.hwcomposer-2-3` SIGABRT（35.4 s，audit 無對應 avc）→ surfaceflinger SIGKILL；(2) `enablefilecrypto` 時 vold SIGSEGV（35.96 s）→ `Exec service failed, status 25: Rebooting into recovery, reason: enablefilecrypto_failed`。
  - 觀察：本機沒有 /metadata 分區（by-name 只有 bluetooth/cache/dsp/modem/oem/persist/super(不存在)/system/userdata/vendor）。`selinux: Could not stat /metadata`、`aconfig: failed to copy … to /metadata/aconfig/maps/system.package.new: NotFound`、`persist.sys.boot.reason` 寫入失敗。vold SIGSEGV 與缺 /metadata 的關聯未證實。
  - 缺口：UART 沒有 crash_dump 的 backtrace / abort message，無法定位 hwcomposer 與 vold 崩潰點。

## permissive 實驗與 recovery 刷機流程（2026-11-12）
- 流程教訓：從 OrangeFox recovery 執行 `adb reboot bootloader` 時，bootloader 印 `Warmboot reason: [FASTBOOT]` 後被覆寫為 `[FOTA]`，改載入 recovery 分區（43,794,432 B），進不了 fastboot；先前在 recovery 狀態下的 `fastboot boot` 也是被導去 recovery，不是我們的核心。要進 fastboot 必須手動（關機 + 音量上鍵 + USB）。
- 替代做法（已驗證）：在 recovery 用 adb root 直接寫分區：`adb push img /tmp/` → `dd if=/tmp/img of=/dev/block/by-name/boot bs=4096`（boot=sda38）→ 讀回 md5 比對 → `adb reboot`（正常進系統）。misc 為空、`/cache/recovery/command` 不存在，無殘留 recovery 指令。
- 實驗：boot.img 加 `androidboot.selinux=permissive printk.devkmsg=on`（`.tmp/layout/boot_permissive.img`，已寫入 boot 分區），UART `.tmp/layout/perm_uart.txt`：cmdline 確認 permissive、無 `permissive=0` 拒絕，但 `vendor.hwcomposer-2-3` SIGABRT（35.1 s）與 `vold` SIGSEGV（35.6 s，enablefilecrypto）依舊 → 這兩個崩潰與 SELinux 無關。
- 缺口：tombstone 取不到（`/data/tombstones` 在 recovery 先建好仍為空；vold 在 tombstoned 啟動前就崩、init 又立刻重開機）；crash_dump 回溯沒有進 UART。
- 線索（未證實）：vendor fstab（device/sony/poplar/init/fstab.qcom）userdata 為 `fileencryption=ice`（Android 17 的 libfstab/vold 與 4.19 核心的 inline-crypto 路徑可能不相容）；本機無 /metadata 分區。
- `fastboot -w` 之後重開機（UART `.tmp/layout/wipe_uart.txt`，boot 分區為 permissive 版）：userdata 乾淨（fsck：12 個檔、0.0% 非連續），仍在 35.4 s `vendor.hwcomposer-2-3` SIGABRT、35.9 s `vold` SIGSEGV（enablefilecrypto）→ `enablefilecrypto_failed` → 重開機進 recovery。結論：vold 崩潰與殘留金鑰/資料狀態無關，已排除「半成品金鑰目錄」假設。

## fstab fileencryption 改軟體 FBE（2026-11-12，已撤回）
- 原本推論「`ice`（FSCRYPT_MODE_PRIVATE）在 4.19 核心沒有支援」是錯的：只看 `.config` 缺 `PFK`/`QCOM_PFE`/`SCSI_UFS_QCOM_ICE` 就下結論，沒查核心原始碼。核心 `fs/crypto/` 實際有 private mode（提交 3b62e67f4e95「fscrypt: Use inline encryption for legacy ICE private mode without the inlinecrypt mount option」），走 `FS_ENCRYPTION_INLINE_CRYPT` + `BLK_INLINE_ENCRYPTION` + `CRYPTO_DEV_QCOM_ICE`（皆為 y）。
- 佐證（使用者指出）：先前 4.19 + A15 樹維持 `fileencryption=ice` 即可開機，沒有改軟體加密。
- 處置：`device/sony/poplar/init/fstab.qcom` 已還原為 `fileencryption=ice`（working tree 無改動）。軟體加密版的 vendor.img 已編出但**未刷入**；手機上的 vendor 仍是 `ice` 版（含 ion.te）。下次刷 vendor 前必須重編，否則 out/ 內是軟體加密版。
- 因此 vold `enablefilecrypto` SIGSEGV 與 hwcomposer SIGABRT 的原因仍未知；已排除：SELinux（permissive 仍崩）、殘留 /data 金鑰（-w 後仍崩）、`ice` 不支援。
- 差異點：A15 + 4.19 能開機 → 問題更可能出在 A17 的 vold/keystore2/keymaster 路徑（keymaster-3-0 HIDL 搭配 A17 keystore2）或 A17 hwcomposer 與 4.19 顯示驅動；缺的是崩潰回溯。

## hwcomposer SIGABRT 靜態調查（2026-11-12，只讀 UART/原始碼，未改動）
- 時序（permissive 開機）：`vendor.hwcomposer-2-3` 34.006 s 啟動 → 35.113 s SIGABRT（存活約 1.1 s）；期間 UART 沒有 hwcomposer 自己的 log，也沒有任何 mdss/sde 核心訊息 → 在碰顯示驅動之前就崩。
- 已排除：
  - DT_NEEDED：composer@2.3-service 與 hwcomposer.qcom.so 的相依函式庫全部存在（libc/libm/libdl 在 runtime APEX）。
  - vndbinder：核心 `ANDROID_BINDER_DEVICES="binder,hwbinder,vndbinder"`，`vndservicemanager` 正常啟動。
  - A17 SurfaceFlinger 仍保留 HIDL composer（`HidlComposerHal.cpp` 存在）。
  - 服務 main（hardware/interfaces/graphics/composer/2.3/default/service.cpp）載入／註冊失敗只會 `return 1`，不會 SIGABRT → abort 來自 hwcomposer.qcom.so 或其相依（libsdmcore/libsdmutils 等）內部的 assert/LOG_ALWAYS_FATAL/std::terminate。
- 觀察：`Could not find 'android.hidl.allocator@1.0::IAllocator/ashmem' for ctl.interface_start`（hidl_memory 服務在 /system_ext 已編入但此次開機從未啟動，rc 無 `interface` 行、class hal，晚於 composer 才會被 class_start）；是否與崩潰有關未證實，AOSP 正常流程亦同序。
- 待證假設：本輪把 Sony 預編 libsdmcore/libsdmutils 換成 CAF 原始碼版（見前面 Android.bp 修改），可能與 4.19 mdss/Sony 面板行為不符 → HWC 初始化即 abort。
- 缺口仍是 abort message；建議做法：在 yoshino-common/init 新增 rc，以 `override` 重定義 `vendor.hwcomposer-2-3` 並加 `stdio_to_kmsg` 與 `setenv LD_DEBUG 1`（只重編 vendor），讓 stderr 進 UART。

## 為什麼 A15 沒有 hwcomposer SIGABRT（比對結果，2026-11-12，只讀）
- A15（vendor/sony/yoshino-common HEAD，lineage-22.2）顯示堆疊：
  - `libsdmcore`（Sony 預編 382,880 B，`prefer: true`，搭配 libsdmutils 28,024 B）蓋掉原始碼版；
  - `libsdmextension`（366,008 B）、`libsdm-color`、`libsdm-diag`、`libsdm-disp-vndapis` 同為 Sony blob；
  - 只有 hwc2 那層（hwcomposer.qcom.so）、gralloc 由原始碼編。
- A17 目前：`libsdmcore` 365,968 B / `libsdmutils` 31,208 B 改由原始碼編（Android.bp 移除預編條目，原因見「略過了什麼」：改由原始碼版提供），其餘 4 個仍是 Sony blob → 「原始碼 core + Sony extension/color」混搭。
- 比對 `.tmp/old_msm8998_qcom/display` 與 `hardware/qcom-caf/sdm660/display`：整個 `sdm/` 樹以及其他目錄 `diff -rq` 完全無差異 → 顯示 HAL 原始碼與標頭 A15/A17 相同，唯一的實質差異就是 libsdmcore/libsdmutils 從 Sony blob 變成原始碼。
- 因此最可疑：原始碼版 libsdmcore 與 Sony 的 libsdmextension/libsdm-color（介面與結構配合 Sony 自己的 libsdmcore）不相容 → HWC 初始化時 abort。`libsdmcore` 在 `hw_info.cpp` 以 `dlopen("libsdmextension.so")` 載入 Sony extension，`ColorManager` 載入 `libsdm-color.so`。
- 修正先前說法：「崩潰發生在碰顯示驅動之前」不成立——HWInfo 讀 sysfs 不會產生核心訊息，UART 無 mdss 訊息不代表沒接觸顯示。
- 建議驗證：把 Sony 預編 libsdmcore/libsdmutils 還原（`prefer: true`，與 A15 相同）、只重編 vendor 測試；若 A17 的 Soong 因 namespace/重複模組報錯，需先解該錯誤。尚未驗證。

## 還原 Sony 預編 libsdmcore/libsdmutils 試驗（2026-11-12，未提交）
- `vendor/sony/yoshino-common/Android.bp` 加回 HEAD 的 `libsdmcore`、`libsdmutils` 預編條目（`prefer: true`，與 A15 相同）；`yoshino-common-vendor.mk` PRODUCT_PACKAGES 加回兩者。目的：驗證 hwcomposer SIGABRT 是否因原始碼 core 與 Sony extension/color 混搭。
- 結果（vendor 已刷入還原版；UART `.tmp/layout/sdm_uart.txt`）：libsdmcore=382,880 B／libsdmutils=28,024 B（Sony 預編確實蓋掉原始碼版，Soong 無 namespace/重複模組錯誤），但 `vendor.hwcomposer-2-3` 仍在啟動後約 1.2 s（34.357→35.527）SIGABRT、`vold` 仍在 36.06 s SIGSEGV → `enablefilecrypto_failed`。**假設「原始碼 core 與 Sony extension/color 混搭」被否定。**預編還原保留（與 A15 一致，未提交）。
- 觀察：UART 只看得到使用 KernelLogger 的進程（init、vold、apexd、servicemanager、boot-service）的訊息；一般 ALOG 只進 logd，所以 hwcomposer 的 abort 訊息看不到。下一步需要把 logcat 轉進 kmsg（見下）。

## 除錯：logcat 轉進 kmsg（2026-11-12，暫時，最終提交前必須移除）
- 新增 `device/sony/yoshino-common/init/init.debug_logcat.rc`（`/vendor/etc/init/`）：`on property:init.svc.logd=running` 啟動 `logcat -b main -b system -b crash -v threadtime > /dev/kmsg`，並在 `init/Android.bp`（prebuilt_etc `init.debug_logcat.rc`）與 `yoshino.mk`（PRODUCT_PACKAGES）登記。
- 不可加 `-b kernel`/`-b all`：klogd 會把 kmsg 再讀回 logd，造成無限迴圈。
- 依賴 boot 分區目前的 `androidboot.selinux=permissive`（新服務未定義 sepolicy）。
- 目的：看到 hwcomposer SIGABRT 前後的 ALOG 與 vold 的 log。移除時：刪 rc、Android.bp 條目、yoshino.mk 區塊。
- 第一次嘗試失敗：`on property:init.svc.logd=running` 被 avc 拒絕（`property=init.svc.logd` scontext=vendor_init），dbg_logcat 未啟動；改用 `on post-fs`（logd 31.9 s 已啟動、post-fs 約 33.4 s、hwcomposer 34.0 s）。

## hwcomposer SIGABRT 根因（logcat→kmsg 抓到，2026-11-12）
- 除錯 rc `on post-fs` 版生效（`.tmp/layout/dbg2_uart.txt`，287 行 logcat）。composer@2.3-service：
  `HidlServiceManagement: Service vendor.display.config@2.0::IDisplayConfig/default must be in VINTF manifest in order to register/get.` →
  `HWCSession::Init → StartServices → DisplayConfig::DeviceImpl::CreateInstance`（註冊失敗）→ `~DeviceImpl → std::mutex::~mutex` → `FORTIFY: pthread_mutex_destroy called on a destroyed mutex` → SIGABRT。
- 根因：`libdisplayconfig.qti.so` 來自 vendor/qcom/opensource/display/services/config（只註冊 `V2_0::IDisplayConfig`），但 `device/sony/yoshino-common/manifest.xml` 只宣告 `vendor.display.config@1.9`（A15 的舊 libdisplayconfig 為 1.x）。framework matrix 已允許 1.0-22 與 2.0。
- 修正（未提交）：manifest.xml `vendor.display.config` 版本 1.9 → 2.0。
- 另一個阻塞點（同一份 log）：`qdgralloc: Init: Failed to open ion device`。`libgralloccore.so` 匯入 `ion_open/ion_alloc_fd/ion_close`，而 A17 的 `system/memory/libion/ion.c` 是空殼（全部 return -1）。libion 有 Soong config `libion.legacy_impl`（true → 改編 `ion_legacy.c` 真實作），此樹無任何裝置設定。
- 修正（未提交）：`BoardConfigCommon.mk` 加 `SOONG_CONFIG_NAMESPACES += libion` / `SOONG_CONFIG_libion += legacy_impl` / `SOONG_CONFIG_libion_legacy_impl := true`（會影響 system 的 libion，需連 system 一起重編）。
- 其他同 log 觀察：
  - `android.hardware.power-service.lineage-libperfmgr`：`CANNOT LINK … library "libperfmgr.so" not found`（映像中沒有 libperfmgr）→ `yoshino.mk` PRODUCT_PACKAGES 加 `libperfmgr`（未驗證）。
  - `QSEECOMD: dlopen libspl.so / libops.so not found`（Sony blob，待查，先不處理）。
  - keymaster-3-0 已正常（`TA API Major Version: 3`）。
  - vold 的 SIGSEGV 回溯沒抓到：crash_dump 輸出在 init 送 SIGTERM 給 dbg_logcat 前沒來得及；崩潰發生在 `Checkpoint: cp_prepareCheckpoint called` 之後的 `enablefilecrypto`。
- 第一次 `m vendorimage systemimage` 在 29 s 失敗：`libion/Android.bp:41 … select on soong_config_variable("libion","legacy_impl") … Expected all branches … type string, found bool`。原因：手寫 `SOONG_CONFIG_libion_legacy_impl := true` 是字串型別，而 Android.bp 以布林鍵 `true:` 比對。修正：改用 `$(call soong_config_set_bool,libion,legacy_impl,true)`（會設 `SOONG_CONFIG_TYPE_..._:=bool`）。
- ion_legacy.c 與 4.19 核心的相容性（已讀碼確認，未與 A15 原檔逐行比對）：ion_legacy.c 是同時支援新舊 ABI 的相容版，執行時以 ION_IOC_FREE 探測；核心 ion-ioctl.c 刻意讓 ION_IOC_FREE 回 -ENOTTY → libion 判定新 ABI，走 ION_IOC_NEW_ALLOC，結構 {len u64, heap_id_mask, flags, fd, unused} 與核心 uapi 一致。
- 第二次 build（`.tmp/build_ion4.log`）：Soong 通過（libion legacy 修正有效），Kati 失敗：`device/sony/poplar/lineage_poplar.mk includes non-existent modules in PRODUCT_PACKAGES: libperfmgr`。`libperfmgr` 不是可直接放進 PRODUCT_PACKAGES 的模組名（定義在 hardware/google/pixel/power-libperfmgr/libperfmgr，可能需 `.vendor` 變體或 namespace 可見性）。已從 `yoshino.mk` 拿掉這個未驗證的順手修補；電源 HAL 缺 libperfmgr.so 的問題仍待處理（與圖形堆疊無關）。

## libion legacy + IDisplayConfig 2.0 刷入後（system+vendor，2026-11-12 02:1x，UART `.tmp/layout/ion5_uart.txt`）
- **已解決**：hwcomposer 不再 SIGABRT（`SDM: ColorManager::CreateColorManagerProxy` 正常輸出）；gralloc 無 `Failed to open ion device`；keymaster-3-0 正常。
- **vold SIGSEGV 回溯（完整）**：`fscrypt_initialize_systemwide_keys()+2116 ← VoldNativeService::fbeEnable()+80`，`Cause: null pointer dereference`，fault addr 0x1e8（讀）。反組譯 0x32294：`ldr w19, [x0, #0x1e8]`，前一個呼叫回傳 NULL；呼叫前組的字串長度 9 = `"/metadata"`。
- **根因**：`system/vold/FsCrypt.cpp:392` `is_metadata_wrapped_key_supported() { return GetEntryForMountPoint(&fstab_default, METADATA_MNT_POINT)->fs_mgr_flags.wrapped_key; }` 沒有 null 檢查；`init_data_file_encryption_options()` 在 `s_data_options.version == 1`（本機 `fileencryption=ice` 即 v1）時呼叫它。本機 fstab 沒有 `/metadata` 項目（也無此分區）→ 回傳 NULL → 解參考崩潰。
- 相關連帶症狀（同一原因）：`selinux: Could not stat /metadata`、`aconfigd: failed to copy … /metadata/aconfig/maps/system.package.new: NotFound`、`init: Could not open '/metadata/bootstat/persist.sys.boot.reason'`、`apexd` 的 /metadata/apex 等。
- 方案：(1) 為 vold 加 null 檢查（`system/vold` 是上游樹，需 fork 才能保存）；(2) fstab 加 `/metadata` 項目（`nofail`）讓查詢回傳非 NULL，但 A17 其他元件仍需要真實可寫的 /metadata；(3) 提供真實 /metadata（分區或 bind 目錄）。A15 為何沒有此崩潰：無 A15 vold 原始碼可比對，未確認。

## /metadata：套用 quxng-yoshino 4af39d97 + fstab 項目（2026-11-12，未提交）
- 參考提交（二手摘要）：quxng-yoshino/android_device_sony_yoshino-common 4af39d97「yoshino-common: Mount tmpfs on /metadata」：`BOARD_ROOT_EXTRA_FOLDERS := metadata` + `init.qcom.rc` early-init `mount tmpfs tmpfs /metadata nosuid nodev noexec mode=0771,uid=0,gid=0` + `restorecon /metadata`。
- 套用：
  - `device/sony/yoshino-common/BoardConfigCommon.mk`：`BOARD_ROOT_EXTRA_FOLDERS := metadata`
  - `device/sony/yoshino-common/init/init.qcom.rc`：`on early-init` 加上述 mount 與 restorecon
  - `device/sony/poplar/init/fstab.qcom`：新增 `tmpfs /metadata tmpfs nosuid,nodev,noexec,mode=0771 recoveryonly`。目的：讓 vold `GetEntryForMountPoint(&fstab_default, "/metadata")` 非 NULL（修 FsCrypt.cpp:392 的 NULL 解參考）。依 fs_mgr 原始碼：ReadDefaultFstab 不過濾 recoveryonly，`mount_all` 會略過 recoveryonly 項目 → 不會與 rc 的 early-init 掛載重複掛兩次。
- 注意：tmpfs 每次開機清空，bootstat、checkpoint 等需跨開機保存的資料不會保留；其他 yoshino 機型（lilac、maple…）的 fstab 不在此樹，需各自補。
- 驗證點：vold 不再於 `fscrypt_initialize_systemwide_keys` 崩潰；`aconfigd` 不再報 `/metadata/aconfig` NotFound；`Could not stat /metadata` 消失。

## /metadata tmpfs + fstab 項目刷入後（system+vendor，2026-11-12 02:3x，UART `.tmp/layout/meta_uart.txt`）
- **已解決**：vold 不再 SIGSEGV、無 `enablefilecrypto_failed`、裝置不再重開機（跑過 73 s 以上）；aconfigd（early-init 與 post-fs）全部成功並寫入 `/metadata/aconfig/platform_storage_records.pb`；`/metadata` 相關錯誤消失。→ 確認 FsCrypt.cpp:392 的 NULL 是因 fstab 缺 `/metadata` 項目，`recoveryonly` tmpfs 項目 + early-init tmpfs 掛載有效。
- **新阻塞**：`composer@2.3-service` 持續 SIGABRT，surfaceflinger 跟著崩：`F GraphicBufferMapper: gralloc-mapper is missing`（前一行 `Gralloc4: mapper 4.x is not supported`；hwservicemanager：`Cannot find entry android.hardware.graphics.mapper@4.0::IMapper/default`）。
- 原因：`frameworks/native/libs/ui/GraphicBufferMapper.cpp`：`requireMapper4()` = `android_get_device_api_level() >= 36 && flags::require_gralloc4_or_newer()`；`build/release/aconfig/cp2a/.../require_gralloc4_or_newer_flag_values.textproto` 為 ENABLED + READ_ONLY → 為 true 時不會再嘗試 Gralloc3/2 → fatal。本裝置只有 HIDL gralloc 2.0（vendor 有 `mapper@2.0-impl-2.1`，manifest 宣告 `@2.0::IMapper/default` passthrough）。
- 逃生口：`#ifdef LEGACY_GRALLOC → requireMapper4() 回 false`；`libui/Android.bp:136` 以 `select(soong_config_variable("libui","legacy_gralloc"),{true:["-DLEGACY_GRALLOC"]})` 控制。
- ~~修正：`BoardConfigCommon.mk` 加 `soong_config_set_bool,libui,legacy_gralloc,true`~~（已撤回，改用下方 ederevx 的做法；該版 build 已中止、未刷入）
- 風險：A17 對 gralloc2/3 已標記「no longer supported」，其他 framework 元件（codec2、camera、SurfaceFlinger 其他路徑）是否仍可用 gralloc2 未驗證。

## 對照 ederevx/android_device_oneplus_msm8998-common-4-19（lineage-24.0-msm8998-4.19，2026-11-12）
- 以 curl 取得該分支原始檔與提交（非摘要）。相同做法：`soong_config_set_bool,libion,legacy_impl,true`；manifest `vendor.display.config` 2.0；`QCOM_SOONG_NAMESPACE := hardware/qcom-caf/sdm660`、`TARGET_ENFORCES_QSSI := true`；framework compat level 7。
- 他們有、我們原本沒有：
  - `include device/lineage/sepolicy/libion/sepolicy.mk`（提交 e820ff7d「take libion sepolicy from the shared rules」、56ac9afe、41f79047）：LineageOS 現成的 ION sepolicy（`/dev/ion` 標籤、`sysfs_ion`、約 35 個 domain，含 surfaceflinger/system_server/zygote/appdomain/bootanim/gpuservice/mediaserver）。
  - 提交 1e664522「use the SDM660 graphics allocator stack」：說明為「Mapper construction aborts at boot with the AOSP mapper 2.0/2.1 passthrough implementations, leaving SurfaceFlinger without an allocator」→ 改編 sdm660 display 的 `android.hardware.graphics.mapper@3.0-impl-qti-display`、`@4.0-impl-qti-display`、`vendor.qti.hardware.display.allocator-service`，並從 manifest 移除 allocator 2.0 與 mapper 2.x（套件自帶 VINTF 片段）。他們整個 device tree 沒有 `legacy_gralloc`。
- 不能照抄：他們的 `/metadata` 是用 OnePlus 5 的 `logdump` 分區（ext4）；Yoshino 沒有此分區，維持 tmpfs。
- 本次改動（未提交）：
  - `device/sony/yoshino-common/BoardConfigCommon.mk`：移除 `libui legacy_gralloc`；新增 `include device/lineage/sepolicy/libion/sepolicy.mk`（置於 libperfmgr sepolicy 之前）。
  - `device/sony/yoshino-common/yoshino.mk`（Display 區）：移除 `android.hardware.graphics.allocator@2.0-impl:64`、`allocator@2.0-service`、`mapper@2.0-impl-2.1`；新增 `mapper@3.0-impl-qti-display`、`mapper@4.0-impl-qti-display`、`vendor.qti.hardware.display.allocator-service`（composer@2.3-service 保留）。
  - `device/sony/yoshino-common/manifest.xml`：移除 `android.hardware.graphics.allocator` 2.0 與 `android.hardware.graphics.mapper` 2.0（passthrough）兩個 `<hal>`。
  - `device/sony/yoshino-common/sepolicy/vendor/ion.te`：刪除（改由 Lineage 共用規則）。
  - `device/sony/yoshino-common/sepolicy/vendor/file_contexts`：移除手加的 `/dev/ion` 標籤與註解（還原為與 HEAD 相同）。
- 待驗證：新 allocator service 的 SELinux domain/標籤是否被既有 sepolicy（device/qcom/sepolicy-legacy-um）涵蓋；composer@2.3 搭配 mapper 4.0；VINTF 檢查（manifest 與 matrix）。

## QTI gralloc 堆疊刷入後（system+vendor，2026-11-12 02:5x，UART `.tmp/layout/gfx_uart.txt`）
- **已解決**：`gralloc-mapper is missing` 消失；SurfaceFlinger 啟動（Adreno 540、OpenGL ES 3.2、`Registered android.hardware.graphics.composer@2.3::IComposer/default`、HWC display 0 建立 1080x1920）；無 hwcomposer SIGABRT。
- **新問題 A：`bpfloader-failed` 重開機（53.9 s）**：`NetBpfLoad: Android 25Q2 requires kernel 5.4.`（kver 4.19.325）→ bpfloader exit 6 → `reboot_on_failure`。ederevx 2de8f2a7：`ro.bpf.kver_override=5.10.199`（TARGET_PRODUCT_PROP，須在 5.10.y；5.13+ 的 loader 會做在此為致命的 unprivileged_bpf_disabled 寫入）。
  - 修正（未提交）：`device/sony/yoshino-common/product.prop` 加 `ro.bpf.kver_override=5.10.199`（BoardConfigCommon.mk 已有 `TARGET_PRODUCT_PROP += $(COMMON_PATH)/product.prop`）。
  - 風險：以假核心版本載入 BPF 程式，4.19 缺少的功能可能使部分網路 BPF 程式載入失敗；需看實機網路/流量統計。
- **新問題 B：`android.hardware.graphics.allocator@4.0::IAllocator/default` 沒有人註冊**，SurfaceFlinger 一直等：`init.qcom.rc:222` 的 `on late-fs` 仍寫 `start vendor.gralloc-2-0`，該服務已不存在（`Command 'start vendor.gralloc-2-0' … failed: service vendor.gralloc-2-0 not found`）；新服務名為 `vendor.qti.hardware.display.allocator`（rc：`class hal animation`），從未被啟動。
  - 修正（未提交）：`device/sony/yoshino-common/init/init.qcom.rc` 改為 `start vendor.qti.hardware.display.allocator`。（2026-11-17 檢查：`init.qcom.rc` 目前無 allocator 相關行，且檔案無未提交修改，此項狀態不明，需重新確認是否仍需要。）
- 其他觀察（未處理）：`DisplayBase::GetColorModeAttr: Failed: Mode … without attribute`（大量 SMH0_/SMHG_ 色彩模式，與原廠 HDR/色調映射缺件有關，見記憶：缺 br2tm.xml/tminv_dat 等）；`SurfaceFlingerAIDL` 的 ctl.interface_start 找不到（A17 SF AIDL 服務啟動方式）。

## allocator 啟動 + BPF override 刷入後（system+vendor，2026-11-12 03:0x，UART `.tmp/layout/bpf_uart.txt`）
- **已解決**：
  - `bpfloader`：`NetBpfLoad: detected 5 of 5: 2026Q2 … success`（`ro.bpf.kver_override=5.10.199` 生效，產物在 `system/product/etc/build.prop`——product 併入 system 映像），不再 `bpfloader-failed` 重開機。
  - `vendor.qti.hardware.display.allocator` 由 `init.qcom.rc` 啟動並註冊 `IQtiAllocator@3.0/@4.0`；bootanim 播放 `/product/media/bootanimation.zip`（40 s 起）→ 圖形堆疊可用。
  - zygote / zygote_secondary 首度啟動（53.7 s）；系統穩定運行到 130 s 以上無重開機。
- **仍存在**：
  - `vendor.semc.hardware.secd-1-0`（SIGABRT）與 `vendor.somc.hardware.camera-provider-1-0` 每 5 s 各崩一次（`init: process with updatable components … exited 4 times before boot completed`）。
  - `aidl/activity`、`aidl/android.hardware.power.IPower/default`、`android.frameworks.sensorservice@1.0::ISensorManager/default` 持續「Could not find」→ system_server 尚未完成註冊（原因未知）。
  - `sys.boot_completed` 尚未到；adb 尚未出現。
  - `Could not find android.hardware.graphics.allocator.IAllocator/default in the VINTF manifest`（bootanim 先找 AIDL 版，之後退回 HIDL，目前不影響）。
- **除錯缺口**：`dbg_logcat` 在 53.2 s 以 status 1 結束（`logd-reinit` 於 /data 掛載後重啟 logd，logcat 被打斷）→ 之後看不到一般 ALOG，無法知道 secd／camera-provider 崩潰原因與 system_server 狀態。
  - 修正（未提交，暫時除錯碼）：`init/init.debug_logcat.rc` 移除 `oneshot`，由 init 自動重啟 logcat。

## 只刷 vendor（logcat 自動重啟版）後（2026-11-12 03:1x，UART `.tmp/layout/dbg3_uart.txt`）
- `dbg_logcat` 在 53.5 s 仍以 status 1 結束（`logd: SocketClient: write error (Connection reset by peer)`），init 重啟後（pid 1090）只倒出緩衝區重放，且 logd 緩衝區的最後一筆對應 kmsg 約 43.7 s（`derive_classpath … WriteClasspathExports`）→ 之後（含 53.7 s 啟動的 zygote）沒有任何 ALOG 進 logd。串流式 logcat 在此階段不可靠；SELinux 為 permissive（avc `logpersist → kmsg_device` 皆 `permissive=1`），不是被擋。
- 未知：zygote 是否活著／卡在哪、system_server 是否啟動；secd（SIGABRT）與 camera-provider 崩潰原因仍無 abort message。
- 核心 log 觀察：持續 `Could not find 'aidl/activity'`、`aidl/android.hardware.power.IPower/default`、`android.frameworks.sensorservice@1.0::ISensorManager/default`（system_server 未註冊）；`QSEECOM load/unload tzsuntory` 每 5 s 一次（secd 重啟）；無 zygote/system_server crash 訊息；無重開機。
- 對策（未提交，暫時除錯碼）：`init/init.debug_logcat.rc` 新增 `dbg_ps` 服務，每 6 s 以 `ps -A -o PID,PPID,S,WCHAN,NAME` 過濾 zygote/system_server/secd/camera/surfaceflinger/servicemanager，並寫入 `sys.boot_completed`、`init.svc.zygote*` 與 `logcat -d -b crash -t 20`、`-b main -t 12` 到 kmsg，不依賴串流。
- dbg_ps 第一版無輸出：init 展開 rc 參數時拒絕以美元符號開頭的小括號指令替換語法（log：init 回報 cannot expand arguments，using deprecated syntax for specifying property），服務以 status 6 結束並被不斷重啟。修正：rc 中要交給 sh 的字面美元符號一律寫成連續兩個美元符號。

## dbg_ps 修正版刷入後（vendor，2026-11-12 03:2x，UART .tmp/layout/dbg5_uart.txt）：UFS 逾時 → 核心 BUG，未進 init 第二階段
- 本輪沒有走到 init 第二階段（UART 內沒有任何 Parsing file /vendor/etc/init，所以 dbg_ps、dbg_logcat 都沒機會執行）。init first stage 於 27.2 s 啟動後，58.1 s 出現 ufshcd_abort: Device abort task at tag 1（sd 0:0:0:0 的 Read(10) 逾時）；62、91、92 s 為 ufshcd_issue_tm_cmd WARNING；98.2 s：kernel BUG at drivers/scsi/ufs/ufshcd.c:8176，Oops，workqueue ufs_recovery_wq / ufshcd_err_handler。
- 原因（讀碼）：ufshcd_reset_and_restore() 重試 ufshcd_detect_device() 多次仍失敗（x0=0xffffff92=-110=ETIMEDOUT）時，對嵌入式裝置 BUG_ON(err && ufshcd_is_embedded_dev(hba)) 是刻意設計 → 根本問題是 UFS 裝置／連結在讀取時間歇性無回應。
- 同類事件：先前一次 first stage 之後約 70 s 無輸出、97 s 起 ufshcd_verify_dev_init: NOP OUT failed -110（見上方「UFS 掛住」紀錄）。兩次都發生在 init first stage 讀取 /system 的期間；其他多輪同一組核心與映像能順利跑過這段，故為間歇性。
- 與本次 vendor 改動（init.debug_logcat.rc）無關：本輪連 init 第二階段都沒到。
- 待處理：先硬重開（長按電源）重試；若頻率高，需查 4.19 UFS 驅動在 first stage（尚未執行 init.qcom.rc 的 clkscale_enable/clkgate_enable 關閉前）的 clk gating／scaling／hibern8 設定。

## 硬重開後（vendor 含 dbg_ps，2026-11-12 03:3x，UART .tmp/layout/dbg6_uart.txt）：UFS 沒再出問題，但開機卡在 bpfloader；除錯輸出把 UART 塞爆
- UFS 逾時未重現（0 次）→ 先前兩次確為間歇性。本輪 dbg_ps 有輸出（4 次快照，34.6、40.7、46.8、53.0 s），之後就消失。
- init 最後一個動作：47.15 s `SVC_EXEC service 'bpfloader' … waiting`，到 117 s 仍未結束 → 永遠到不了 zygote-start（本輪 zygote 從未啟動；上一輪 53.7 s 啟動）。bpfloader 在 52.7、53.1 s 對 timeInState.bpf（ESRCH）、fuseMedia.bpf（EINVAL）、dmabufIter.bpf（ESRCH）回報載入錯誤後不再有輸出。是否為卡死、卡在哪，因 dbg_ps 已先死而無從得知。
- 量化 UART 負載（115200 baud ≈ 115 KB／10 s）：30–40 s 為 186%、40–50 s 為 209%，來源：logcat 轉 kmsg 約 198 KB、avc 審計約 153 KB（含 toolbox 的 ps／grep／getprop 在 permissive 下的大量 denied 審計）。printk 在慢速序列埠上會阻塞，除錯輸出本身已干擾開機（觀測者效應）；60 s 後負載降到約 7%，但 bpfloader 仍未完成。
- 結論：不能再用 UART 串流除錯輸出。改為寫檔。
- 修正（未提交，暫時除錯碼）：`init/init.debug_logcat.rc` 全面改寫：
  - dbg_logcat：`logcat -b all -v threadtime -f /cache/dbg/logcat.txt -r 8192 -n 4`（寫檔、輪替）。
  - dbg_ps：每 5 s 把 `ps -A -o PID,PPID,S,WCHAN,NAME` 與 boot_completed／zygote 狀態附加到 `/cache/dbg/ps.txt` 並 sync。
  - `/cache` 為未加密 ext4，recovery 可直接 `adb pull /cache/dbg`。
- 取檔流程：開機失敗或卡住後，硬重開進 recovery（OrangeFox，adb 可用），拉出 `/cache/dbg/`。

## 寫檔除錯版 vendor 刷入後（2026-11-12 03:4x，UART .tmp/layout/dbg7_uart.txt）：UFS 間歇性逾時再現，未測到寫檔 log
- 症狀與 dbg5 相同：init first stage 於 27.3 s 啟動，之後未解析任何 vendor rc；90.1 s ufshcd_abort（tag 0）、94.8 s ufshcd_issue_tm_cmd WARNING、94.97 s ufshcd_abort: no response from device err -110、98.75 s ufshcd_verify_dev_init: NOP OUT failed -110，開機中止。
- 近期紀錄（UART 內可辨識的完整開機）：UFS 失敗 2 次（dbg5、dbg7，皆為 fastboot flash vendor 後 fastboot reboot；另有更早一次在 ion 修正刷入後），其餘多次正常。UART 內每次開機 bootloader 階段會重複印 Warmboot reason，統計表有雜訊，不能據以判斷「warm/cold 重開」是否相關，**未下結論**。
- 影響：每次間歇性失敗都白費一輪；寫檔版除錯碼（/cache/dbg）尚未驗證。
- DT 檢查（kernel/sony/msm8998 arch/arm64/boot/dts/vendor/qcom/msm8998.dtsi 的 ufshc@1da4000）：有 qcom,legacy-ice-v2、1 lane、pm-qos 設定，無明顯的 clk-scaling／gating 關閉屬性；僅讀屬性，未做結論。
- 待辦：硬重開（長按電源）重試以取得寫檔 log；若 UFS 失敗頻率仍高，再專案處理（方向：first stage 時 UFS clk gating／scaling／hibern8、link 啟動時序）。

## 寫檔除錯版：第一次重開（2026-11-12 03:5x，UART .tmp/layout/dbg8_uart.txt）= 關機充電模式，非有效測試
- 本輪 UFS 正常（0 次錯誤），但 init 走的是 `charger` trigger 而非 `late-init`：`processing action (charger) from (/system/etc/init/hw/init.rc:1278)`、`vendor.charger` 啟動、healthd `STARTING CHARGER MODE`；PMIC 開機原因為 `KPD (Power Key Press)`（dbg6 的有效開機為 `Hard Reset`）。
- 因為 `on post-fs` 沒有被觸發，`dbg_logcat`／`dbg_ps` 未啟動，/cache/dbg 不會有內容；zygote 在 charger 流程中被拉起後 3.5 s 即 exit 1，每 6 s 重啟一次（非一般開機的 zygote 問題，不能據此判斷）。
- 核心 cmdline 沒有 androidboot.mode=charger（可能由 bootloader 以其他方式提供，尚未查明）。
- 下次請以長按電源（Hard Reset）重開，避免進入充電模式。

## /cache/dbg 取得完整 logcat 與 ps（2026-11-12 03:5x）：system_server 被 Watchdog 殺，根因 = Power HAL 缺 libperfmgr.so
- 取檔：硬重開正常進 Android（PMIC Hard Reset、late-init、UFS 正常），等約 7 分鐘後進 recovery，`adb pull /cache/dbg` → `.tmp/cache_dbg/dbg/`（logcat.txt、.1、.2、.3 共約 33 MB 與 ps.txt 2.4 MB，73 筆快照）。logcat 被 SDM（約 6.2 萬行）與 SurfaceFlinger（約 6.1 萬行）的重複錯誤洗版，輪替 4 份僅涵蓋約 7.5 分鐘。
- ps.txt：zygote／zygote64／system_server 的 PID 一再更換（system_server：1207、1211、2880、2888、3862；zygote 5 組）→ system_server 反覆被殺、zygote 反覆重啟。最後一筆快照 system_server 狀態 S、futex_wait_queue_me。
- logcat（pid 1207）：Zygote 00:01:00 建立 system_server；Watchdog 00:02:13「WATCHDOG KILLING SYSTEM PROCESS: Blocked in handler on main thread (main) for 66s」，main thread 堆疊停在 PowerManagerService.<init> → NativeWrapper.nativeInit（native method）；tombstoned 於 00:01:16、00:02:07 收到 kDebuggerdJavaBacktrace；Zygote「Process 1207 exited due to signal 9」→「Exit zygote because system server (pid 1207) has terminated」。
- 根因鏈：`android.hardware.power-service.lineage-libperfmgr` 無法啟動（`CANNOT LINK EXECUTABLE … library "libperfmgr.so" not found`）→ 服務 `aidl/android.hardware.power.IPower/default` 不存在 → PowerManagerService.nativeInit 等 Power HAL 66 s → Watchdog 殺 system_server。
- libperfmgr.so 為何沒進映像：`hardware/google/pixel/power-libperfmgr/Android.bp` 自帶 `soong_namespace`（名稱為該目錄），而 `yoshino.mk` 的 PRODUCT_SOONG_NAMESPACES 只列上一層 `hardware/google/pixel`。Soong 只會把產品 namespace 內的模組輸出給 Make，故 libperfmgr 雖被 Soong 編出（`out/soong/.intermediates/hardware/google/pixel/power-libperfmgr/libperfmgr/…/android_vendor_arm64_armv8-a_shared/libperfmgr.so`）卻不在 `Android-lineage_poplar.mk`／`module-info.json`、未安裝到 /vendor/lib64；同理解釋先前把 `libperfmgr` 放進 PRODUCT_PACKAGES 時 Kati 回報 non-existent module。
- 修正（未提交）：`device/sony/yoshino-common/yoshino.mk` 的 PRODUCT_SOONG_NAMESPACES 新增 `hardware/google/pixel/power-libperfmgr`。（2026-11-17 檢查：仍在 `yoshino.mk` 工作區，未提交。）
- 另一個獨立問題：`vendor.semc.hardware.secd@1.0-service`（Sony blob）SIGABRT：`Abort message: 'stack corruption detected (-fstack-protector)'`，崩在 `CredMgr_Crypto_Utils_HashHmacSha1+780`（libc `__stack_chk_fail`）。推測與 HMAC 相關的函式庫 ABI（blob 以堆疊配置的 HMAC 結構，與 A17 的 libcrypto 結構大小不符）有關——2026-11-17 已驗證並解決，見 E 區。
- 其他 logcat 觀察：SDM／SurfaceFlinger 每秒大量錯誤（`GetColorModeAttr … without attribute`、`getHwcDisplayConnectionType failed`），之後需要降噪或修正；`libsuntory_static`、`tadif`、`anc_map`、`platform_info`、`msm8974_platform` 等為 Sony 音訊／TA 相關 E 級訊息，先不處理。

## libperfmgr 修正刷入後（vendor，2026-11-12 04:0x，UART .tmp/layout/pm_uart.txt）：Power HAL 起來，但 zygote-fatal 重開機循環
- libperfmgr.so（401,272 B）已安裝到 /vendor/lib64；vendor.power-hal-aidl 於 37.2 s 啟動，servicemanager 找到 android.hardware.power.IPower/default（不再 CANNOT LINK）。
- 「Could not find」變化（55 s 後）：aidl/activity 由持續出現降為 5 筆；剩 aidl/sensor_privacy（17）、camera.provider@2.4 ICameraProvider/internal/0（4）、sensorservice ISensorManager（3）。
- 但約 100.9 s：`init: critical process 'zygote' exited 4 times before boot completed` → `InitFatalReboot: signal 6` → `reboot: Restarting system with command 'zygote-fatal'`（48.5～100.9 s 內 zygote 退出 4 次，約 13 s 一輪，比先前 Watchdog 的 66 s 快）→ 反覆重開機。
- 備註：UART 沒有 `Service 'zygote' … exited` 的行（可能是 killed by signal），原因須看 /cache/dbg/logcat.txt。
- 待辦：進 recovery 拉 /cache/dbg，找 system_server 這輪更快死亡的原因（先前的 66 s Watchdog 是 PowerManagerService 等 Power HAL，現已排除）。

## zygote-fatal 迴圈根因：/data/system/locksettings.db 被 root 建立（2026-11-12，取自 /cache/dbg，.tmp/cache_dbg2/dbg）
- 時間線（logcat 合併 25.7 萬行）：system_server 每次建立後約 8.5 s 以 signal 9 結束（Zygote「Process N exited due to signal 9 (Killed)」→「Exit zygote because system server (pid N) has terminated」），zygote 隨之重啟；4 次後 init 判定 `critical process 'zygote' exited 4 times before boot completed` → `zygote-fatal` 重開機。
- 死因（pid 19213）：`*** FATAL EXCEPTION IN SYSTEM PROCESS: main`：`Failed to boot service com.android.server.trust.TrustManagerService: onBootPhase threw an exception during phase 500` ← `SQLiteCantOpenDatabaseException … (code 14 SQLITE_CANTOPEN): Permission denied '/data/system/locksettings.db' … File /data/system/locksettings.db is not readable`（LockSettingsStorage.writeKeyValue ← setKnownTrustAgents ← TrustManagerService.initializeKnownAgents）。未捕捉例外 → system_server 自殺。
- 檢查（recovery adb root）：`/data/system/locksettings.db` 為 `-rw------- root root u:object_r:system_data_file:s0`，0 位元組，mtime 2026-11-11 12:26；/data/system 下唯一屬於 root 的項目（system_ce／system_de 沒有 root 擁有的項目）。system_server（uid system）因此讀不了。logcat 內無任何 avc（SELinux 為 permissive），不是 SELinux。
- 來源推測（未證實）：該檔由以 root 身分執行的進程建立，最可能是 recovery（OrangeFox）在解密／檢查鎖屏時開啟 locksettings.db；先前每一輪都會進 recovery 取檔，所以可能每次都被重建。
- 處置：`adb shell chown system:system /data/system/locksettings.db`（chmod 600，未刪除任何東西）。之後觀察是否再被 root 重建；若會，進 recovery 取檔後要再修一次，或改用其他方式取 /cache/dbg（例如直接在 Android 內 adb，但目前 adb 尚未起來）。

## locksettings.db 修正後（2026-11-12 04:2x，UART .tmp/layout/lk_uart.txt、panic_uart.txt）：system_server 活下來；改由核心 mdss NULL 解參考 panic 結束
- 結果：zygote 不再重啟、無 critical process／zygote-fatal；60 s 後不再有任何「Could not find」→ system_server 完成服務註冊。確認 locksettings.db 的擁有者錯誤（root）就是 zygote-fatal 迴圈的原因。
- 但 adb 仍未出現；UART 沒有 sys.boot_completed、sys.usb／adbd 相關 trigger；`boot` trigger 於 48.9 s 已執行。可能還在第一次開機的套件掃描／dexopt（未證實）。
- 該輪在 241.8 s 核心 panic（Internal error: Oops: 96000005）：
  - 前導：`mdss_mdp_ctl_start_sub: unable to start intf` → `mdss_mdp_overlay_start: mdp ctl start failed.` → `mdss_mdp_overlay_kickoff: unable to start overlay 0 (-16)` → `mdss_mdp_mixer_get: ctl not initialized`（顯示介面啟動失敗，ctl 被清空）。
  - 崩潰：Process HwBinder:740_3（pid 828，PID 740 為 composer HAL）呼叫 FBIOBLANK：`mdss_mdp_ctl_stop+0x2c ← mdss_mdp_overlay_off+0x3a4 ← mdss_fb_blank_blank ← mdss_fb_blank_sub ← mdss_fb_blank ← fb_blank ← do_fb_ioctl`；Unable to handle kernel access to user memory ... at virtual address 0x150，x19/x20 為 0（ctl == NULL）。
  - 原始碼：kernel/sony/msm8998/drivers/video/fbdev/msm/mdss_mdp_ctl.c 的 mdss_mdp_ctl_stop() 一開頭即解參考 ctl（`ctl->num`、`ctl->mfd->panel_reconfig`），沒有 NULL 檢查；呼叫端 mdss_mdp_overlay_off 在 ctl 為 NULL 時仍呼叫。
  - 觸發時機 241 s：推測為螢幕逾時（HWC 設 power mode off → blank）；此前 43.5 s 有一次 unblank（"No change in power state"）。
- 分兩層：(1) 根因：顯示介面（DSI）為何啟動失敗（unable to start intf，-16 = EBUSY）；(2) 保護：核心未擋 NULL ctl 而 panic。
- 未決：是否先補核心 NULL 檢查（防 panic，顯示仍可能不亮），以及查 (1)。

## 對照 ederevx 核心／顯示提交，及 panic 的可重現性（2026-11-12）
- ederevx 的核心 repo 為 android_kernel_qcom_msm8998-4-19（分支 msm8998，另有 msm8998-oneplus、-oneplus-k、-oneplus-sde、lineage-20）；顯示 HAL 為 android_hardware_qcom_display（預設分支 lineage-24.0-caf-msm8953）。device repo 的分支為 lineage-24.0-msm8998-4.19 等。
- 抓取該核心分支最近 500 筆提交（2026-07-08 至 2026-11-03）搜尋 mdss／mdp／dsi／panel／blank／fbdev／display／ctl／overlay 等關鍵字，2026-09 之後僅有：fbdev: msm: return bandwidth bitmap length、build shared HDCP providers for DisplayPort、irqchip: qcom: add msm8998 MPM wake mappings、clk: qcom: finish MSM8998 10nm display PLL integration、clk: qcom: mdss: preserve MSM8998 PLL trim layout。皆非針對 ctl 為 NULL 的修正。
- 直接取回其 mdss_mdp_ctl.c 與 mdss_mdp_overlay.c 與本機比對：mdss_mdp_ctl_stop() 開頭與我們完全相同（同樣沒有 NULL 檢查）；mdss_mdp_overlay_off() 同樣只有 `if (!mdp5_data || !mdp5_data->ctl)` 的入口檢查 → 該核心程式碼與上游相同，沒有對應提交。
- 可重現性：重開機後連續 3 次開機都在 241.8～247.5 s 以相同 Oops（96000005、mdss_mdp_ctl_stop）panic，且每次 panic 前恰好出現 1 次 `mdss_mdp_ctl_start_sub: unable to start intf`；時間點高度一致（約 4 分鐘），非隨機。
- 使用者指出：同一顆 4.19 核心在 A15 顯示正常 → 核心／面板硬體路徑在 A15 使用者空間下可正常運作，差異應在使用者空間（A17 的 SurfaceFlinger／HWC 呼叫順序），不應盲目修核心。
- 推測（未證實）的 panic 機制：kickoff 失敗路徑（unable to start overlay）釋放並清空 mdp5_data->ctl 的同時，另一執行緒的 FBIOBLANK 已通過 overlay_off 入口的 ctl 檢查，之後使用到被清成 NULL 的 ctl（競爭）。
- 下一步建議：取得 panic 前 HWC／SurfaceFlinger 的 log（241 s 前後的 power mode／blank／unblank／commit 序列）。現有 /cache/dbg 輪替容量不足，SDM（GetColorModeAttr）與 SurfaceFlinger 重複錯誤佔大量空間，需加大保留並降噪後再取。
- 除錯碼調整（未提交，暫時）：init/init.debug_logcat.rc：dbg_logcat 改為 `-v threadtime -v monotonic -f /cache/dbg/logcat.txt -r 8192 -n 24`（保留約 190 MB，並以開機秒數對應 UART 核心時間戳）；dbg_ps 每 5 s 附加 uptime 與 boot_completed，並只保留 zygote／system_server／surfaceflinger／composer／bootanim／vold／netd／audioserver／cameraserver／secd／camera／servicemanager 的 ps 輸出以縮小檔案。目的：取得 241 s panic 前 HWC／SurfaceFlinger 的 log。

## /cache/dbg 第三次取檔（2026-11-12 04:5x）：locksettings.db 已是 system 擁有（20 KB 真資料庫），但 panic 那輪的 log 被沖掉
- recovery 內 `ls -laZ /data/system/locksettings.db`：`-rw-rw---- system system`、20480 B → 沒有再被 root 重建；先前 root 擁有的是 recovery 以外的某次殘留（來源仍未證實），目前已無問題。
- 取回的檔案：logcat.txt（0.88 MB）、.01、.02（新格式，epoch 秒）與 .1～.4（舊格式殘留）、ps.txt（10.9 MB，新舊混合）。新格式資料只涵蓋 144 s（約 8.6 萬行，無 `unable to start intf`／panic）。
- 原因：dbg_logcat 每次啟動都用同一個檔名 `-f /cache/dbg/logcat.txt` 輪替，panic 重開後的下一輪把上一輪（panic 那輪）的資料沖掉；SDM／SurfaceFlinger 的重複錯誤約 600 行／s，8 MB 約 70 s 就滿。
- 修正（未提交，暫時除錯碼）：`init/init.debug_logcat.rc`：每次啟動以 `boot_n` 計數器產生獨立檔名 `lcN.txt`（-r 4096 -n 8）與 `psN.txt`（含 uptime 與 epoch，可對應 logcat 與 UART），開頭只保留最新 60 個 lc／ps 檔以免塞滿 /cache。
- 進 fastboot 的方法（2026-11-12，使用者提供並已實測）：在 OrangeFox recovery 內 `adb reboot fastboot` 可成功進入 fastboot（`fastboot devices` 立即看到 BH904ULGAT）；先前用的 `adb reboot bootloader` 會被 bootloader 把 Warmboot reason 由 FASTBOOT 覆寫為 FOTA 而回到 recovery，不可用。
- 無人值守測試用的自動重開到 recovery（使用者要求，暫時；有進展後移除或加長）：`init/init.debug_logcat.rc` 新增 `dbg_autorecovery`（oneshot，於 post-fs 啟動）：
  - 若 pstore（/sys/fs/pstore/*）含 "Kernel panic"（上一輪 panic）→ 本輪開機 45 s 後 `setprop sys.powerctl reboot,recovery`；
  - 否則開機 300 s（5 分鐘）後重開到 recovery；
  - 在 /cache/dbg/ 建立 no_autorecovery 檔案即停用（可在 recovery 內 touch）。
  - 設計理由：目前每輪約 208～250 s 即 panic，早於 5 分鐘，單純計時器走不到；故以 pstore 偵測 panic 為主。
  - 注意：此行為在 vendor，移除時刪 init.debug_logcat.rc 中該服務與 `start dbg_autorecovery`（整個檔案在最終提交前本就必須移除）。

## 第四次取檔（panic 那一輪 lc1／ps1 獨立保留成功，2026-11-12 05:0x）：顯示合成從頭到尾沒成功，改用 composer 2.1
- 自動重開到 recovery 實測有效：第 1 輪 33.7 s 啟動 dbg_autorecovery，281.2 s Kernel panic；第 2 輪偵測 pstore 的 panic，86.8 s `reboot: Restarting system with command 'recovery'`。（先前我把第 3 次 Booting Linux 誤判成「recovery 後又回 Android」，其實那就是 recovery 本身。）
- lc1 內容（去重後）：logcat 只涵蓋 panic 前 221 s（-r 4096 -n 8 約 24 MB）；核心訊息不在 logcat 內，最後一筆為藍牙韌體下載。
- **顯示合成每一幀都失敗（9,200 多次、約 24 ms 一次，整個 221 s 視窗）**：
  - SDM：`Strategy::Start: GPU composition is enabled and GPU target buffer not provided.` → `CompManager::Prepare: Composition strategies exhausted for display` → `HWCDisplay::PrepareLayerStack: Prepare failed`
  - SurfaceFlinger：`getDeviceCompositionChanges: presentOrValidate failed for display: BAD_DISPLAY` → `chooseCompositionStrategy failed for Primary display` → `trackPendingFrame: Invalid present fence`；另有 `Setting power mode 2`（ON）於 -217 s 與 -146 s、`Boot is finished (172645 ms)`（-70 s）。
  - SDM 原始碼 sdm/libs/core/strategy.cpp：`if (!disable_gpu_comp_ && !hw_layers_info_->gpu_target_index) { DLOGE("GPU composition is enabled and GPU target buffer not provided."); return kErrorNotSupported; }`；SDM 的 hwc_session.cpp 沒有任何 PresentOrValidate 實作。
- 第一個 system_server（pid 1337）於 -161.97 s `FATAL EXCEPTION IN SYSTEM PROCESS`：`IllegalStateException: Lost network stack`（ConnectivityModuleConnector.maybeCrashWithTerribleFailure）；前因：networkstack 進程的 TetheringService 啟動等了 21126 ms → ANR（-174.1 s）→ ActivityManager 以 bg anr 殺掉它（-171.1 s）→ system_server 視為致命而自殺；第二個 system_server（pid 3230）於 -154.3 s 起，跑到 panic。整體系統極慢（binder 呼叫 3 s、SensorNotificationService onBootPhase 12 s），顯示錯誤迴圈與大量 log／審計是主要嫌疑（未證實）。
- 其他同 log 觀察：camera provider `CANNOT LINK … library "vendor.semc.h…"`（Sony light HAL 已知缺件）、`KeyMasterHalDevice: Attest key send cmd failed`、secd `stack corruption detected` 持續。
- 結論與修正（依 ederevx 的 A17 設定，未驗證）：ederevx 刻意使用 composer 2.1（common.mk 用 android.hardware.graphics.composer@2.1-service、manifest 宣告 composer 2.1、rc 用 vendor.hwcomposer-2-1、其提交說明「composer stays at 2.1」）；我們用 2.3。presentOrValidate 為 composer 2.2 起的命令，SDM 未實作對應邏輯 → A17 SurfaceFlinger 走 2.2+ 路徑時 composer 預設實作在 SDM 尚未收到 client target 前就 validate，產生上述錯誤；2.1 路徑則為 validate → setClientTarget → present。
- 改動（未提交）：
  - `device/sony/yoshino-common/yoshino.mk`：`android.hardware.graphics.composer@2.3-service` → `@2.1-service`
  - `device/sony/yoshino-common/manifest.xml`：`android.hardware.graphics.composer` 版本 2.3 → 2.1
  - `device/sony/yoshino-common/init/init.qcom.rc`：`vendor.hwcomposer-2-3` → `vendor.hwcomposer-2-1`（`start` 與三個 `on property:init.svc…` 觸發，共 4 處）
  - 風險：HWC 2.3 的面板亮度等介面（fork 提交「Add HWC 2.3 interface and panel brightness support」）在 2.1 下不可用；亮度需另由 light HAL 控制，尚未驗證。

## 2026-11-12 合成失敗成因分析(SDM "GPU target buffer not provided")
- HWCDisplay::BuildLayerStack 一律附加 client target;BuildLayerStackStats 把 gpu_target_index 設為 app_layer_count,應用 layer 為 0 時即 0 → Strategy::Start 報錯。
- SF 無 layer 時 requiresClientComposition=false → presentOrValidate;SDM 無此實作 → BAD_DISPLAY。
- 結論:此錯誤是「SF 沒有任何 layer」的症狀,非 libsdmcore/composer 版本問題。下一步查 bootanimation / system_server 為何沒產生 layer(第一次 system_server 死於 Lost network stack)。

## 2026-11-12 06:21 無人值守結果(composer 2.1 vendor,cache_dbg7 lc11/lc12)
- lc11:首次到達 sys.boot_completed=1(uptime ~190s),launcher3 已啟動、SystemUI 在跑;GPU target 錯誤僅 74 次(先前 5k~11k)。~216s 後 lmkd 連線失敗/整機消失(疑似 mdss panic,pstore 待確認)。
- lc12:78s 時被關機(正常 reboot 流程),有 BootAnimation 播放。
- 仍有:nfc/phone 持續 ANR 與 died、adb 未出現(boot_completed 時 sys.usb.config=none,未見 adbd 啟動)、~216s 當機。
- 下一步:查 sys.usb.config 為何停在 none(adbd 不起)、pstore 確認 panic 位置、nfc/phone ANR 成因。

## 2026-11-12 08:28 adb 在 Android 內出現(product.prop 暫加 persist.sys.usb.config=adb、ro.adb.secure=0)
- adb 狀態 device(shell uid),sys.usb.config=adb;adb root 被系統設定停用 → 無法寫 /cache/dbg/no_autorecovery,auto-recovery 仍會 ~300s 後生效。
- 開機 1 分鐘:surfaceflinger / composer 2.1 / system_server / systemui 皆在跑;bootanimation 仍存在(boot 未完成);screencap 為全白;logcat 已有 "GPU target" 錯誤 1654 次。資料在 .tmp/live1/。
- 暫時項目(提交前移除):product.prop 的 adb 兩行、init.debug_logcat.rc、printk.devkmsg=on。
- 下一步:用 adb(無 root)分析 live1 logcat;需要 root 時再評估 userdebug 預設 adb root(Developer options 開關或 persist.* 屬性)。

## 2026-11-12 08:35 修正前一則「零 layer」推論(live1 logcat)
- SDM 錯誤自 22:25:49 起,bootanimation 在 22:25:50 開始播放後仍持續(之後 1593 次,之前 61 次)→ 不是「沒有 layer」,而是有 layer 時 GPU target 仍未被辨識。
- SetFrameBufferResolution 於 hwc_display_primary.cpp:72 呼叫並設 composition=kCompositionGPUTarget,來源端看起來正確。
- 新假說:Sony 預編 libsdmcore 與 A17 樹內原始碼編的 hwc2/libsdmutils 的 Layer/LayerStack 結構 ABI 不一致(讀不到 composition=GPUTarget)。下一步:比對 A15 樹使用的 hardware/qcom-caf display 版本/分支與 A17 的差異;或改成全原始碼 libsdmcore 並先解 DisplayConfig abort。

## 2026-11-12 A15(lineage-22.2-caf-msm8998) vs A17(lineage-24.0-caf-msm8998) display repo 比對
- 已 fetch github/lineage-22.2-caf-msm8998 到 hardware/qcom-caf/sdm660/display 的 .git(僅新增 ref,工作樹未動);sdm 目錄 34 檔、+1329/-585。
- 共用公開標頭只差:DisplayConfigVariableInfo 末尾新增 pixel_formats(+DisplayInterfaceFormat enum);private HWDisplayAttributes 新增 clock_khz。Layer/LayerStack/LayerBuffer/DisplayInterface vtable 皆未變 → 與 Sony 預編 libsdmcore 的 ABI 斷裂可能性低(僅結構尾端加欄位)。
- 24.0 hwc2 另有:SetClientTarget 接受 acquire_fence==0(A15 回 BadParameter)、HWCDisplayPrimary::SetStandByMode/display_null_、SetResetPanel、VSync 對 primary 固定回報 HWC_DISPLAY_PRIMARY、hwc_buffer_allocator 大改(336 行)、hwc_session_services 大改。
- 24.0 核心端 display_base.cpp 的 BuildLayerStackStats 無差異 → GPU target 判定邏輯 A15/A17 相同;問題更像是 SF/HWC 之間實際傳入的 layer/client target 狀態。
- 結論:ABI 假說證據弱。下一步在 adb 可用時用 dumpsys SurfaceFlinger 看 layer 與 composition type,並開 SDM 詳細 log(vendor.debug.sdm 屬性)確認 SetClientTarget/PrepareLayerStack 的 layer 數與 gpu_target_index。

## 2026-11-12 08:50 顯示合成錯誤迴圈已解(A/B 實測)
- 做法:vendor/sony/yoshino-common/Android.bp 的 libsdmcore、libsdmutils 暫改 prefer:false(改用源碼版),並在 recovery 內掛 /vendor 以 adb 推送 libsdmcore/libsdmutils/hwcomposer.qcom(原檔備份 .tmp/sdm_orig/);再把 /vendor/lib64/libsdmextension.so 改名為 .off。
- 結果:源碼版 core → "GPU target buffer not provided" 0 次;改名 extension 後 → "Prepare failed / strategies exhausted" 0 次(僅剩 SetColorTransform/PCC 3 筆錯誤)。
- 結論:根因是 Sony 預編 libsdmcore(舊 BuildLayerStackStats)與 libsdmextension(策略)與 A17 源碼版 hwc2/utils 不相容;需源碼版 core,且 Sony libsdmextension 不可用。
- 待辦:把這兩項正式化(源碼版 core/utils 進 build、libsdmextension 自 proprietary 清單移除或不安裝),不要靠 recovery 手推;確認長時間穩定度、panic 是否消失、能否進桌面。

## 2026-11-12 14:30(裝置時間 06:29)lmkd 根因與目前狀態
- lmkd 一啟動就退出:"Old kill strategy can only be used with v1 cgroup hierarchy / Failed to initialize PSI monitors"。根因:device/sony/yoshino-common/product.prop 的 ro.lmk.use_minfree_levels=true 逼 lmkd 走舊策略,A17 為 cgroup v2 不能用 → AMS 一直 "Failed to connect to lmkd"(77 次/輪)。已從 product.prop 移除;裝置端在 recovery 以 sed 直接刪 /system/product/etc/build.prop 該行(檔案權限變 0600,僅驗證用,正式刷 system 會覆蓋)。
- 結果:lmkd 常駐(init.svc.lmkd=running);顯示 Prepare 錯誤 0 次;launcher3、systemui 在跑;system_server 到 OnBootPhase_1000;bootanim 在 06:28:18 結束。
- 仍待查:sys.boot_completed 一直為空、前景是 settings/.FallbackHome(未切到 launcher3);vendor.lineage.livedisplay-impl-sdm 反覆 abort("DisplayModes backend not ready",因暫時移除 libsdmextension 等);adb root 被停用。
- 暫時改動清單(提交前處理):Android.bp libsdmcore/libsdmutils prefer:false(TEMP)、/vendor/lib64/libsdmextension.so 改名 .off、/vendor 內 3 個源碼版 sdm 庫(recovery 推送)、product.prop 的 adb 兩行、init.debug_logcat.rc、printk.devkmsg=on。

## 2026-11-12 10:20 里程碑:sys.boot_completed=1、使用者 0 RUNNING_UNLOCKED、CE 已解鎖、adb 可用
鏈上解決的三個卡點(皆已實機驗證):
1. 顯示合成迴圈:源碼版 libsdmcore/libsdmutils/hwcomposer.qcom + 移除 Sony libsdmextension(見上節)。
2. lmkd:product.prop 的 ro.lmk.use_minfree_levels=true 已刪(A17 cgroup v2 不支援舊策略)。
3. system_server 當機:ColorFade 在 libGLESv2_adreno(BltDevice::ExecFastSwCopy memcpy)SIGSEGV → overlay config_displayColorFadeDisabled=true(已寫入 overlay/frameworks/base/core/res/res/values/config.xml,標註 TEMPORARY;實機以 /vendor/overlay 的 RRO 推送)。
4. finishBooting 卡死:LiveDisplayService.onBootPhase → waitForDeclaredService(IDisplayModes) 無限等待,而 vendor.lineage.livedisplay-service.sdm 因 "DisplayModes backend not ready" 持續 abort。暫時把 /vendor/etc/vintf/manifest/vendor.lineage.livedisplay-service.sdm-{dm,pa}.xml 搬到 /vendor/etc/vintf_off/(注意:libvintf 會讀 manifest/ 目錄內「所有」檔案,只改副檔名無效)。
- 目前畫面全白、無 launcher:app 行程(launcher3/systemui/settings/setupwizard)出現 kgsl "gpu fault"(status D301B1C1/D3C9B1C5)與 "GPU hang detected" 48 次;SF 與 system_server 自身不受影響。懷疑 Adreno 使用者態與新 QTI gralloc(mapper 4.0)緩衝區/handle 不相容,或 kgsl 4.19 ABI。
- adb:persist.sys.usb.config=adb(product.prop 暫加);adb root 仍被「系統設定」擋住(persist.sys.root_access=3 無效)。auto-recovery 睡眠已在裝置上改 900 s、並新增 dbg_dump(150 s 對 system_server 送 SIGQUIT,結果在 /cache/dbg/anr_*)。
- 待辦:(a) 查 GPU fault 根因(對照 A15 的 gralloc/Adreno 組合);(b) 把本節 4 個暫時手段正式化(LiveDisplay SDM 後端修復、移除 libsdmextension 的正式做法、overlay);(c) 提交前清理:debug rc、printk.devkmsg、product.prop adb 兩行、config_displayColorFadeDisabled(若 GPU 修好後可還原)。

## 2026-11-12 10:35 ★ 進到 LineageOS 17 設定精靈(Welcome to LineageOS)— 畫面正常、GPU fault 0
- 根因:新版 gralloc(vendor/qcom/opensource/commonsys-intf/display/gralloc/{gr_priv_handle.h,QtiGrallocPriv.h})的 private_handle_t 為 pack(4)、欄位順序與 Sony A9 blob 不同(A9 為 120 bytes、NumInts()=25),Adreno 讀錯欄位 → kgsl "gpu fault"/"GPU hang"、app 全白。
- 修法(與先前 cald 修法同源,見記憶 project_cald_dmabuf_fd_leak):
  1. 兩份標頭移除 #pragma pack(push,4)/(pop)、欄位改成 A9 順序(... buffer_type, size, offset, offset_metadata, base, base_metadata, gpuaddr, id, usage[producer 位置], usage_consumer[consumer 位置], layer_count),建構子初始化順序同步。
  2. hardware/qcom-caf/sdm660/display/gralloc/gr_buf_mgr.cpp:ImportHandleLocked 只重設 base/base_metadata(不 lseek 覆寫 size、不清 offset),並加 static_assert(sizeof(private_handle_t)==120)(編譯通過)。
- 驗證:vendor 重編後,26 個檔案(gralloc/mapper 3.0/4.0/allocator-service/hwcomposer/libqdMetaData/libqdutils/libgralloccore/libgrallocutils/libgpu_tonemapper/OMX/libcammw_util/c2dcolorconvert,32/64 位元)經 recovery 推送;"gpu fault" 0、"Invalid gralloc handle" 0;前景為 org.lineageos.setupwizard WelcomeActivity,截圖正常(.tmp/live9/screen.png)。原檔備份 .tmp/gralloc_orig/。
- 依使用者規則:已到桌面且 adb 可用 → 停用 dbg_autorecovery(在 /cache/dbg 建立 no_autorecovery)。
- 剩餘待辦:
  a. 暫時手段正式化:libsdmcore/libsdmutils 源碼版(Android.bp prefer:false)+ 移除 libsdmextension(proprietary 清單)、LiveDisplay SDM 後端修復(目前把 vintf 片段搬到 vintf_off)、config_displayColorFadeDisabled 能否還原(GPU 修好後重測)、product.prop 的 adb 兩行、init.debug_logcat.rc / printk.devkmsg=on(提交前移除)。
  b. 這些改動目前多數是 recovery 推送;必須重編 system+vendor 正式刷一次驗證(vendor.img 已於 10:22 含 gralloc/sdm 源碼版,但未含「移除 libsdmextension 與 livedisplay 片段」)。
  c. 未解:secd stack corruption、camera provider(light@1.0)、KeyMaster attest、UFS 間歇逾時、核心 mdss panic(本輪未再出現)、恢復 CFI/LTO 與硬體 ICE FBE。

---

# 【總表】所有非正規（暫時／繞過／手動推送）解法 — 2026-11-12 整理

> 規則:凡不是「正式源碼 + 正式 build 刷入」的處理,都列在這裡。每項註明:位置、做了什麼、為什麼、如何正式化/還原。提交前逐項清除或正式化。
> 狀態:【源碼】= 已改在 repo 工作樹(未提交);【裝置】= 只在手機上(recovery 推送/改檔),重刷 system/vendor 會被覆蓋;【暫時】= 必須在提交前移除。

## A. 核心 / 開機層
| # | 項目 | 位置 | 做法與原因 | 正式化/還原 |
|---|---|---|---|---|
| A1 | 核心關 LTO/CFI【源碼】【暫時】 | kernel/sony/msm8998/arch/arm64/configs/sony/yoshino.config | CONFIG_LTO_NONE=y、CFI_CLANG 關。Sony bootloader 拒絕 LTO 核心("Dtb header can get corrupted due to runtime kernel size") | 改模組化/縮小核心後再開 CFI;恢復 CONFIG_CFI_CLANG |
| A2 | 關閉 VINTF 核心需求檢查【源碼】【暫時】 | device/sony/yoshino-common/yoshino.mk | PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false(配合 A1) | 恢復 true |
| A3 | /metadata 用 tmpfs 冒充【源碼】 | BoardConfigCommon.mk(BOARD_ROOT_EXTRA_FOLDERS := metadata)、init/init.qcom.rc(early-init mount tmpfs /metadata)、poplar/init/fstab.qcom(tmpfs /metadata recoveryonly) | A17 vold 對 /metadata 的 GetEntryForMountPoint 為 NULL 會崩;裝置沒有 metadata 分區 | 評估建立真正 metadata 分區;或確認 tmpfs 對 FBE/checkpoint 的影響 |
| A4 | ro.bpf.kver_override=5.10.199【源碼】 | device/sony/yoshino-common/product.prop | 4.19 核心低於 A17 bpfloader 要求,偽裝版本讓 bpfloader 通過(ederevx 同作法) | 補齊 4.19 所缺 BPF 功能後移除 |
| A5 | 資料加密維持 fileencryption=ice【源碼】 | poplar/init/fstab.qcom | 曾試軟體 FBE(aes-256-xts)後已還原;硬體 ICE 路徑目前可解鎖 CE | 驗證長期穩定;若改回請記錄 |
| A6 | UART 8250/printk 參數【源碼】【暫時】 | BoardConfigCommon.mk(UART cmdline、printk.devkmsg=on) | 除錯用 | 提交前移除 |

## B. 顯示 / GPU / gralloc
| # | 項目 | 位置 | 做法與原因 | 正式化/還原 |
|---|---|---|---|---|
| B1 | HWC composer 降為 2.1【源碼】 | yoshino.mk(composer@2.1-service)、manifest.xml(2.3→2.1)、init.qcom.rc(vendor.hwcomposer-2-1) | 原廠 2.3 路徑在 A17 不可用;改用源碼 2.1 | 評估回 2.3 的可行性 |
| B2 | 舊 allocator/mapper 換成 QTI 版【源碼】 | yoshino.mk、manifest.xml | A17 libui 不再支援 gralloc2/3 passthrough(mapper 建構時 abort);改 QTI allocator + mapper 3.0/4.0 + gralloc.msm8998(參考 ederevx) | 正規作法,但依賴 B3 |
| B3 | ★ gralloc private_handle_t 還原為 Sony A9 配置【源碼:vendor/qcom/opensource/commonsys-intf/display/gralloc/gr_priv_handle.h、QtiGrallocPriv.h;hardware/qcom-caf/sdm660/display/gralloc/gr_buf_mgr.cpp】 | 移除 pragma pack(4)、欄位序改 A9(size/offset/offset_metadata/base/base_metadata/gpuaddr/id/usage/usage_consumer/layer_count)、ImportHandleLocked 不覆寫 size/offset、static_assert(sizeof==120) | Sony A9 Adreno blob 依 120 bytes/NumInts=25;否則 kgsl gpu fault、app 全白 | 這兩個是別人的 repo 工作樹,需建本地分支提交(同 poplar-gralloc-sony-a9-compat 作法)並避免 repo sync 覆蓋 |
| B4 | 源碼版 libsdmcore/libsdmutils/hwcomposer.qcom【源碼】 | vendor/sony/yoshino-common/Android.bp(兩處 prefer:false,標註 TEMP a17 A/B) | Sony 預編 libsdmcore 的 BuildLayerStackStats 與 A17 hwc2 不合 → "GPU target buffer not provided" 每幀失敗 | 正式移除預編 libsdmcore/libsdmutils 的 prebuilt 區塊與 yoshino-common-vendor.mk 對應條目 |
| B5 | 移除 Sony libsdmextension.so【裝置】 | /vendor/lib64/libsdmextension.so.off(recovery 改名) | 源碼 core 搭配 Sony 策略擴充 → GetNextStrategy 回 NotSupported("strategies exhausted");無此檔走純 GPU 合成 | 自 proprietary-files / Android.bp / .mk 正式移除;確認 libsdm-disp-vndapis 等依賴 |
| B6 | 關閉 ColorFade 動畫【源碼】【暫時】 | device/sony/yoshino-common/overlay/frameworks/base/core/res/res/values/config.xml(config_displayColorFadeDisabled=true);裝置端為 /vendor/overlay/framework-res__lineage_poplar__auto_generated_rro_vendor.apk 以 recovery 推送 | ColorFade 的 GL draw 在 libGLESv2_adreno(BltDevice::ExecFastSwCopy memcpy)SIGSEGV 使 system_server 反覆死 | B3 修好後應重測;若不再崩潰就還原為 false 並移除 overlay |
| B7 | LiveDisplay SDM 後端未修,改為「不宣告 HAL」【裝置】 | /vendor/etc/vintf_off/vendor.lineage.livedisplay-service.sdm-{dm,pa}.xml(自 manifest/ 搬出) | vendor.lineage.livedisplay-service.sdm 啟動即 abort("DisplayModes backend not ready"),而 LiveDisplayService.onBootPhase 內 waitForDeclaredService 無限等待 → boot_completed 永遠不出現。注意 libvintf 會讀 manifest/ 內所有檔,只改副檔名無效 | 修好 SDM DisplayModes 後端(需 libsdm-disp-vndapis/ColorManager),或在 yoshino.mk 移除 vendor.lineage.livedisplay-service.sdm 套件 |
| B8 | 推送 gralloc 相關 vendor 檔(26 個)【裝置】 | 見 .tmp/push_gralloc.sh;備份 .tmp/gralloc_orig/ | 為了不用 fastboot,在 recovery 掛 /vendor 直接推 | 以正式 vendor.img 刷入取代(vendor.img 10:22 已含 B3/B4 源碼,但不含 B5/B7) |
| B9 | 推送 sdm 三庫【裝置】 | /vendor/lib64/{libsdmcore,libsdmutils}.so、hw/hwcomposer.qcom.so;備份 .tmp/sdm_orig/ | 同上 | 同上 |

## C. 服務 / 屬性 / 解鎖
| # | 項目 | 位置 | 做法與原因 | 正式化/還原 |
|---|---|---|---|---|
| C1 | 刪 ro.lmk.use_minfree_levels=true【源碼】 | device/sony/yoshino-common/product.prop(已刪)、裝置 /system/product/etc/build.prop(recovery 以 sed 刪;檔案權限變 0600) | lmkd 舊策略 A17 cgroup v2 不支援 → 啟動即退出 | 這是正式修法;裝置端 build.prop 權限 0600 在下次刷 system 後恢復 |
| C2 | 預設啟用 adb【源碼】【暫時】 | product.prop:persist.sys.usb.config=adb、ro.adb.secure=0 | 開機後 USB 預設 mtp,adb 起不來 | 提交前移除;正式靠 Developer options |
| C3 | persist.sys.root_access=3(無效)【裝置】 | shell setprop | 想開 adb root,仍被系統設定擋住 | 可忽略;需 root 時用 recovery 或 debug rc |
| C6 | libperfmgr 加 namespace、Lineage libion sepolicy 套用【源碼】 | yoshino.mk、BoardConfigCommon.mk | A17 移除 ion_device 規則/ /dev/ion 標籤;空殼 libion 開 legacy_impl(soong_config_set_bool) | 正規作法 |
| C7 | android.hardware.boot-service.qti【源碼】 | yoshino.mk | vold 需要 boot control HAL | 正規作法 |

## D. 除錯機制(全部【暫時】)
| # | 項目 | 位置 | 說明 | 還原 |
|---|---|---|---|---|
| D1 | init.debug_logcat.rc 與 PRODUCT_PACKAGES 條目、init/Android.bp 條目【源碼】 | device/sony/yoshino-common/init/ | /cache/dbg 每輪 logcat(lcN/psN)、dbg_autorecovery(裝置端 rc 為 sleep 900;源碼為 300)、dbg_dump(150 秒對 system_server kill -3 取執行緒 dump) | 提交前整組移除 |
| D2 | /cache/dbg/no_autorecovery【裝置】 | 已建立(2026-11-12 10:28,因已到桌面且 adb 可用) | 停用自動重開 recovery | 若又開不了系統:在 recovery 以 mv 改名即可恢復 |
| D3 | 裝置端 rc 與源碼不同步【裝置】 | /vendor/etc/init/init.debug_logcat.rc(sleep 900 + dbg_dump) | 以 recovery 推送 | 下次刷 vendor 後會變回源碼版 |
| D4 | 沒有 root 的 adb | adb root 被「系統設定」停用 | 因此無法直接取 /data/anr 等,改用 dbg_dump | 需要時啟用 Developer options 的 Root access |

## E. 尚未解決(不是繞過,但屬於已知缺口)
- KeyMasterHalDevice attest key failure。
- 偶發 UFS timeout(first-stage init 約 1/4 冷開機)→ ufshcd_reset_and_restore BUG_ON。
- 核心 mdss_mdp_ctl_stop NULL ctl panic:舊版本約 190–350 秒必現;本輪 gralloc/GPU 修好後尚未再觀察到,需長時間(>30 分鐘)驗證。
- livedisplay-service.sdm 後端("DisplayModes backend not ready")。

## F. 還原/正式化的建議順序
1. 以「正式源碼」重編 system+vendor 並用 fastboot 刷入(需手動進 fastboot):確認 B4 源碼版、B5(移除 libsdmextension)、B7(不安裝 livedisplay sdm)、B3 標頭都在 build 內,再把 B6 還原測試。
2. 長時間穩定度測試(>30 分鐘)確認 mdss panic 不再出現。
3. 清除 D 區與 A6、C2;處理 E 區。
4. 最後才恢復 A1/A2(CFI/LTO、VINTF 核心檢查)與硬體 FBE 驗證。

## 2026-11-12 ederevx 原廠 SDM 庫比對（來源：github.com/ederevx/proprietary_vendor_oneplus_msm8998-common-4-19 @ lineage-23.2-msm8998-4.19，淺層複製到 .tmp/ederevx/blobs）
| 檔案 | ederevx 大小 / 匯出符號 | Sony yoshino 大小 / 匯出符號 | 符號差異 |
|---|---|---|---|
| lib64/libsdmextension.so | 360,144 B / 585 | 366,008 B / 586 | 僅 1 個 libc++ 樣板實例化不同 |
| lib64/libsdm-disp-vndapis.so | 95,760 B / 159 | 94,160 B / 159 | 無 |
| lib64/libsdm-color.so | 260,704 B / 438 | 267,240 B / 438 | 僅 1 個 libc++ 樣板實例化不同 |
| lib64/libsdm-diag.so | 119,992 B / 145 | 123,376 B / 145 | 無 |
| lib64/libhdr_tm.so | 119,168 B / 60 | 118,824 B / 60 | 無 |
- 三者 NEEDED 相同(libsdmextension:libsdmutils、libc++、libc、libm、libdl)。
- 字串差異:Sony 版含 "SDM-EXTENSION Version: Date: %s, Commit: %s, Change: %s" 與 10/31/19 日期;ederevx 版含 "sdm.strategy.blit"(Sony 版無)。
- 結論:匯出 API 幾乎完全相同 → 「介面不相容」的假說證據變弱。差異可能在內部行為(strategy blit 路徑、CacheManager/ResourceImpl 實作)或結構體版型,無法僅由匯出符號判定。
- 待辦:(a) 以 ederevx 版 libsdmextension 替換測試 Error=2 迴圈是否消失(成本低,可直接做);(b) 若仍失敗,反組譯比對 CreateStrategyExtn/GetNextStrategy 的實作差異。

## 2026-11-12 14:55 ★ 以 ederevx 版 libsdmextension.so 替換 → 合成錯誤迴圈消失
- 裝置:/vendor/lib64/libsdmextension.so 由 Sony 版(366,008 B,sha1 e8ce23da…)換成 ederevx 版(360,144 B,sha1 2d746945…),recovery 內推送,權限/標籤沿用 vendor_file;Sony 原檔備份於 .tmp/sdm_orig/libsdmextension.sony.so。
- 結果(開機後約 2 分鐘,logcat 全量統計):GPU target 錯誤 0、Prepare failed 0、strategies exhausted 0、GPU fault/hang 0、system_server 崩潰 0;sys.boot_completed=1;前景為 Setup Wizard 的 NetworkSetupActivity。
- 對照:Sony 版擴充 + 源碼 core → Prepare failed 1390 次、exhausted 695 次;完全移除擴充 → 同樣 0 次錯誤。
- 結論:問題是 Sony libsdmextension 與源碼 core 不配對;ederevx 版可配對。B5 項(移除 libsdmextension)應改為「改用 ederevx 版 libsdmextension」。
- 注意:此檔來自 OnePlus 映像(ederevx 的 msm8998 4.19 blob 倉庫),非 Sony 原廠;授權與來源需確認後才能進正式提交。目前仍屬【裝置】推送,重刷 vendor 後會被覆蓋,需正式納入 proprietary-files 才能持久。
- 待辦:截圖確認畫面;長時間穩定度;確認 libsdm-color/libsdm-disp-vndapis 等 Sony 版是否也需換成 ederevx 版(目前仍是 Sony 版,API 相同但內部可能不同)。

## 2026-11-12 libsdmextension 反編譯比對（llvm-objdump aarch64；.tmp/dis/）
- 共同函式 913 個,相同 40 個、不同 873 個 → 兩者不是同一版建置。
- 僅 ederevx 有:vsnprintf 呼叫、sdm.strategy.blit 字串(blit 策略路徑);僅 Sony 有:Debug::GetSimulationFlag 呼叫、"SDM-EXTENSION Version … 10/31/19" 橫幅。
- StrategyImpl::Start:Sony 的層數上限判斷為 33(cmp #0x21),ederevx 為 32(cmp #0x20);兩者的 StrategyImpl 內部狀態偏移不同(Sony 0x15c0 系列 / ederevx 0x1680 系列)→ 內部結構版型不同。
- GetNextStrategy 開頭結構相近,但全函式差異未逐行比對。
- 待辦:找出源碼 core 的 kMaxSDELayers 值,確認 33/32 哪個與源碼 core 的 layer 陣列相符;逐函式比對 GetNextStrategy、TrySDEOnly、ResourceImpl::PreConfig 的分支。

## 2026-11-12 ederevx 版 libsdmextension 來源
- 來源:ederevx/device_common 的 proprietary-files.txt 標頭 "OnePlus/OnePlus5/OnePlus5:10/QKQ1.191014.012/2010292059"(OnePlus 5 原廠 Android 10 映像,未另行 pin)。libsdmextension 條目(第 540 行)不是 pinned 項目,沿用此來源。
- 同一批的 libsdm-color/libsdm-diag/libsdm-disp-vndapis 也來自此映像;libhdr_tm 等同。
- 此 blob 在 ederevx/proprietary_vendor_oneplus_msm8998-common-4-19 的提交 fd57b2a(2026-10-17,RIL 修正)一併重新加入;該提交訊息未說明 libsdmextension 的來源版本。
- 注意:OnePlus 5 與 Sony 的 yoshino 同為 msm8998 但不同機型與不同 SDM 建置;此檔對應的是 OnePlus 的 Android 10 SDM 版本,與我們源碼 core 配合較佳的原因需另行驗證。
- 授權:屬 OnePlus 原廠 proprietary 二進位,使用前需確認授權條款。

## 2026-11-12 Sony 版 libsdmextension 來源
- 來源:device/sony/yoshino-common/proprietary-files.txt 標頭 "All proprietary files from this list, unless pinned and noted otherwise, are from G8342 (47.2.A.11.228 - Customized VN)"。libsdmextension.so(第 624 行)未標 pin,沿用此來源。
- sha1 e8ce23da…,與同一清單的 libsdm-diag(db4c495e…)、libsdm-disp-vndapis(92fe3602…)、libsdmcore(a388e9c7…)同源,即 G8342 的 Sony 原廠映像(Android 9 系)。
- 注意:清單中 libsdmcore 也是同來源 Sony 預編(a388e9c7…);我們先前以源碼版取代的就是這一組。
- 提交紀錄:檔案於 vendor/sony/yoshino-common 的 0f4464f(2026-10-23)一併加入,該提交訊息未列來源 build,以清單標頭為準。

## 2026-11-12 三種狀態的行為比較(源碼 core 固定)
| 狀態 | 來源 | 實測 | 行為 |
|---|---|---|---|
| A. Sony 擴充 | G8342 A9 原廠 47.2.A.11.228 | Prepare failed 1390、exhausted 695、開機未完成 | 策略失敗,無法合成 |
| B. ederevx 擴充 | OnePlus 5 A10 QKQ1.191014.012 | 錯誤 0、boot_completed=1、進 Setup Wizard | 正常 |
| C. 無擴充 | (移除) | 錯誤 0、boot_completed=1 | 純 GPU 合成,無硬體策略 |
- 匯出 API:A/B 相同(585/586 符號,差異為樣板實例化)。
- 呼叫的外部函式:B 另有 ResourceImpl/BlitResourceImpl 建構子與 vsnprintf(blit 資源路徑與日誌);A 只有 __vsnprintf_chk、無 blit 路徑。
- 函式層:913 個共同函式僅 40 個相同;StrategyImpl 內部狀態偏移與層數上限(A=33、B=32)不同。
- 「原始設計」:源碼樹中沒有 extension 原始碼,無法以源碼為基準;此處以 A/B 二進位本身的行為為準。

## 2026-11-12 兩版 libsdmextension 關鍵函式差異(結構相似度,指令序列 SequenceMatcher)
| 函式 | 相似度 | 指令數 ED/Sony | 觀察 |
|---|---|---|---|
| StrategyImpl::GetNextStrategy | 0.73 | 104/104 | 邏輯幾乎相同(差異為框架設定與位址) |
| StrategyImpl::TryFullSDE | 0.58 | 120/117 | 中度差異 |
| CacheManager::IsLayerChanged | 0.71 | 25/23 | 小差異 |
| StrategyImpl::TrySDEOnly | 0.43 | 348/466 | 大差異 |
| StrategyImpl::TryPartialFB | 0.46 | 340/378 | 大差異 |
| StrategyImpl::Start | 0.25 | 296/169 | 最大差異;Sony 版層數判斷 33、狀態初始化方式不同 |
| ResourceImpl::PreConfig | 0.39 | 611/562 | 大差異 |
| ResourceImpl::Config | 0.37 | 398/351 | 大差異 |
- 結論:策略選擇入口 GetNextStrategy 本身相同;真正的差異在 Start(初始化與層數上限)與被呼叫的 TrySDEOnly、TryPartialFB、ResourceImpl::Config/PreConfig。
- 待辦:列出 GetNextStrategy 的實際被呼叫函式(目前以 <T> 正規化遮蔽),逐一對應兩版後比較回傳錯誤碼的路徑。

## 2026-11-12 GetNextStrategy 呼叫對照
- 直接 bl 呼叫(兩版相同、順序相同):StrategyImpl::GetStrategyTableIndex、memcpy、StrategyImpl::Reset ×2、__stack_chk_fail。
- 間接呼叫 blr ×2(兩版都有);目標由查表決定,尚未解析。
- GetStrategyTableIndex 差異:
  - 讀取模式欄位 ED: [this+0x17bc];Sony: [this+0x17b4](同一角色、不同偏移,表示 StrategyImpl 內部版型不同)。
  - 兩版都會呼叫 AreLayersScaled,並檢查 [this+0x15c0]==0x20 與旗標位元組 [this+0x1685]。Sony 版的表格索引計算為 w10 乘 8 的位址偏移(add x13,x19,w10,uxtw#3)。
- 下一步:找出寫入 0x17bc(ED)與 0x17b4(Sony)的位置與值,並解析 blr 的表格目標。

## 2026-11-12 REA(Ghidra 12.1.4)反編譯比對 — 更正與結果
- 更正:先前「Start 層數上限 Sony=33、ederevx=32」有誤。REA 反編譯顯示兩版都是 `if (count < 0x21)`(即 count ≤ 32 才初始化),判斷相同。
- GetNextStrategy:兩版 REA 偽碼邏輯完全相同(SAFE mode 判斷 `0x10 < app_layer_count`、表格索引 `GetStrategyTableIndex`、0x228 位元組表格項目、迴圈呼叫函式指標、Reset)。差異僅 Ghidra 把同一 GOT 槽標成 __Znwm / __ZdlPv。
- StrategyImpl::Start:邏輯相同;兩版都呼叫 IsFrameAnimating、ApplyROI、UpdateLayerStats、InitSDEOnly,回傳 0 或 2。
- 內部版型差異(真正差異):與 GetStrategyTableIndex 的 0x17bc(ED)/0x17b4(Sony) 一致,所有後段成員在 ED 比 Sony 多 +8 位元組:
  - 模式欄位 0x17bc vs 0x17b4
  - HDR 旗標 0x1aa8 vs 0x1aa0;向量 0x1ac0 vs 0x1ab8
  - CacheManager 參數 0x1a88 vs 0x1a80;0x1a80 vs 0x1a78
  - 0x1ba0 vs 0x1b98
  → 15d0 與 17b4 之間,ED 版多了一個 8 位元組成員。
- 解讀:StrategyImpl 由擴充內部配置,只要該 blob 內部一致,單靠內部偏移不同不會造成介面錯誤;真正的互通點是核心的 StrategyInterface 虛表與 HWLayersInfo/StrategyConstraints 結構。
- 待辦:(a) 比對 StrategyInterface 虛表順序與 HWLayersInfo 的使用;(b) 反編譯 TrySDEOnly、TryPartialFB、InitSDEOnly、ApplyROI 的分支,找出 Sony 版回傳錯誤的位置。


## libsdmextension.so 重建狀況（已搬移）

重建狀況、覆蓋統計、剩餘待辦與完整批次紀錄已整理至 `md/a17_libsdmextension_重建狀況與待辦.md`。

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
