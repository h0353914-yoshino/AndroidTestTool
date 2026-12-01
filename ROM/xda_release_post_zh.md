[ROM][17][4.19][非官方] LineageOS 24.0，適用 Sony Xperia XZ1 – G8342 G8341 701SO SOV36 SO-01K – 2026-12-01

## 發布說明

適用於 Sony Xperia XZ1 (Poplar) 的 LineageOS 24.0（Android 17），基於 4.19 核心。

您發現除下方列出的問題之外的任何其他問題，請及時報告。我需要日誌檔案才能修復任何問題（最好是 dmesg 和 logcat 日誌檔案）。

我是第一次發布在 XDA，有什麼問題請跟我說。

## 支援機型
- G8342（XZ1 Dual）
- G8341（XZ1）
- 701SO（XZ1，SoftBank）
- SOV36（XZ1，au）
- SO-01K（XZ1，docomo）

## 功能特性
- 相機：Sony 原廠相機（不含 Sound Photo 與 ArtFilter Photo）
- 內含 KernelSU-Next
- 自動 NFC 版本偵測：日本版與國際版
- Linux 核心：4.19.325

## 已測試正常
- 相機：原廠 Sony 相機，包括 **960 fps 超慢動作**
- 指紋
- 充電
- Wi-Fi
- 4G（行動數據）
- VoLTE ／ VoWiFi（要使用 VoLTE ／ VoWiFi，建議先在原系統確認可用，再刷入本系統；目前內建的 mbn 切換仍有許多問題）
- 聲音

## 測試機型
- 701SO
- 其他型號測試不完整，歡迎各機型的使用者回報

## 已知問題
- 等待回報

## Google 應用程式（GApps）
本版本不含 GApps。建議使用 **NikGapps**：https://nikgapps.com/downloads
- 最好在**第一次開機前**刷入 NikGapps。

## 安裝
1. 解鎖 Bootloader。
2. 刷入 OrangeFox recovery，或 ROM zip 包內附的 Lineage Recovery（使用 OrangeFox 若遇到問題，請改用 Lineage Recovery）。
3. 清除資料。無法開機的話，請在 Recovery 格式化 DATA，或執行 `fastboot -w`。
4. 刷入 ROM zip。
5. 刷入 GApps（選用），然後重新開機。

## 下載
- ROM：https://sourceforge.net/projects/sony-xperia-xz1-evolution-x/files/LineageOS/poplar/
- Recovery（OrangeFox）：https://sourceforge.net/projects/sony-xperia-xz1-evolution-x/files/OrangeFox/poplar/

## 原始碼
- 核心：https://github.com/h0353914-yoshino/android_kernel_sony_msm8998/tree/lineage-24.0
- Device tree（poplar）：https://github.com/h0353914-yoshino/android_device_sony_poplar/tree/lineage-24.0
- Device tree（common）：https://github.com/h0353914-yoshino/android_device_sony_yoshino-common/tree/lineage-24.0
- Vendor（poplar）：https://github.com/h0353914-yoshino/proprietary_vendor_sony_poplar/tree/lineage-24.0
- Vendor（common）：https://github.com/h0353914-yoshino/proprietary_vendor_sony_yoshino-common/tree/lineage-24.0
- 相機：https://github.com/h0353914-yoshino/android_vendor_sony_camera/tree/lineage-24.0
- Local manifests：https://github.com/h0353914-yoshino/local-manifests/blob/main/lineage-24.0.xml

## 參考上游
- Device tree（common）：https://github.com/sony-msm89xx-development/android_device_sony_yoshino-common/tree/lineage-22.2
- Device tree（poplar）：https://github.com/sony-msm89xx-development/android_device_sony_poplar/tree/lineage-22.2
- Vendor（poplar）：https://github.com/sony-msm89xx-development/proprietary_vendor_sony_poplar/tree/lineage-22.2
- Vendor（common）：https://github.com/sony-msm89xx-development/proprietary_vendor_sony_yoshino-common/tree/lineage-22.2
- 核心：https://github.com/sony-msm89xx-development/android_kernel_sony_msm8998/tree/lineage-22.2
- 核心：https://github.com/ederevx/android_kernel_qcom_msm8998-4-19/tree/msm8998

## 貢獻者
h0353914、log1cs、ederekun、jpark7420(OTA 更新)

## 回報問題
您發現除下方列出的問題之外的任何其他問題，請及時報告。我需要日誌檔案才能修復任何問題（最好是 dmesg 和 logcat 日誌檔案）。

## ROM 資訊
- ROM 作業系統版本：Android 17
- ROM 核心：Linux 4.19

## 版本
- 狀態：BETA
- 目前穩定版本：2026/12/01
