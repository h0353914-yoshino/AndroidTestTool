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
 ├─ ROM/         # XDA 發文、SourceForge 上傳說明、lineageos-poplar-releases
 └─ 測試元件工具/  # 測試用映像（如 701SO 原廠 magisk boot）
```

* 進入 `Camera/` 工作時，另須遵守 `Camera/AGENTS.md` 及其引用的 `AGENTS_java.md`、`AGENTS_so.md`、`AGENTS_build.md`。
