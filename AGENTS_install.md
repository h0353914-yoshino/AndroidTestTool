# 刷機 / 安裝規範

本檔由 `Camera/AGENTS_build.md` 第 6、7 節移出（2026-12-01）。總規範見 [AGENTS.md](AGENTS.md)。

---

# 1. 刷機方式一：TWRP 類 recovery（OrangeFox / TWRP）— 用 `adb shell twrp install`

適用於 TWRP 類 recovery（OrangeFox、TWRP；`/system/bin/twrp` 存在即可）。編譯完成的 ROM zip（`out/target/product/<device>/lineage-*.zip`）或發布用 zip 一律用 `twrp install` 指令安裝，**不再用** `twrp sideload` + `adb sideload`（sideload 要先等裝置進入 sideload 模式，常因時機問題第一次失敗，而且傳完後裝置會從 adb 消失、看不到安裝結果）。

adb 一律用 `/mnt/f/Android/platform-tools/adb.exe`；同時接多台裝置時每個指令都要加 `-s <序號>`。

```bash
ADB="/mnt/f/Android/platform-tools/adb.exe -s <序號>"
ZIP=~/lineageos/out/target/product/poplar/lineage-24.0-<日期>-UNOFFICIAL-poplar.zip
# 若 zip 在 Windows 桌面，可直接用 Windows 路徑：C:\Users\<使用者>\Desktop\lineage-24.0-<日期>-UNOFFICIAL-poplar.zip

$ADB reboot recovery
$ADB wait-for-recovery

# 1. 把 zip 推到手機儲存空間（Windows 版 adb 要用 wslpath -w 轉路徑）
$ADB push "$(wslpath -w $ZIP)" /sdcard/rom.zip

# 2. 用 twrp 安裝
$ADB shell twrp install /sdcard/rom.zip

# 3. 安裝完成後重開機
$ADB reboot
```

* 安裝結果以 `twrp install` 的輸出為準（要看到成功訊息才算完成）。
* 刷完不用清資料；資料分區保留。
* 刷完後用 `adb shell getprop ro.lineage.version` 確認版本是剛編的那一版。
* 推到手機的 `/sdcard/rom.zip` 用完要刪：`$ADB shell rm /sdcard/rom.zip`。

* 實測（2026-12-01，701SO，OrangeFox，`lineage-24.0-20261201-UNOFFICIAL-poplar.zip` 1.2 GB）：`push` 約 35 秒，`twrp install` 輸出 `script succeeded: result was [1.000000]`，重開機後 `ro.lineage.version` 為 `24.0-20261201-UNOFFICIAL-poplar`；髒刷（不清資料）可直接覆蓋前一版。

# 2. 刷機方式二：fastboot 刷分區映像

適用於不經 recovery、直接刷編譯出的分區映像（非 A/B 機型，bootloader 已解鎖）。映像在 `out/target/product/poplar/`：`boot.img`、`vendor.img`、`system.img`。

fastboot 一律用 `/mnt/f/Android/platform-tools/fastboot.exe`；同時接多台裝置時每個指令都要加 `-s <序號>`。

## 2.1 進入 fastboot（刷機用重開機指令）

* 系統（Android 已開機）：`adb reboot bootloader`
* Recovery 中：`adb reboot fastboot`（`adb reboot bootloader` 會被 bootloader 把 Warmboot reason 由 FASTBOOT 覆寫成 FOTA，又回到 recovery，**不要用**）
* 第一次進 fastboot 約需 20–90 秒，輪詢 `fastboot devices` 時要耐心。
* 實在進不去時手動進入：關機 → 按住音量上鍵 → 插 USB。

## 2.2 刷入

```bash
FB="/mnt/f/Android/platform-tools/fastboot.exe -s <序號>"
OUT=~/lineageos/out/target/product/poplar

$FB devices
$FB flash boot   "$(wslpath -w $OUT/boot.img)"
$FB flash vendor "$(wslpath -w $OUT/vendor.img)"
$FB flash system "$(wslpath -w $OUT/system.img)"   # system 為 sparse，約 25–30 秒
# 需要清資料時才執行（例如從別的 ROM 換過來、或無法開機）：
# $FB -w
$FB reboot
```

* 只改 vendor 時可只刷 `vendor`（`fastboot flash vendor`）；`system` 只在 system 分區內容有變時才需要刷。
* 不清資料時不要下 `fastboot -w`；`fastboot -w` 會清除 data，使用前要確認。
* 只想暫時測試 boot 映像、不寫入分區：`fastboot boot boot.img`（需要裝置真的在 fastboot，不是被導去 recovery）。
* 刷完後用 `adb shell getprop ro.lineage.version` 確認版本。
