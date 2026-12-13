# AGENTS.md

## 專案概述

**AndroidTestTool** 是 Android 裝置（Sony Xperia XZ1 / LineageOS）相關的測試、逆向與發布工具集合。

---

# 1. 語言規則

* 所有回覆、註解與文件使用繁體中文（台灣）

---

# 2. 暫存檔案規範

* 所有暫存檔案與 log 必須放在：`AndroidTestTool/.tmp/`

---

# 3. 專案結構

```
AndroidTestTool/
 ├─ .tmp/        # 所有 log 與暫存檔
 ├─ Camera/      # 相機相關（Java／Native SO／Smali、測試腳本），規範見 Camera/AGENTS.md
 ├─ Notes/       # modem、VoLTE、WiFi、4.19 核心、HDR 等調查筆記
 ├─ ROM/         # XDA 發文、SourceForge 上傳說明、lineageos-releases
 └─ 測試元件工具/  # 測試用映像（如 701SO 原廠 magisk boot）
```

* 進入 `Camera/` 工作時，另須遵守 `Camera/AGENTS.md` 及其引用的 `AGENTS_java.md`、`AGENTS_so.md`；編譯相關規範見根目錄的 [AGENTS_build.md](AGENTS_build.md)。

---

# 4. 刷機 / 安裝

* 安裝 ROM（TWRP 類 recovery 的 `twrp install`、fastboot 刷分區）一律依 [AGENTS_install.md](AGENTS_install.md)

---

# 5. ADB 工具規範

* 優先使用 `Camera/tools_Common/adb.py` 提供的 `Adb` 類別
* 所有指令必須使用 `/mnt/f/Android/platform-tools/adb.exe` 的 adb
* 避免直接用系統其他 adb 或 subprocess 呼叫

---

# 6. 倉庫管理

* `AndroidTestTool` 本身（外層倉庫）的提交與推送**不需要管**，不必提醒、不必詢問，也不必列入回報
* 只管理其他子庫（例如 `~/lineageos/vendor/sony/camera`、`~/lineageos/vendor/sony/camera/rsc` 等）的 commit 與狀態
* 要修改或撤回的提交如果**已經上傳到遠端，不用管**，照要求直接在本機改（包含改寫歷史），不必因此改用 revert
* 要不要上傳由使用者自己看：不主動推送，也不詢問是否推送

## 6.1 核心倉庫（`~/lineageos/kernel/sony/msm8998`）分支規則

* `lineage-24.0`：原本的分支，**新的提交一律放在這裡**。
* `lineage-24.0_ksu`：等於 `lineage-24.0` 再加上最上層的 `ksu: integrate KernelSU-Next at latest legacy`。`.repo/local_manifests/lineage-24.0.xml` 使用此分支。
* `lineage-24.0` 有新提交後，把 `lineage-24.0_ksu` rebase 到它上面，讓 KernelSU 提交維持在最上層：

```bash
git checkout lineage-24.0_ksu
git rebase lineage-24.0
```

* 不要把一般提交疊在 KernelSU 提交之上；`lineage-24.0` 不含 KernelSU。
* rebase 後 `lineage-24.0_ksu` 的歷史會改寫，推送時需用 `git push --force-with-lease`（推送前先確認）。

