# AGENTS.md

## 📱 專案概述

**SemcCameraUI** 是 LineageOS Sony 設備的相機應用模組化專案，涵蓋：
- **Java 應用層**：相機主程式與功能模組
- **Native SO 模組**：圖像處理、Cacao 服務
- **Smali 反編譯**：現有應用的修改與逆向分析

本專案需要 Java、C/C++（Native）、Smali（字節碼）等多語言協作開發。

---

## 📋 各類型規範索引

不同模組的詳細規範請參考：
- **[Java 專案規範](AGENTS_java.md)** — Web 應用、Gradle 構建、APK 簽名
- **[SO 模組規範](AGENTS_so.md)** — Native 開發、反編譯實作、Ghidra 分析
- **[編譯專用設定](../AGENTS_build.md)**（位於專案根目錄）— ccache / `breakfast` 等編譯環境變數與指令

---

# 1. 語言規則

* 所有回覆、註解與文件使用繁體中文（台灣）

---

# 3. 專案結構

```
Camera/                        # /home/h/tmp/AndroidTestTool/Camera
 ├─ tools_Common/
 │  └─ adb.py                  # ADB 封裝
 ├─ test_camera/
 │  └─ test_camera.py          # 測試腳本
 ├─ tools_Libcacao/
 │  ├─ build_push_libcacao.py  # Libcacao編譯腳本 
 │  └─ refs/                   # 原版so         
 └─ App_smali/                 # Smali 反編譯應用（a9 專用）
```

相機原始碼不在本目錄，位於 `~/lineageos/vendor/sony/camera/`（android_vendor_sony_camera）：

```
~/lineageos/vendor/sony/camera/
 ├─ apps/          # Java 應用層（CameraPanorama、SemcCameraUI 從原始碼建置）
 ├─ cacao/         # Native SO 模組（libcacao，a15 rebuild 用）
 └─ proprietary/   # 未逆向的原廠 blob（priv-app APK、permission xml 等）
```

---

# 5. 測試與修改流程

1. 程式編譯成功
2. 執行 test_camera.py -c 進行功能測試
3. 若測試通過 → 進入下一步

---

# 6. 反編譯規則

## 6.1 還原原始碼（逆向重建）

從原廠二進位還原成原始碼時適用：

* 必須遵守本文件所有規則
* 不得使用 `/tmp`
* 所有修改，依照原始實作
* 所有邏輯都100%符合原版
* 不得添加原版沒有的函數（空判斷、回退等），除非是相容 Android 14 的措施
* 開發期間可暫時加入註解與 debug log，但最終提交前必須清理；最後保留的 log 只能是原始版本既有的輸出

## 6.2 新增功能（在已還原的原始碼上修改）

原始碼已還原完成、要加入原版沒有的功能時（例如 RAW 輸出），不受 6.1「100% 符合原版」與「不得添加原版沒有的函數」限制，但要遵守：

* 只在使用者明確要求的功能範圍內修改，不順手改動其他原版邏輯
* 新增或改動處加上註解，標明是新功能而非原版行為，方便日後與原版比對
* 不影響原有格式與流程的行為（新增分支，不改既有分支的結果）
* 其餘規則（不得使用 `/tmp`、log 清理、倉庫管理等）照常適用

---

# 7. 倉庫管理

* SemcCameraUI 相關的所有倉庫（本倉庫、`~/lineageos/vendor/sony/camera/` 及其子模組 `apps/*`、`cacao`、`rsc`〔Camera_GLSL〕等）**不交給 AI 管理**
* 除非使用者特別提示，AI 不得自行執行 `git commit`、`git push`、分支建立／改名／刪除、改寫歷史、子模組指標更新或提交、標籤建立
* 工作完成後只回報有哪些檔案被改動、哪些倉庫有未提交內容，是否提交與推送由使用者決定
* 使用者明確要求某個倉庫的某個操作時，只做被要求的那一項，不延伸到其他倉庫
* `~/lineageos` 底下的其他倉庫（`vendor/sony/camera`、`vendor/sony/yoshino-common`、`device/sony/*` 等）**不受本章限制**，維持原本的作法；需要提交、推送或不確定時可以詢問使用者