# 【總表】所有非正規（暫時／繞過／手動推送）解法 — 2026-11-12 整理

> **【2026-11-12 的快照，部分已過期】** 後續已知變化：B5「移除 libsdmextension」已改成改用 ederevx 版（見 [比對紀錄](../archive/a17_libsdmextension_comparison_2026-11-12.md)）；D1 的 `init.debug_logcat.rc` 與 C2 的 adb 兩行已在 2026-11-17 移除（見 [a17_status.md](a17_status.md)「已解決」最後一行）。其餘各項是否已正式化，請以實際 repo 為準。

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

