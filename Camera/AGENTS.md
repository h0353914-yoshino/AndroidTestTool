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
- **[編譯專用設定](AGENTS_build.md)** — ccache / TARGET_RELEASE 等編譯環境變數設定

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
 ├─ camera/                    # android_vendor_sony_camera submodule（a15 rebuild 用）
 │  ├─ apps/                   # Java 應用層（CameraPanorama、SemcCameraUI 從原始碼建置）
 │  ├─ cacao/                  # Native SO 模組（libcacao，a15 rebuild 用）
 │  └─ proprietary/            # 未逆向的原廠 blob（priv-app APK、permission xml 等）
 └─ App_smali/                 # Smali 反編譯應用（a9 專用）
```

---

# 4. ADB 工具規範

* 優先使用 `Camera/tools_Common/adb.py` 提供的 `Adb` 類別
* 所有指令必須使用 `/mnt/f/Android/platform-tools/adb.exe` 的 adb
* 避免直接用系統其他 adb 或 subprocess 呼叫

---

# 5. 測試與修改流程

1. 程式編譯成功
2. 執行 test_camera.py -c 進行功能測試
3. 若測試通過 → 進入下一步

---

# 6. 反編譯規則

* 必須遵守本文件所有規則
* 不得使用 `/tmp`
* 所有修改，依照原始實作
* 所有邏輯都100%符合原版
* 不得添加原版沒有的函數（空判斷、回退等），除非是相容 Android 14 的措施
* 開發期間可暫時加入註解與 debug log，但最終提交前必須清理；最後保留的 log 只能是原始版本既有的輸出

---

# 7. 倉庫管理

* SemcCameraUI 相關的所有倉庫（本倉庫、`camera/` 及其子模組 `apps/*`、`cacao`、`rsc`〔Camera_GLSL〕等）**不交給 AI 管理**
* 除非使用者特別提示，AI 不得自行執行 `git commit`、`git push`、分支建立／改名／刪除、改寫歷史、子模組指標更新或提交、標籤建立
* 工作完成後只回報有哪些檔案被改動、哪些倉庫有未提交內容，是否提交與推送由使用者決定
* 使用者明確要求某個倉庫的某個操作時，只做被要求的那一項，不延伸到其他倉庫
* `~/lineageos` 底下的倉庫（`vendor/sony/camera`、`vendor/sony/yoshino-common`、`device/sony/*` 等）**不受本章限制**，維持原本的作法；需要提交、推送或不確定時可以詢問使用者