# a17 開機排查日誌（2026-11-11～12）

> **【歷史日誌（歸檔）】** 2026-11-11～12 A17 開機排查過程，最後進到 Setup Wizard。結論與暫時手段的整理見 [非正規解法總表](../A17/a17_workarounds_2026-11-12.md)，後續處理見 [a17_status.md](../A17/a17_status.md)。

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

